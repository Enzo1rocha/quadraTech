from django.contrib import admin

from .models import NotificationLog


@admin.register(NotificationLog)
class NotificationLogAdmin(admin.ModelAdmin):
    list_display = ['created_at', 'channel', 'recipient', 'template', 'status']
    list_filter = ['channel', 'status', 'template']
    search_fields = ['recipient', 'template']
    date_hierarchy = 'created_at'

    readonly_fields = [
        'id', 'channel', 'recipient', 'template',
        'status', 'error', 'metadata', 'created_at',
    ]

    # Log é append-only — não edita nem deleta pelo admin
    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
