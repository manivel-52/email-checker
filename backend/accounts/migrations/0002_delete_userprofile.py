from django.db import migrations


class Migration(migrations.Migration):
    dependencies = [
        ("accounts", "0001_initial"),
        ("lists", "0002_emaillist_created_by"),
    ]

    operations = [
        migrations.DeleteModel(
            name="UserProfile",
        ),
    ]
