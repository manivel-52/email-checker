import csv
import io
from datetime import timedelta
from unittest.mock import patch

from django.contrib import admin
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import TestCase
from django.utils import timezone
from rest_framework.authtoken.models import Token
from rest_framework.test import APIClient

from .models import EmailList, EmailResult
from .tasks import check_email_list

User = get_user_model()


class ListsModelsTest(TestCase):
    def test_create_list_and_result_defaults(self):
        user = User.objects.create_user(username="alice", password="secret")
        email_list = EmailList.objects.create(created_by=user, name="Leads")
        result = EmailResult.objects.create(
            email_list=email_list, email="alice@example.com"
        )

        self.assertEqual(str(email_list), "Leads")
        self.assertEqual(email_list.created_by, user)
        self.assertEqual(email_list.status, "pending")
        self.assertIsNotNone(email_list.created_at)
        self.assertEqual(result.status, "pending")
        self.assertEqual(result.reason, "")
        self.assertEqual(str(result), "alice@example.com (pending)")

    def test_models_registered_in_admin(self):
        self.assertIn(EmailList, admin.site._registry)
        self.assertIn(EmailResult, admin.site._registry)


class EmailListAPITest(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create_user(username="alice", password="secret")
        self.token = Token.objects.create(user=self.user)
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {self.token.key}")

    @patch("lists.views.check_email_list.delay")
    def test_submit_text_queues_task_and_check_progress(self, mock_delay):
        response = self.client.post(
            "/api/lists/",
            {
                "name": "Batch 1",
                "text": "Alice@Example.com\ninfo@example.com\nalice@example.com",
            },
            format="json",
        )
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["created_by"], "alice")
        self.assertEqual(response.data["name"], "Batch 1")
        self.assertEqual(response.data["status"], "pending")
        self.assertEqual(response.data["total"], 2)

        list_id = response.data["id"]
        mock_delay.assert_called_once_with(list_id)

        pending_progress = self.client.get(f"/api/lists/{list_id}/progress/")
        self.assertEqual(pending_progress.status_code, 200)
        self.assertEqual(
            pending_progress.data,
            {
                "id": list_id,
                "status": "pending",
                "total": 2,
                "checked": 0,
                "pending": 2,
                "valid": 0,
                "invalid": 0,
                "risky": 0,
            },
        )

        with patch("lists.tasks.check_email") as mock_check:
            mock_check.side_effect = [
                ("valid", "Format and domain OK"),
                ("risky", "Role-based email address"),
            ]
            check_email_list(list_id)

        progress = self.client.get(f"/api/lists/{list_id}/progress/")
        self.assertEqual(progress.status_code, 200)
        self.assertEqual(
            progress.data,
            {
                "id": list_id,
                "status": "done",
                "total": 2,
                "checked": 2,
                "pending": 0,
                "valid": 1,
                "invalid": 0,
                "risky": 1,
            },
        )

    @patch("lists.views.check_email_list.delay")
    def test_submit_csv(self, mock_delay):
        csv_content = b"name,email\nAlice,alice@example.com\nBob,bob@example.com\n"
        uploaded = SimpleUploadedFile("emails.csv", csv_content, content_type="text/csv")

        response = self.client.post("/api/lists/", {"file": uploaded}, format="multipart")
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["created_by"], "alice")
        self.assertEqual(response.data["total"], 2)
        mock_delay.assert_called_once_with(response.data["id"])

    @patch("lists.views.check_email_list.delay")
    def test_submit_txt(self, mock_delay):
        txt_content = b"Alice@Example.com, bob@example.com\nalice@example.com\n"
        uploaded = SimpleUploadedFile("emails.txt", txt_content, content_type="text/plain")

        response = self.client.post("/api/lists/", {"file": uploaded}, format="multipart")
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["total"], 2)
        mock_delay.assert_called_once_with(response.data["id"])

    @patch("lists.views.check_email_list.delay")
    def test_submit_xlsx(self, mock_delay):
        from openpyxl import Workbook

        wb = Workbook()
        ws = wb.active
        ws.append(["Name", "Email"])
        ws.append(["Alice", "Alice@Example.com"])
        ws2 = wb.create_sheet("More")
        ws2.append(["bob@example.com"])
        buf = io.BytesIO()
        wb.save(buf)

        uploaded = SimpleUploadedFile(
            "emails.xlsx",
            buf.getvalue(),
            content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )
        response = self.client.post("/api/lists/", {"file": uploaded}, format="multipart")
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["total"], 2)
        mock_delay.assert_called_once_with(response.data["id"])

    def test_submit_unsupported_file_type_rejected(self):
        uploaded = SimpleUploadedFile("emails.pdf", b"%PDF-1.4", content_type="application/pdf")
        response = self.client.post("/api/lists/", {"file": uploaded}, format="multipart")
        self.assertEqual(response.status_code, 400)
        self.assertIn("Unsupported file type", response.data["error"])

    def test_submit_empty_rejected(self):
        response = self.client.post("/api/lists/", {}, format="json")
        self.assertEqual(response.status_code, 400)

    def test_submit_over_limit_rejected(self):
        emails = "\n".join(f"user{i}@example.com" for i in range(10001))
        response = self.client.post("/api/lists/", {"text": emails}, format="json")
        self.assertEqual(response.status_code, 400)
        self.assertIn("10000", response.data["error"])

    def test_submit_oversized_csv_rejected(self):
        big_content = b"email\n" + b"a" * (5 * 1024 * 1024)
        uploaded = SimpleUploadedFile("big.csv", big_content, content_type="text/csv")
        response = self.client.post("/api/lists/", {"file": uploaded}, format="multipart")
        self.assertEqual(response.status_code, 400)
        self.assertIn("5 MB", response.data["error"])

    def test_delete_old_lists_command(self):
        old_list = EmailList.objects.create(created_by=self.user, name="Old", status="done")
        recent_list = EmailList.objects.create(created_by=self.user, name="Recent", status="done")
        EmailResult.objects.create(email_list=old_list, email="old@example.com", status="valid")
        EmailResult.objects.create(email_list=recent_list, email="new@example.com", status="valid")

        old_date = timezone.now() - timedelta(days=31)
        EmailList.objects.filter(pk=old_list.pk).update(created_at=old_date)

        out = io.StringIO()
        call_command("delete_old_lists", stdout=out)

        self.assertFalse(EmailList.objects.filter(pk=old_list.pk).exists())
        self.assertFalse(EmailResult.objects.filter(email="old@example.com").exists())
        self.assertTrue(EmailList.objects.filter(pk=recent_list.pk).exists())
        self.assertTrue(EmailResult.objects.filter(email="new@example.com").exists())

    def test_paginated_results_and_status_filter(self):
        email_list = EmailList.objects.create(created_by=self.user, name="Big", status="done")
        rows = [
            EmailResult(
                email_list=email_list,
                email=f"user{i}@example.com",
                status="valid" if i < 22 else "invalid",
                reason="OK" if i < 22 else "Wrong format",
            )
            for i in range(25)
        ]
        EmailResult.objects.bulk_create(rows)

        page1 = self.client.get(f"/api/lists/{email_list.id}/results/")
        self.assertEqual(page1.status_code, 200)
        self.assertEqual(page1.data["count"], 25)
        self.assertEqual(len(page1.data["results"]), 20)
        self.assertIsNotNone(page1.data["next"])

        page2 = self.client.get(f"/api/lists/{email_list.id}/results/?page=2")
        self.assertEqual(len(page2.data["results"]), 5)

        filtered = self.client.get(f"/api/lists/{email_list.id}/results/?status=invalid")
        self.assertEqual(filtered.status_code, 200)
        self.assertEqual(filtered.data["count"], 3)

        bad_filter = self.client.get(f"/api/lists/{email_list.id}/results/?status=unknown")
        self.assertEqual(bad_filter.status_code, 400)

    def test_download_csv_prevents_formula_injection(self):
        email_list = EmailList.objects.create(created_by=self.user, name="Export", status="done")
        EmailResult.objects.create(
            email_list=email_list,
            email="=cmd|'/C calc'!A0",
            status="invalid",
            reason="+SUM(1,1)",
        )
        EmailResult.objects.create(
            email_list=email_list,
            email="@evil@example.com",
            status="invalid",
            reason="-alert",
        )
        EmailResult.objects.create(
            email_list=email_list,
            email="alice@example.com",
            status="valid",
            reason="Format and domain OK",
        )

        response = self.client.get(f"/api/lists/{email_list.id}/download/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "text/csv")
        self.assertIn("attachment;", response["Content-Disposition"])

        rows = list(csv.reader(io.StringIO(response.content.decode("utf-8"))))
        self.assertEqual(rows[0], ["email", "status", "reason"])
        self.assertEqual(rows[1], ["'=cmd|'/C calc'!A0", "invalid", "'+SUM(1,1)"])
        self.assertEqual(rows[2], ["'@evil@example.com", "invalid", "'-alert"])
        self.assertEqual(rows[3], ["alice@example.com", "valid", "Format and domain OK"])

        filtered = self.client.get(f"/api/lists/{email_list.id}/download/?status=valid")
        filtered_rows = list(csv.reader(io.StringIO(filtered.content.decode("utf-8"))))
        self.assertEqual(len(filtered_rows), 2)
        self.assertEqual(filtered_rows[1][0], "alice@example.com")

    def test_download_csv_accepts_text_csv_header(self):
        email_list = EmailList.objects.create(created_by=self.user, name="Accept", status="done")
        EmailResult.objects.create(
            email_list=email_list,
            email="=bad@example.com",
            status="invalid",
            reason="Wrong format",
        )

        response = self.client.get(
            f"/api/lists/{email_list.id}/download/",
            HTTP_ACCEPT="text/csv",
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "text/csv")
        rows = list(csv.reader(io.StringIO(response.content.decode("utf-8"))))
        self.assertEqual(rows, [["email", "status", "reason"], ["'=bad@example.com", "invalid", "Wrong format"]])

        bad_filter = self.client.get(
            f"/api/lists/{email_list.id}/download/?status=unknown",
            HTTP_ACCEPT="text/csv",
        )
        self.assertEqual(bad_filter.status_code, 400)
        self.assertIn("Invalid status filter", bad_filter.content.decode("utf-8"))

    def test_cors_header_for_vite_origin(self):
        email_list = EmailList.objects.create(created_by=self.user, name="CORS", status="done")

        response = self.client.get(
            f"/api/lists/{email_list.id}/progress/",
            HTTP_ORIGIN="http://localhost:5173",
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.headers.get("Access-Control-Allow-Origin"),
            "http://localhost:5173",
        )


class UserIsolationTest(TestCase):
    def setUp(self):
        self.user_a = User.objects.create_user(username="user_a", password="secret")
        self.user_b = User.objects.create_user(username="user_b", password="secret")

        self.token_a = Token.objects.create(user=self.user_a)
        self.token_b = Token.objects.create(user=self.user_b)

        self.list_a = EmailList.objects.create(created_by=self.user_a, name="Alice List", status="done")
        self.list_b = EmailList.objects.create(created_by=self.user_b, name="Bob List", status="done")

    def test_unauthenticated_requests_rejected(self):
        client = APIClient()
        self.assertEqual(client.get("/api/lists/").status_code, 401)
        self.assertEqual(client.post("/api/lists/", {"text": "a@example.com"}).status_code, 401)
        self.assertEqual(client.get(f"/api/lists/{self.list_a.id}/progress/").status_code, 401)
        self.assertEqual(client.get(f"/api/lists/{self.list_a.id}/results/").status_code, 401)
        self.assertEqual(client.get(f"/api/lists/{self.list_a.id}/download/").status_code, 401)

    def test_user_sees_only_own_lists(self):
        client = APIClient()
        client.credentials(HTTP_AUTHORIZATION=f"Token {self.token_a.key}")

        response = client.get("/api/lists/")
        self.assertEqual(response.status_code, 200)
        names = [item["name"] for item in response.data]
        self.assertEqual(names, ["Alice List"])

        self.assertEqual(client.get(f"/api/lists/{self.list_b.id}/progress/").status_code, 404)
        self.assertEqual(client.get(f"/api/lists/{self.list_b.id}/results/").status_code, 404)
        self.assertEqual(client.get(f"/api/lists/{self.list_b.id}/download/").status_code, 404)


class SwaggerDocsTest(TestCase):
    def test_schema_and_docs_load_with_token_auth_and_file_upload(self):
        client = APIClient()

        docs = client.get("/api/docs/")
        self.assertEqual(docs.status_code, 200)

        schema = client.get("/api/schema/?format=json")
        self.assertEqual(schema.status_code, 200)
        body = schema.json()

        self.assertIn("tokenAuth", body["components"]["securitySchemes"])
        upload_schema = body["paths"]["/api/lists/"]["post"]["requestBody"]["content"][
            "multipart/form-data"
        ]["schema"]
        if "$ref" in upload_schema:
            ref_name = upload_schema["$ref"].split("/")[-1]
            upload_schema = body["components"]["schemas"][ref_name]
        self.assertEqual(upload_schema["properties"]["file"]["format"], "binary")
