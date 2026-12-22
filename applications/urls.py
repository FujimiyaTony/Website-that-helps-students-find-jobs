from django.urls import path
from . import views

urlpatterns = [
    path('apply/<int:job_pk>/', views.apply_job_view, name='apply_job'),
    path('my-applications/', views.my_applications_view, name='my_applications'),
    path('notifications/', views.notifications_view, name='notifications'),
    path(
        'notifications/<int:pk>/read/',
        views.mark_notification_read_view,
        name='mark_notification_read',
    ),
    path(
        'notifications/read-all/',
        views.mark_all_notifications_read_view,
        name='mark_all_notifications_read',
    ),
    path('job-alerts/', views.job_alerts_view, name='job_alerts'),
    path('job-alerts/<int:pk>/delete/', views.delete_job_alert_view, name='delete_job_alert'),
    path('saved-jobs/', views.saved_jobs_view, name='saved_jobs'),
    path('job/<int:job_pk>/applications/', views.job_applications_view, name='job_applications'),
    path('application/<int:pk>/online-cv/', views.application_online_cv_view, name='application_online_cv'),
    path('application/<int:pk>/status/', views.update_application_status_view, name='update_application_status'),
    path('save/<int:job_pk>/', views.toggle_save_job_view, name='toggle_save_job'),
]
