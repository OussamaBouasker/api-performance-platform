from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import CustomUser


@admin.register(CustomUser)
class CustomUserAdmin(UserAdmin):
    fieldsets = (
        (None, {'fields': ('email', 'username', 'password')}),
        ('Personal info', {'fields': ('nom', 'prenom')}),
        ('Permissions', {'fields': ('is_active', 'is_email_verified', 'is_staff', 'is_superuser', 'role', 'groups', 'user_permissions')}),
        ('Important dates', {'fields': ('last_login', 'created_at', 'updated_at')}),
    )
    add_fieldsets = (
        (
            None,
            {
                'classes': ('wide',),
                'fields': ('email', 'username', 'nom', 'prenom', 'role', 'password1', 'password2'),
            },
        ),
    )
    list_display = ('email', 'username', 'nom', 'prenom', 'role', 'is_staff', 'is_active', 'is_email_verified')
    search_fields = ('email', 'username', 'nom', 'prenom')
    ordering = ('email',)
    readonly_fields = ('created_at', 'updated_at')
    filter_horizontal = ('groups', 'user_permissions')
