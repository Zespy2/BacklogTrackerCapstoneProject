from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import JournalEntry, MediaItem, User

# Show accounts on the admin site (http://127.0.0.1:8000/admin/) using
# Django's standard user screens.
admin.site.register(User, UserAdmin)



@admin.register(JournalEntry)
class JournalEntryAdmin(admin.ModelAdmin):
    list_display = ("game_title", "user", "created_at")
    search_fields = ("game_title", "body", "user__username")


@admin.register(MediaItem)
class MediaItemAdmin(admin.ModelAdmin):
    list_display = ("game_title", "kind", "user", "size", "created_at")
    list_filter = ("kind",)
    search_fields = ("game_title", "caption", "user__username")