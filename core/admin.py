from django.contrib import admin

from .models import Repository, DocumentChunk, ChatSession, Message


@admin.register(Repository)
class RepositoryAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "name",
        "user",
        "github_url",
        "cloned_path",
        "status",
        "indexed",
        "created_at",
    )
    list_filter = ("status", "indexed", "created_at")
    search_fields = ("name", "github_url", "cloned_path", "user__username", "user__email")
    readonly_fields = ("created_at",)


@admin.register(ChatSession)
class ChatSessionAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "repository", "created_at")
    list_filter = ("created_at",)
    search_fields = ("user__username", "user__email", "repository__name")
    readonly_fields = ("created_at",)


@admin.register(Message)
class MessageAdmin(admin.ModelAdmin):
    list_display = ("id", "session", "role", "created_at")
    list_filter = ("role", "created_at")
    search_fields = ("session__user__username", "session__user__email", "session__repository__name")
    readonly_fields = ("created_at",)


@admin.register(DocumentChunk)
class DocumentChunkAdmin(admin.ModelAdmin):
    list_display = ("id", "repository", "file_path")
    search_fields = ("repository__name", "file_path")
