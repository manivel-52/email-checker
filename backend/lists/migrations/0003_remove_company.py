from django.db import migrations


class Migration(migrations.Migration):
    dependencies = [
        ("lists", "0002_emaillist_created_by"),
        ("accounts", "0002_delete_userprofile"),
    ]

    operations = [
        migrations.RemoveField(
            model_name="emaillist",
            name="company",
        ),
        migrations.DeleteModel(
            name="Company",
        ),
    ]
