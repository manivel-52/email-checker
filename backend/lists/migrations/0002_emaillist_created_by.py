from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


def backfill_created_by(apps, schema_editor):
    EmailList = apps.get_model("lists", "EmailList")
    UserProfile = apps.get_model("accounts", "UserProfile")

    for email_list in EmailList.objects.filter(created_by__isnull=True):
        profile = (
            UserProfile.objects.filter(company_id=email_list.company_id)
            .order_by("id")
            .first()
        )
        if profile:
            email_list.created_by_id = profile.user_id
            email_list.save(update_fields=["created_by"])


class Migration(migrations.Migration):
    dependencies = [
        ("lists", "0001_initial"),
        ("accounts", "0001_initial"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.AddField(
            model_name="emaillist",
            name="created_by",
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.CASCADE,
                related_name="email_lists",
                to=settings.AUTH_USER_MODEL,
            ),
        ),
        migrations.RunPython(backfill_created_by, migrations.RunPython.noop),
    ]
