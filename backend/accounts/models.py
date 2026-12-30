from django.conf import settings
from django.db import models

from lists.models import Company


class UserProfile(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="profile",
    )
    company = models.ForeignKey(
        Company,
        on_delete=models.CASCADE,
        related_name="profiles",
    )

    def __str__(self):
        return f"{self.user.username} ({self.company.name})"
