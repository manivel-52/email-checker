from celery import shared_task

from checker.pipeline import check_email

from .models import EmailList, EmailResult


@shared_task
def check_email_list(email_list_id):
    email_list = EmailList.objects.get(pk=email_list_id)
    email_list.status = "processing"
    email_list.save(update_fields=["status"])

    pending_results = EmailResult.objects.filter(
        email_list=email_list, status="pending"
    ).order_by("id")

    for result in pending_results:
        result.status, result.reason = check_email(result.email)
        result.save(update_fields=["status", "reason"])

    email_list.status = "done"
    email_list.save(update_fields=["status"])
