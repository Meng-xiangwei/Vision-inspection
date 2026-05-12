from django.urls import path
from . import views

app_name = 'train'

urlpatterns = [
    path('', views.train_model, name='train_model'),
    path('progress/<int:config_id>/', views.get_train_progress, name='get_train_progress'),  # 添加进度查询的URL
]