from django.contrib.auth.models import User
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.forms import UserCreationForm
from django.contrib import messages
from django.contrib.auth.views import LoginView, LogoutView
from django.contrib.auth.decorators import login_required
from django.http import HttpResponseRedirect, JsonResponse
import logging

from management.forms import AdminReplyForm
from .forms import CustomUserCreationForm
from django.contrib.auth import login
from django.core.exceptions import ValidationError
from .forms import UpdateProfileForm
from django.contrib.auth.forms import PasswordChangeForm
from django.contrib.auth import update_session_auth_hash
from django.contrib.admin.views.decorators import staff_member_required
from .forms import FeedbackForm
from management.models import Announcement  # 从 management 应用中导入 Announcement 模型
from .models import Feedback
from models.models import ModelFile
from django.views.decorators.csrf import csrf_exempt
import json
from .models import HardSample # 引入你刚写的模型

# 注册视图
def register(request):
    if request.method == "POST":
        form = CustomUserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, "注册成功！")
            return redirect("home")
        else:
            for field, errors in form.errors.items():
                for error in errors:
                    messages.error(request, f"在 {field} 字段中：{error}")
    else:
        form = CustomUserCreationForm()

    return render(request, "register.html", {"form": form})


# 登录
class CustomLoginView(LoginView):
    template_name = "login.html"


# 登出
class CustomLogoutView(LogoutView):
    next_page = '/'

    def dispatch(self, request, *args, **kwargs):
        logging.debug(f"User {request.user} is logging out.")
        return super().dispatch(request, *args, **kwargs)


# 首页视图（修正字段名错误）
def home(request):
    announcements = Announcement.objects.all().order_by('-created_time')[:5]  # 使用正确的字段名
    return render(request, 'home.html', {'announcements': announcements})


# 公告详情视图（保留带 @login_required 的版本）
@login_required
def announcement_detail(request, announcement_id):
    announcement = get_object_or_404(Announcement, id=announcement_id)
    return render(request, 'announcement_detail.html', {'announcement': announcement})


@staff_member_required
def announcement_management_view(request):
    return render(request, 'announcement_management.html')


@login_required
def profile(request):
    models = ModelFile.objects.filter(uploaded_by=request.user)
    return render(request, 'profile.html', {'models': models})


@login_required
def update_profile(request):
    if request.method == "POST":
        form = UpdateProfileForm(request.POST, instance=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, "个人信息已更新！")
            return redirect('profile')
    else:
        form = UpdateProfileForm(instance=request.user)
    return render(request, 'update_profile.html', {'form': form})


@login_required
def change_password(request):
    if request.method == "POST":
        form = PasswordChangeForm(user=request.user, data=request.POST)
        if form.is_valid():
            user = form.save()
            update_session_auth_hash(request, user)
            messages.success(request, "密码已更新！")
            return redirect('profile')
    else:
        form = PasswordChangeForm(user=request.user)
    return render(request, 'change_password.html', {'form': form})


@staff_member_required
def management(request):
    return render(request, 'management.html')


# 用户提交反馈
@login_required
def feedback_view(request):
    if request.method == 'POST':
        form = FeedbackForm(request.POST)
        if form.is_valid():
            feedback = form.save(commit=False)
            feedback.user = request.user
            feedback.save()
            messages.success(request, '感谢您的反馈！')
            return redirect('feedback_view')
    else:
        form = FeedbackForm()

    # 获取当前用户的所有反馈，按提交时间降序排列
    user_feedbacks = Feedback.objects.filter(user=request.user).order_by('-created_at')
    return render(request, 'feedback.html', {'form': form, 'user_feedbacks': user_feedbacks})

# 用户删除反馈
@login_required
def delete_user_feedback(request, feedback_id):
    feedback = get_object_or_404(Feedback, id=feedback_id, user=request.user)  # 确保用户只能删除自己的反馈
    if request.method == 'POST':
        feedback.delete()
        return JsonResponse({'success': True, 'message': '反馈已删除！', 'feedback_id': feedback_id})
    return JsonResponse({'success': False, 'message': '无效请求'}, status=400)


# 管理员查看反馈列表（增加筛选和分页功能）
@staff_member_required
def manage_feedback_view(request):
    # 获取筛选条件
    status_filter = request.GET.get('status', 'all')  # 默认显示所有反馈
    search_query = request.GET.get('search', '')

    # 根据筛选条件过滤反馈
    feedback_list = Feedback.objects.all()
    if status_filter == 'processed':
        feedback_list = feedback_list.filter(is_processed=True)
    elif status_filter == 'unprocessed':
        feedback_list = feedback_list.filter(is_processed=False)

    # 根据搜索查询过滤反馈
    if search_query:
        feedback_list = feedback_list.filter(content__icontains=search_query)

    # 按时间排序
    feedback_list = feedback_list.order_by('-created_at')

    return render(request, 'manage_feedback.html', {
        'feedback_list': feedback_list,
        'status_filter': status_filter,
        'search_query': search_query,
    })


# 管理员处理反馈
@staff_member_required
def process_feedback(request, feedback_id):
    feedback = get_object_or_404(Feedback, id=feedback_id)
    if request.method == 'POST':
        form = AdminReplyForm(request.POST, instance=feedback)
        if form.is_valid():
            form.save()
            feedback.is_processed = True
            feedback.save()
            messages.success(request, '反馈已处理并回复！')
            return redirect('manage_feedback')
    else:
        form = AdminReplyForm(instance=feedback)
    return render(request, 'process_feedback.html', {'form': form, 'feedback': feedback})


# 管理员删除反馈
@staff_member_required
def delete_feedback(request, feedback_id):
    feedback = get_object_or_404(Feedback, id=feedback_id)
    if request.method == 'POST':
        feedback.delete()
        messages.success(request, '反馈已删除！')
        return redirect('manage_feedback')
    return render(request, '/', {'feedback': feedback})


# 管理员标记反馈为已处理/未处理
@staff_member_required
def toggle_feedback_status(request, feedback_id):
    feedback = get_object_or_404(Feedback, id=feedback_id)
    if request.method == 'POST':
        feedback.is_processed = not feedback.is_processed
        feedback.save()
        messages.success(request, f'反馈已标记为{"已处理" if feedback.is_processed else "未处理"}！')
        return redirect('manage_feedback')
    return JsonResponse({'error': '无效请求'}, status=400)


# =====================================================================
# 🚀 独家底层数据飞轮：困难样本挖掘 (Hard Sample Mining) 接口区
# =====================================================================
@csrf_exempt
def report_error(request):
    """前端点击纠偏时，接收特征并入库"""
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            img_url = data.get('image_url')
            ai_pred = data.get('ai_prediction')
            true_label = data.get('true_label')

            # 写入你的“独家底层数据库”
            HardSample.objects.create(
                image_url=img_url,
                ai_prediction=ai_pred,
                true_label=true_label
            )
            return JsonResponse({'status': 'success', 'message': '特征已入库'})
        except Exception as e:
            return JsonResponse({'status': 'error', 'error': str(e)})
    return JsonResponse({'status': 'error', 'error': 'Method not allowed'})


@csrf_exempt
def get_hard_samples(request):
    """提取数据库里的错题本，发给独立大屏渲染"""
    if request.method == 'GET':
        try:
            samples = HardSample.objects.all().order_by('-created_at')[:100]
            data_list = []
            for s in samples:
                data_list.append({
                    "image_url": s.image_url,
                    "ai_prediction": s.ai_prediction,
                    "true_label": s.true_label,
                    "date": s.created_at.strftime("%Y-%m-%d %H:%M"),
                    "is_retrained": getattr(s, 'is_retrained', False)
                })
            return JsonResponse({"status": "success", "data": data_list})
        except Exception as e:
            return JsonResponse({"status": "error", "error": str(e)}, status=500)
    return JsonResponse({"error": "仅支持 GET"}, status=405)


def hard_samples_dashboard(request):
    """渲染全新独立功能页面：深层特征矿场"""
    return render(request, 'hard_samples.html')


# 🚨 注意：需要在文件最上方补充这两个导入
from django.contrib.auth import authenticate
from federated.models import FederatedClientNode  # 导入联邦节点模型


# =====================================================================
# 📱 移动端/小程序专属 JSON 登录接口 (联动联邦星图)
# =====================================================================
@csrf_exempt
def api_login(request):
    """小程序账号密码登录，并自动激活/绑定联邦节点"""
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            username = data.get('username')
            password = data.get('password')

            # 1. 校验网页端注册的账号密码
            user = authenticate(username=username, password=password)

            if user is not None:
                # 2. 账号正确！将该网页用户转化为“联邦节点”
                # 我们用 USER_加上他的 ID 作为全网唯一的通信秘钥
                unique_api_key = f"USER_NODE_{user.id}"

                node, created = FederatedClientNode.objects.get_or_create(
                    api_key=unique_api_key,
                    defaults={
                        'node_name': f"👤 指挥官: {user.username}",  # 节点名字就是他的用户名
                        'region': "全域协同防区",
                        'is_online': True,
                        'hardware_status': "Mobile App Linked"
                    }
                )

                # 更新心跳状态
                node.is_online = True
                node.save()

                return JsonResponse({
                    'status': 'success',
                    'message': '登录成功，联邦节点已激活！',
                    'user_id': unique_api_key,  # 把联邦秘钥发给小程序
                    'username': user.username
                })
            else:
                return JsonResponse({'status': 'error', 'error': '账号或密码错误！'})
        except Exception as e:
            return JsonResponse({'status': 'error', 'error': str(e)})

    return JsonResponse({'error': '仅支持 POST'}, status=405)

# 确保文件顶部有这个导入（如果没有的话）：
# from federated.models import FederatedClientNode

# =====================================================================
# 📱 移动端/小程序专属 JSON 注册接口 (联动 Django Auth 与 联邦星图)
# =====================================================================
@csrf_exempt
def api_register(request):
    """小程序注册新账号，并自动生成联邦节点"""
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            username = data.get('username')
            password = data.get('password')

            if not username or not password:
                return JsonResponse({'status': 'error', 'error': '账号和密码不能为空！'})

            # 1. 检查账号是否已存在（与网页端数据库同步防重）
            if User.objects.filter(username=username).exists():
                return JsonResponse({'status': 'error', 'error': '该账号已被指挥官注册，请更换代号！'})

            # 2. 在 Django Auth 系统中创建真正的 User
            user = User.objects.create_user(username=username, password=password)

            # 3. 同步在联邦星图注册节点
            unique_api_key = f"USER_NODE_{user.id}"
            node = FederatedClientNode.objects.create(
                api_key=unique_api_key,
                node_name=f"👤 指挥官: {user.username}",
                region="移动侦查防区",
                is_online=True,
                hardware_status="Mobile App Registered"
            )

            return JsonResponse({
                'status': 'success',
                'message': '注册成功，联邦节点已激活！',
                'user_id': unique_api_key,
                'username': user.username
            })
        except Exception as e:
            return JsonResponse({'status': 'error', 'error': str(e)})

    return JsonResponse({'error': '仅支持 POST'}, status=405)