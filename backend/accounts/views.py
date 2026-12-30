from django.contrib.auth import authenticate
from drf_spectacular.utils import extend_schema, inline_serializer
from rest_framework import serializers, status
from rest_framework.authtoken.models import Token
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView


def _get_profile(user):
    return getattr(user, "profile", None)


class LoginView(APIView):
    permission_classes = [AllowAny]

    @extend_schema(
        request=inline_serializer(
            name="LoginRequest",
            fields={
                "username": serializers.CharField(),
                "password": serializers.CharField(),
            },
        ),
        responses={
            200: inline_serializer(
                name="LoginResponse",
                fields={
                    "token": serializers.CharField(),
                    "username": serializers.CharField(),
                    "company": serializers.CharField(),
                },
            )
        },
    )
    def post(self, request):
        username = (request.data.get("username") or "").strip()
        password = request.data.get("password") or ""

        if not username or not password:
            return Response(
                {"error": "Username and password are required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        user = authenticate(username=username, password=password)
        if not user:
            return Response(
                {"error": "Invalid username or password."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        profile = _get_profile(user)
        if not profile:
            return Response(
                {"error": "User is not linked to a company."},
                status=status.HTTP_403_FORBIDDEN,
            )

        token, _ = Token.objects.get_or_create(user=user)
        return Response(
            {
                "token": token.key,
                "username": user.username,
                "company": profile.company.name,
            }
        )


class LogoutView(APIView):
    @extend_schema(request=None, responses={204: None})
    def post(self, request):
        Token.objects.filter(user=request.user).delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class MeView(APIView):
    @extend_schema(
        responses={
            200: inline_serializer(
                name="MeResponse",
                fields={
                    "username": serializers.CharField(),
                    "company": serializers.CharField(),
                },
            )
        }
    )
    def get(self, request):
        profile = _get_profile(request.user)
        if not profile:
            return Response(
                {"error": "User is not linked to a company."},
                status=status.HTTP_403_FORBIDDEN,
            )
        return Response(
            {
                "username": request.user.username,
                "company": profile.company.name,
            }
        )
