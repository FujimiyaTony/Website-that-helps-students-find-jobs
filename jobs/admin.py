from django.contrib import admin

from applications.notifications import notify_matching_job_alerts

from .models import Job


@admin.register(Job)
class JobAdmin(admin.ModelAdmin):
    list_display = ['title', 'employer', 'location', 'job_type', 'status', 'reviewed_by', 'reviewed_at', 'created_at']
    list_filter = ['status', 'job_type']
    search_fields = ['title', 'employer__company_name']
    readonly_fields = ['reviewed_by', 'reviewed_at']
    filter_horizontal = ['skill_tags']

    def save_model(self, request, obj, form, change):
        previous_status = None
        if change:
            previous_status = Job.objects.filter(pk=obj.pk).values_list('status', flat=True).first()
        super().save_model(request, obj, form, change)
        if obj.status == 'active' and previous_status != 'active':
            notify_matching_job_alerts(obj)
