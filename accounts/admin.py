from django.contrib import admin

from .models import AuditEvent, RequestLog, UserProfile


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "display_name", "role", "city", "email_confirmed", "updated_at")
    list_filter = ("role", "email_confirmed")
    search_fields = ("user__username", "display_name", "phone", "city")


class ReadOnlyAdmin(admin.ModelAdmin):
    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return request.user.is_superuser


@admin.register(RequestLog)
class RequestLogAdmin(ReadOnlyAdmin):
    list_display = ("created_at", "method", "path", "status_code", "duration_ms", "user", "ip_address")
    list_filter = ("method", "status_code")
    search_fields = ("path", "user__username", "ip_address", "user_agent")
    date_hierarchy = "created_at"


@admin.register(AuditEvent)
class AuditEventAdmin(ReadOnlyAdmin):
    list_display = ("created_at", "action", "user", "object_type", "object_id", "message")
    list_filter = ("action",)
    search_fields = ("message", "user__username", "object_id")
    date_hierarchy = "created_at"
