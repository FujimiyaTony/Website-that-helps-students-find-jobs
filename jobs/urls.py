from django.urls import path
from . import views

urlpatterns = [
    path('', views.home_view, name='home'),
    path('jobs/advisor/', views.job_advisor_view, name='job_advisor'),
    path('jobs/<int:pk>/', views.job_detail_view, name='job_detail'),
    path('jobs/post/', views.post_job_view, name='post_job'),
    path('jobs/<int:pk>/edit/', views.edit_job_view, name='edit_job'),
    path('jobs/<int:pk>/delete/', views.delete_job_view, name='delete_job'),
    path('employer/jobs/', views.manage_jobs_view, name='manage_jobs'),
    path('employer/candidates/', views.search_candidates_view, name='search_candidates'),
]
