from django.conf import settings
from django.db import models


class Api(models.Model):
    class Status(models.TextChoices):
        ACTIVE = 'ACTIVE', 'ACTIVE'
        INACTIVE = 'INACTIVE', 'INACTIVE'
        TESTING = 'TESTING', 'TESTING'

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='apis',
    )
    name = models.CharField(max_length=200)
    base_url = models.URLField(max_length=1024)
    description = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.ACTIVE)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.name


class Endpoint(models.Model):
    class HttpMethod(models.TextChoices):
        GET = 'GET', 'GET'
        POST = 'POST', 'POST'
        PUT = 'PUT', 'PUT'
        PATCH = 'PATCH', 'PATCH'
        DELETE = 'DELETE', 'DELETE'

    api = models.ForeignKey(
        'apis.Api',
        on_delete=models.CASCADE,
        related_name='endpoints',
    )
    name = models.CharField(max_length=200)
    path = models.CharField(max_length=1024)
    method = models.CharField(max_length=10, choices=HttpMethod.choices)
    description = models.TextField(blank=True)
    expected_status_code = models.PositiveIntegerField(default=200)
    headers = models.JSONField(default=dict, blank=True)
    body = models.JSONField(default=dict, blank=True, null=True)
    requires_auth = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f'{self.name} ({self.api})'


class ApiAuthConfig(models.Model):
    class AuthType(models.TextChoices):
        NONE = 'NONE', 'NONE'
        BEARER_TOKEN = 'BEARER_TOKEN', 'BEARER_TOKEN'
        API_KEY = 'API_KEY', 'API_KEY'
        BASIC_AUTH = 'BASIC_AUTH', 'BASIC_AUTH'

    class ApiKeyLocation(models.TextChoices):
        HEADER = 'HEADER', 'HEADER'
        QUERY = 'QUERY', 'QUERY'

    api = models.OneToOneField(
        'apis.Api',
        on_delete=models.CASCADE,
        related_name='auth_config',
    )
    auth_type = models.CharField(max_length=20, choices=AuthType.choices, default=AuthType.NONE)
    bearer_token = models.TextField(blank=True, null=True)
    api_key_name = models.CharField(max_length=255, blank=True, null=True)
    api_key_value = models.TextField(blank=True, null=True)
    api_key_location = models.CharField(max_length=10, choices=ApiKeyLocation.choices, default=ApiKeyLocation.HEADER)
    username = models.CharField(max_length=255, blank=True, null=True)
    password = models.CharField(max_length=255, blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f'AuthConfig for {self.api}'
