from django.contrib import admin

from .notifications import notify_application_status_changed
from .models import Application, ApplicationStatusHistory, JobAlert, Notification, SavedJob


@admin.register(Application)
class ApplicationAdmin(admin.ModelAdmin):
    list_display = ['student', 'job', 'cv_source', 'status', 'applied_at']
    list_filter = ['status', 'cv_source']
    search_fields = ['student__full_name', 'job__title']

    def save_model(self, request, obj, form, change):
        previous_status = None
        if change:
            previous_status = Application.objects.filter(pk=obj.pk).values_list('status', flat=True).first()
        super().save_model(request, obj, form, change)
        if previous_status is not None and previous_status != obj.status:
            ApplicationStatusHistory.objects.create(
                application=obj,
                from_status=previous_status,
                to_status=obj.status,
                note=obj.note,
                changed_by=request.user,
            )
            notify_application_status_changed(obj, obj.status)


@admin.register(SavedJob)
class SavedJobAdmin(admin.ModelAdmin):
    list_display = ['student', 'job', 'saved_at']


@admin.register(ApplicationStatusHistory)
class ApplicationStatusHistoryAdmin(admin.ModelAdmin):
    list_display = ['application', 'from_status', 'to_status', 'changed_by', 'changed_at']
    list_filter = ['to_status', 'changed_at']
    search_fields = ['application__student__full_name', 'application__job__title', 'changed_by__email']
    readonly_fields = ['application', 'from_status', 'to_status', 'note', 'changed_by', 'changed_at']


@admin.register(JobAlert)
class JobAlertAdmin(admin.ModelAdmin):
    list_display = ['name', 'student', 'keyword', 'location', 'job_type', 'email_enabled', 'created_at']
    list_filter = ['job_type', 'email_enabled', 'created_at']
    search_fields = ['name', 'student__full_name', 'keyword', 'location']


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ['title', 'recipient', 'kind', 'created_at', 'read_at', 'email_sent']
    list_filter = ['kind', 'email_sent', 'created_at']
    search_fields = ['title', 'recipient__email', 'message']
    readonly_fields = ['recipient', 'kind', 'title', 'message', 'target_url', 'created_at', 'read_at', 'email_sent']
