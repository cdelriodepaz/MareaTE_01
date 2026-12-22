from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import ParishUser


@admin.register(ParishUser)
class ParishUserAdmin(UserAdmin):
    """Admin de usuarios basado en el de Django: cifra las contraseñas
    (el ModelAdmin genérico las guardaba tal cual) y añade la parroquia."""

    list_display = ("username", "email", "parish", "is_staff", "is_superuser")
    list_filter = ("is_staff", "is_superuser", "parish", "groups")
    fieldsets = UserAdmin.fieldsets + (("Parroquia", {"fields": ("parish",)}),)

    # Solo un superusuario gestiona usuarios. Si no, quien pudiera editar
    # usuarios podría darse a sí mismo permisos de superusuario.
    def has_module_permission(self, request):
        return request.user.is_superuser

    def has_view_permission(self, request, obj=None):
        return request.user.is_superuser

    def has_add_permission(self, request):
        return request.user.is_superuser

    def has_change_permission(self, request, obj=None):
        return request.user.is_superuser

    def has_delete_permission(self, request, obj=None):
        return request.user.is_superuser
