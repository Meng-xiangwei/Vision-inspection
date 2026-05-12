from django.urls import path
from . import views

urlpatterns = [
    path('upload/', views.upload_model, name='upload_model'),
    path('edit/<int:pk>/', views.edit_model, name='edit_model'),
    path('delete/<int:pk>/', views.delete_model, name='delete_model'),
    path('list/', views.model_list, name='model_list'),
]
