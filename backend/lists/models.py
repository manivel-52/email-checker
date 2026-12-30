from django.db import models


class Company(models.Model):
    name = models.CharField(max_length=255)

    class Meta:
        verbose_name_plural = "companies"

    def __str__(self):
        return self.name


class EmailList(models.Model):
    STATUS_CHOICES = [
        ("pending", "Pending"),
        ("processing", "Processing"),
        ("done", "Done"),
    ]

    company = models.ForeignKey(
        Company, on_delete=models.CASCADE, related_name="email_lists"
    )
    name = models.CharField(max_length=255)
    status = models.CharField(
        max_length=20, choices=STATUS_CHOICES, default="pending"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name


class EmailResult(models.Model):
    STATUS_CHOICES = [
        ("pending", "Pending"),
        ("valid", "Valid"),
        ("invalid", "Invalid"),
        ("risky", "Risky"),
    ]

    email_list = models.ForeignKey(
        EmailList, on_delete=models.CASCADE, related_name="results"
    )
    email = models.CharField(max_length=254)
    status = models.CharField(
        max_length=20, choices=STATUS_CHOICES, default="pending"
    )
    reason = models.CharField(max_length=255, blank=True, default="")

    def __str__(self):
        return f"{self.email} ({self.status})"
