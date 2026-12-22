from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from . import admin_views

urlpatterns = [
    path('django-admin/', admin.site.urls),
    path('accounts/', include('accounts.urls')),
    path('applications/', include('applications.urls')),
    path('messages/', include('conversations.urls')),
    path('', include('jobs.urls')),
    # Admin panel
    path('admin-panel/', admin_views.dashboard_view, name='admin_dashboard'),
    path('admin-panel/users/', admin_views.manage_users_view, name='admin_users'),
    path('admin-panel/users/<int:pk>/', admin_views.user_detail_view, name='admin_user_detail'),
    path('admin-panel/users/<int:pk>/ban/', admin_views.toggle_ban_user_view, name='toggle_ban_user'),
    path('admin-panel/jobs/', admin_views.manage_jobs_admin_view, name='admin_jobs'),
    path('admin-panel/jobs/<int:pk>/', admin_views.job_detail_admin_view, name='admin_job_detail'),
    path('admin-panel/jobs/<int:pk>/approve/', admin_views.approve_job_view, name='approve_job'),
    path('admin-panel/jobs/<int:pk>/status/', admin_views.change_job_status_view, name='admin_change_job_status'),
    path('admin-panel/students/', admin_views.manage_students_view, name='admin_students'),
    path('admin-panel/students/<int:pk>/', admin_views.student_detail_view, name='admin_student_detail'),
    path('admin-panel/employers/', admin_views.manage_employers_view, name='admin_employers'),
    path('admin-panel/employers/<int:pk>/', admin_views.employer_detail_view, name='admin_employer_detail'),
    path('admin-panel/employers/<int:pk>/verify/', admin_views.toggle_verify_employer_view, name='toggle_verify_employer'),
    path('admin-panel/statistics/', admin_views.statistics_view, name='admin_statistics'),
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
