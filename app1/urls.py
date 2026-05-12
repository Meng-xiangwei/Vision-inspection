from django.contrib import admin
from django.urls import path

from django.conf import settings
from django.conf.urls.static import static  # 用于静态文件和媒体文件的配置
from . import views

urlpatterns = [
    path('predict/', views.predict, name='predict'),  # 首页：预测功能
    path('upload_image/', views.upload_image, name='upload_image'),  # 图片上传接口
    path('upload_video/', views.upload_video, name='upload_video'),  # 视频上传接口
    path('video_stream/', views.video_stream, name='video_stream'),  # 确保 URL 配置正确
    path('toggle_camera/', views.toggle_camera, name='toggle_camera'),  # 开关摄像头状态接口
    path('update_model/', views.update_model, name='update_model'),  # 更新模型权重
    path('get_models/', views.get_models, name='get_models'),  # 获取模型列表

]

# 添加静态文件和媒体文件的 URL 配置
if settings.DEBUG:  # 仅在调试模式下启用
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)  # 媒体文件
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)  # 静态文件
