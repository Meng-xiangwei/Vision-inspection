from django.urls import path
from . import views
from django.urls import path
from .views import (
    manage_users, edit_user, toggle_user_status, delete_user, reset_user_password
)
urlpatterns = [
    # 反馈管理
    path('manage_feedback/', views.manage_feedback_view, name='manage_feedback'),
    path('process_feedback/<int:feedback_id>/', views.process_feedback, name='process_feedback'),

    # 公告管理
    path('announcement_management/', views.announcement_management, name='announcement_management'),
    path('create_announcement/', views.create_announcement, name='create_announcement'),
    path('edit_announcement/<int:announcement_id>/', views.edit_announcement, name='edit_announcement'),
    path('delete_announcement/<int:announcement_id>/', views.delete_announcement, name='delete_announcement'),
    path('announcement_detail/<int:announcement_id>/', views.announcement_detail, name='announcement_detail'),
    path('manage_users/', manage_users, name='manage_users'),
    path('edit_user/<int:user_id>/', edit_user, name='edit_user'),
    path('toggle_user_status/<int:user_id>/', toggle_user_status, name='toggle_user_status'),
    path('delete_user/<int:user_id>/', delete_user, name='delete_user'),
    path('reset_user_password/<int:user_id>/', reset_user_password, name='reset_user_password'),
]
