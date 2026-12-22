from django.contrib import admin

from mareate.admin_parroquia import ParroquiaAdminMixin

from .models import Project, Song, VoiceTrack


@admin.register(Project)
class ProjectAdmin(ParroquiaAdminMixin, admin.ModelAdmin):
    parish_path = "parish"
    parish_field = "parish"
    list_display = ("name", "date", "parish")


@admin.register(Song)
class SongAdmin(ParroquiaAdminMixin, admin.ModelAdmin):
    parish_path = "project__parish"
    list_display = ("title", "project", "order")
    list_filter = ("project",)


@admin.register(VoiceTrack)
class VoiceTrackAdmin(ParroquiaAdminMixin, admin.ModelAdmin):
    parish_path = "song__project__parish"
    list_display = ("instrument", "song")
