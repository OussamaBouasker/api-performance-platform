from django.contrib import admin

from .models import Api, ApiAuthConfig, Endpoint


@admin.register(Api)
class ApiAdmin(admin.ModelAdmin):
    list_display = ('id', 'name', 'user', 'status', 'created_at', 'updated_at')
    list_filter = ('status', 'created_at', 'updated_at')
    search_fields = ('name', 'base_url', 'description', 'user__email', 'user__username')
    ordering = ('-created_at',)


@admin.register(ApiAuthConfig)
class ApiAuthConfigAdmin(admin.ModelAdmin):
    list_display = ('id', 'api', 'auth_type', 'api_key_location', 'created_at')
    list_filter = ('auth_type', 'api_key_location', 'created_at')
    search_fields = ('api__name', 'api__base_url')
    ordering = ('-created_at',)


@admin.register(Endpoint)
class EndpointAdmin(admin.ModelAdmin):
    list_display = ('id', 'name', 'api', 'method', 'path', 'expected_status_code', 'requires_auth', 'created_at')
    list_filter = ('method', 'expected_status_code', 'requires_auth', 'created_at')
    search_fields = ('name', 'path', 'description', 'api__name', 'api__base_url')
    ordering = ('-created_at',)
