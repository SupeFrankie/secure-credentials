# sharing/admin.py
from django.contrib import admin
from .models import CredentialShare

@admin.register(CredentialShare)
class CredentialShareAdmin(admin.ModelAdmin):
    list_display = ('credential', 'shared_by', 'shared_with', 'permission', 'status', 'shared_at')
    list_filter = ('permission', 'status', 'shared_at')
    search_fields = ('credential__title', 'shared_by__email', 'shared_with__email')
    readonly_fields = ('shared_at', 'accepted_at')
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related(
            'credential', 'shared_by', 'shared_with'
        )