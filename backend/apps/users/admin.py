from django.contrib import admin
from .models import User, PasswordResetToken

# Register your models here.

admin.site.register(User)

@admin.register(PasswordResetToken)
class PasswordResetTokenAdmin(admin.ModelAdmin):
    list_display = ['user', 'created_at', 'expires_at', 'used_at']
    list_filter = ['used_at']
    search_fields = ['user__email']
    date_hierarchy = 'created_at'

    readonly_fields = [
        'id', 'user', 'token_hash', 'expires_at', 'used_at', 'created_at',
    ]

    # Token é append-only — não edita nem deleta pelo admin
    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
