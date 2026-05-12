from django.urls import path
from . import views
from .views import home, register, profile, update_profile, change_password, feedback_view, announcement_detail
from django.contrib.auth.views import LoginView, LogoutView
from .agent_api import ask_agriculture_agent, api_wechat_agent

urlpatterns = [
    # 首页
    path('', home, name='home'),

    path('management', views.management, name='management'),
    path('management/announcement/', views.announcement_management_view, name='announcement_management'),

    # 用户注册、登录、登出
    path('register/', register, name='register'),
    path('login/', LoginView.as_view(template_name='login.html'), name='login'),
    path('logout/', LogoutView.as_view(next_page='/'), name='logout'),

    # 用户个人资料
    path('profile/', profile, name='profile'),
    path('profile/update/', update_profile, name='update_profile'),
    path('profile/change_password/', change_password, name='change_password'),

    # 反馈系统
    path('feedback/', views.feedback_view, name='feedback_view'),
    path('manage/feedback/', views.manage_feedback_view, name='manage_feedback'),
    path('manage/feedback/<int:feedback_id>/', views.process_feedback, name='process_feedback'),
    path('toggle_feedback_status/<int:feedback_id>/', views.toggle_feedback_status, name='toggle_feedback_status'),

    # 【修复冲突】：管理员删除与用户删除区分路径
    path('delete_feedback/<int:feedback_id>/', views.delete_feedback, name='delete_feedback'),
    path('user_delete_feedback/<int:feedback_id>/', views.delete_user_feedback, name='delete_user_feedback'),

    # 公告详情
    path('announcement/<int:announcement_id>/', announcement_detail, name='announcement_detail'),

    # =========================================================================
    # 🌟 智能体与视觉管线 (AI Agents)
    # =========================================================================
    path('api/agent/chat/', ask_agriculture_agent, name='ask_agriculture_agent'),
    path('api/wechat/agent/', api_wechat_agent, name='api_wechat_agent'),

    # =========================================================================
    # 🌟 数据飞轮核心模块 (Hard Sample Mining)
    # =========================================================================
    # 接收前端点击入库的 API
    path('api/report_error/', views.report_error, name='report_error'),
    # 给新大屏提取数据的 API
    path('api/hard_samples/', views.get_hard_samples, name='get_hard_samples'),
    # 渲染【深层特征矿场】酷炫页面的路由
    path('hard-samples/', views.hard_samples_dashboard, name='hard_samples_dashboard'),
    path('api/login/', views.api_login, name='api_login'),
    path('api/register/', views.api_register, name='api_register'),
]