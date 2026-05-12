from django.urls import path
from . import views

app_name = 'federated'

urlpatterns = [
    path('api/heartbeat/', views.node_heartbeat, name='node_heartbeat'),
    path('api/upload/', views.upload_payload, name='upload_payload'),
    path('api/sync/', views.sync_model, name='sync_model'),
    path('dashboard/', views.federated_dashboard, name='dashboard'),
    path('api/add_node/', views.quick_add_node, name='quick_add_node'),

    # 📱 【新增】微信小程序数据汇聚专用接口
    path('api/wechat_upload/', views.wechat_federated_upload, name='wechat_upload'),
]