from django.urls import path
from . import views

urlpatterns = [
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('register/', views.register_view, name='register'),
    path('profile/', views.profile_view, name='profile'),
    # CV trực tuyến
    path('cv/builder/', views.cv_builder_view, name='cv_builder'),
    path('cv/preview/', views.cv_preview_view, name='cv_preview'),
    path('cv/export-pdf/', views.cv_export_pdf_view, name='cv_export_pdf'),
]

