from django.contrib import admin

from .models import UserProfile


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "company")
    list_filter = ("company",)
    search_fields = ("user__username", "company__name")
