from django.contrib import admin

from .models import Company, EmailList, EmailResult


@admin.register(Company)
class CompanyAdmin(admin.ModelAdmin):
    list_display = ("id", "name")
    search_fields = ("name",)


@admin.register(EmailList)
class EmailListAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "company", "status", "created_at")
    list_filter = ("status", "company")
    search_fields = ("name",)


@admin.register(EmailResult)
class EmailResultAdmin(admin.ModelAdmin):
    list_display = ("id", "email", "email_list", "status", "reason")
    list_filter = ("status", "email_list")
    search_fields = ("email", "reason")
