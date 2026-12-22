from django.urls import path

from . import views


urlpatterns = [
    path('', views.inbox_view, name='inbox'),
    path(
        '<int:pk>/updates/',
        views.conversation_updates_view,
        name='conversation_updates',
    ),
    path('<int:pk>/', views.conversation_detail_view, name='conversation_detail'),
    path(
        'start/student/<int:student_pk>/',
        views.start_with_student_view,
        name='start_conversation_student',
    ),
    path(
        'start/employer/<int:employer_pk>/',
        views.start_with_employer_view,
        name='start_conversation_employer',
    ),
]
