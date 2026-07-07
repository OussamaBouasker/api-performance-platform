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
