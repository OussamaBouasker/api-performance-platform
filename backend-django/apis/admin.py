from django.contrib import admin

from .models import Api


@admin.register(Api)
class ApiAdmin(admin.ModelAdmin):
    list_display = ('id', 'name', 'user', 'status', 'created_at', 'updated_at')
    list_filter = ('status', 'created_at', 'updated_at')
    search_fields = ('name', 'base_url', 'description', 'user__email', 'user__username')
    ordering = ('-created_at',)
