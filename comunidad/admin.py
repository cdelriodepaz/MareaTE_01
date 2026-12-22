from django.contrib import admin
from django.db import models
from tinymce.widgets import TinyMCE

from mareate.admin_parroquia import ParroquiaAdminMixin, es_gestor

from .models import Parish, Publication


@admin.register(Publication)
class PublicationAdmin(ParroquiaAdminMixin, admin.ModelAdmin):
    parish_path = "parish"
    parish_field = "parish"
    list_display = ("title", "date", "published", "parish")
    list_filter = ("published",)
    formfield_overrides = {
        models.TextField: {"widget": TinyMCE()},
    }


@admin.register(Parish)
class ParishAdmin(ParroquiaAdminMixin, admin.ModelAdmin):
    parish_path = "pk"
    list_display = ("name", "slug", "active")

    # El gestor edita los datos de su parroquia (horarios, contacto...),
    # pero no crea ni borra parroquias ni toca lo que cambia la web entera.
    def has_add_permission(self, request):
        return not es_gestor(request) and super().has_add_permission(request)

    def has_delete_permission(self, request, obj=None):
        return not es_gestor(request) and super().has_delete_permission(request, obj)

    def get_readonly_fields(self, request, obj=None):
        readonly = list(super().get_readonly_fields(request, obj))
        if es_gestor(request):
            readonly += ["slug", "active"]
        return readonly
