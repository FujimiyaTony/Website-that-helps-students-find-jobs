from django.contrib import admin

from .models import Conversation, DirectMessage


@admin.register(Conversation)
class ConversationAdmin(admin.ModelAdmin):
    list_display = ['student', 'employer', 'updated_at']
    search_fields = ['student__full_name', 'employer__company_name']


@admin.register(DirectMessage)
class DirectMessageAdmin(admin.ModelAdmin):
    list_display = ['conversation', 'sender', 'created_at', 'read_at']
    search_fields = ['body', 'sender__email']
    readonly_fields = ['conversation', 'sender', 'body', 'created_at', 'read_at']
