from rest_framework import serializers

from .models import EmailList, EmailResult


class EmailListSerializer(serializers.ModelSerializer):
    created_by = serializers.CharField(
        source="created_by.username", read_only=True, default=None
    )
    total = serializers.SerializerMethodField()

    class Meta:
        model = EmailList
        fields = ("id", "created_by", "name", "status", "total", "created_at")

    def get_total(self, obj):
        return obj.results.count()


class EmailResultSerializer(serializers.ModelSerializer):
    class Meta:
        model = EmailResult
        fields = ("id", "email", "status", "reason")


class EmailListCreateRequestSerializer(serializers.Serializer):
    name = serializers.CharField(required=False, allow_blank=True)
    text = serializers.CharField(required=False, allow_blank=True)
    file = serializers.FileField(required=False)
