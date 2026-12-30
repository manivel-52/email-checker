from django.contrib import admin

from .models import EmailList, EmailResult


@admin.register(EmailList)
class EmailListAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "created_by", "status", "created_at")
    list_filter = ("status", "created_by")
    search_fields = ("name",)


@admin.register(EmailResult)
class EmailResultAdmin(admin.ModelAdmin):
    list_display = ("id", "email", "email_list", "status", "reason")
    list_filter = ("status", "email_list")
    search_fields = ("email", "reason")
