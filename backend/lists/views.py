import csv
import json

from django.db.models import Count
from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from drf_spectacular.utils import OpenApiParameter, extend_schema, inline_serializer
from rest_framework import serializers, status
from rest_framework.pagination import PageNumberPagination
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.renderers import BaseRenderer, JSONRenderer
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import EmailList, EmailResult
from .parsers import parse_text, parse_uploaded_file
from .serializers import (
    EmailListCreateRequestSerializer,
    EmailListSerializer,
    EmailResultSerializer,
)
from .tasks import check_email_list

MAX_EMAILS = 10000
MAX_FILE_SIZE_BYTES = 5 * 1024 * 1024
VALID_STATUSES = {"pending", "valid", "invalid", "risky"}
FORMULA_PREFIXES = ("=", "+", "-", "@", "\t", "\r")


def safe_csv_cell(value):
    text = str(value or "")
    if text and text[0] in FORMULA_PREFIXES:
        return f"'{text}"
    return text


def _filter_results(email_list, status_param):
    queryset = email_list.results.order_by("id")
    if not status_param:
        return queryset, None
    if status_param not in VALID_STATUSES:
        return None, f"Invalid status filter. Choose one of: {', '.join(sorted(VALID_STATUSES))}."
    return queryset.filter(status=status_param), None


class ResultPagination(PageNumberPagination):
    page_size = 20


class EmailListCreateView(APIView):
    parser_classes = [MultiPartParser, FormParser, JSONParser]

    @extend_schema(responses={200: EmailListSerializer(many=True)})
    def get(self, request):
        email_lists = EmailList.objects.filter(created_by=request.user).order_by(
            "-created_at"
        )
        serializer = EmailListSerializer(email_lists, many=True)
        return Response(serializer.data)

    @extend_schema(
        request={
            "multipart/form-data": EmailListCreateRequestSerializer,
            "application/json": EmailListCreateRequestSerializer,
        },
        responses={201: EmailListSerializer},
    )
    def post(self, request):
        uploaded_file = request.FILES.get("file")
        raw_text = request.data.get("text", "")

        if uploaded_file:
            if uploaded_file.size > MAX_FILE_SIZE_BYTES:
                return Response(
                    {"error": "File must be 5 MB or smaller."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            try:
                emails = parse_uploaded_file(uploaded_file)
            except ValueError as exc:
                return Response(
                    {"error": str(exc)},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            except UnicodeDecodeError:
                return Response(
                    {"error": "File must be UTF-8 encoded."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            except Exception:
                return Response(
                    {"error": "Could not read the uploaded file."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
        elif raw_text:
            emails = parse_text(raw_text)
        else:
            return Response(
                {"error": "Provide pasted text or a CSV file."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if not emails:
            return Response(
                {"error": "No emails found."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if len(emails) > MAX_EMAILS:
            return Response(
                {"error": f"Maximum {MAX_EMAILS} emails allowed."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        list_name = (request.data.get("name") or "").strip() or "Untitled List"
        email_list = EmailList.objects.create(
            created_by=request.user, name=list_name, status="pending"
        )

        EmailResult.objects.bulk_create(
            [EmailResult(email_list=email_list, email=email) for email in emails]
        )

        check_email_list.delay(email_list.id)

        serializer = EmailListSerializer(email_list)
        return Response(serializer.data, status=status.HTTP_201_CREATED)


class EmailListProgressView(APIView):
    @extend_schema(
        responses={
            200: inline_serializer(
                name="ProgressResponse",
                fields={
                    "id": serializers.IntegerField(),
                    "status": serializers.CharField(),
                    "total": serializers.IntegerField(),
                    "checked": serializers.IntegerField(),
                    "pending": serializers.IntegerField(),
                    "valid": serializers.IntegerField(),
                    "invalid": serializers.IntegerField(),
                    "risky": serializers.IntegerField(),
                },
            )
        }
    )
    def get(self, request, pk):
        email_list = get_object_or_404(EmailList, pk=pk, created_by=request.user)
        rows = email_list.results.values("status").annotate(count=Count("id"))
        counts = {row["status"]: row["count"] for row in rows}

        pending = counts.get("pending", 0)
        valid = counts.get("valid", 0)
        invalid = counts.get("invalid", 0)
        risky = counts.get("risky", 0)
        total = pending + valid + invalid + risky

        return Response(
            {
                "id": email_list.id,
                "status": email_list.status,
                "total": total,
                "checked": total - pending,
                "pending": pending,
                "valid": valid,
                "invalid": invalid,
                "risky": risky,
            }
        )


class EmailListResultsView(APIView):
    @extend_schema(
        parameters=[
            OpenApiParameter(
                name="status",
                type=str,
                required=False,
                enum=sorted(VALID_STATUSES),
            ),
            OpenApiParameter(name="page", type=int, required=False),
        ],
        responses={200: EmailResultSerializer(many=True)},
    )
    def get(self, request, pk):
        email_list = get_object_or_404(EmailList, pk=pk, created_by=request.user)
        queryset, filter_error = _filter_results(
            email_list, request.query_params.get("status")
        )
        if filter_error:
            return Response({"error": filter_error}, status=status.HTTP_400_BAD_REQUEST)

        paginator = ResultPagination()
        page = paginator.paginate_queryset(queryset, request)
        serializer = EmailResultSerializer(page, many=True)
        return paginator.get_paginated_response(serializer.data)


class CSVRenderer(BaseRenderer):
    media_type = "text/csv"
    format = "csv"

    def render(self, data, accepted_media_type=None, renderer_context=None):
        if data is None:
            return b""
        if isinstance(data, dict):
            return json.dumps(data).encode(self.charset)
        return data


class EmailListDownloadView(APIView):
    renderer_classes = [CSVRenderer, JSONRenderer]

    @extend_schema(
        parameters=[
            OpenApiParameter(
                name="status",
                type=str,
                required=False,
                enum=sorted(VALID_STATUSES),
            )
        ],
        responses={(200, "text/csv"): bytes},
    )
    def get(self, request, pk):
        email_list = get_object_or_404(EmailList, pk=pk, created_by=request.user)
        queryset, filter_error = _filter_results(
            email_list, request.query_params.get("status")
        )
        if filter_error:
            return Response({"error": filter_error}, status=status.HTTP_400_BAD_REQUEST)

        response = HttpResponse(content_type="text/csv")
        response["Content-Disposition"] = f'attachment; filename="list-{email_list.id}.csv"'

        writer = csv.writer(response)
        writer.writerow(["email", "status", "reason"])
        for item in queryset:
            writer.writerow(
                [
                    safe_csv_cell(item.email),
                    safe_csv_cell(item.status),
                    safe_csv_cell(item.reason),
                ]
            )
        return response
