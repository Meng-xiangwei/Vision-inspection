from django.db import transaction
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.admin.views.decorators import staff_member_required
from django.utils import timezone
from .models import Announcement
from users.models import Feedback
from .forms import AdminReplyForm, AnnouncementForm
from django.core.paginator import Paginator

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.models import User
from django.contrib import messages
from django.contrib.admin.views.decorators import staff_member_required
from django.core.paginator import Paginator
from .forms import UserEditForm

# 查看所有用户
@staff_member_required
def manage_users(request):
    users = User.objects.all().order_by('-date_joined')
    paginator = Paginator(users, 10)  # 每页 10 个用户
    page = request.GET.get('page')
    users_page = paginator.get_page(page)

    return render(request, 'manage_users.html', {'users_page': users_page})

# 编辑用户信息
@staff_member_required
def edit_user(request, user_id):
    user = get_object_or_404(User, id=user_id)

    if request.method == "POST":
        form = UserEditForm(request.POST, instance=user)
        if form.is_valid():
            form.save()
            messages.success(request, "用户信息已更新！")
            return redirect('manage_users')
    else:
        form = UserEditForm(instance=user)

    return render(request, 'edit_user.html', {'form': form, 'user': user})

# 禁用/启用用户账户
@staff_member_required
def toggle_user_status(request, user_id):
    user = get_object_or_404(User, id=user_id)
    user.is_active = not user.is_active
    user.save()
    status = "启用" if user.is_active else "禁用"
    messages.success(request, f"用户已{status}！")
    return redirect('manage_users')

# 删除用户
@staff_member_required
def delete_user(request, user_id):
    user = get_object_or_404(User, id=user_id)
    user.delete()
    messages.success(request, "用户已删除！")
    return redirect('manage_users')

# 重置用户密码
@staff_member_required
def reset_user_password(request, user_id):
    user = get_object_or_404(User, id=user_id)
    new_password = "new_password_123"  # 这里可以自定义密码生成逻辑
    user.set_password(new_password)
    user.save()
    messages.success(request, f"用户 {user.username} 的密码已重置为 {new_password}")
    return redirect('manage_users')

# 管理员查看未处理的反馈
@staff_member_required
def manage_feedback_view(request):
    # 获取未处理的反馈
    unprocessed_feedbacks = Feedback.objects.filter(is_processed=False).order_by('-created_at')
    unprocessed_paginator = Paginator(unprocessed_feedbacks, 10)  # 每页 10 条
    unprocessed_page = request.GET.get('unprocessed_page')
    unprocessed_feedbacks_page = unprocessed_paginator.get_page(unprocessed_page)

    # 获取已处理的反馈
    processed_feedbacks = Feedback.objects.filter(is_processed=True).order_by('-processed_time')
    processed_paginator = Paginator(processed_feedbacks, 10)  # 每页 10 条
    processed_page = request.GET.get('processed_page')
    processed_feedbacks_page = processed_paginator.get_page(processed_page)

    return render(request, 'manage_feedback.html', {
        'unprocessed_feedbacks_page': unprocessed_feedbacks_page,
        'processed_feedbacks_page': processed_feedbacks_page,
    })


# 管理员处理反馈
@staff_member_required
def process_feedback(request, feedback_id):
    feedback = get_object_or_404(Feedback, id=feedback_id)

    if request.method == 'POST':
        form = AdminReplyForm(request.POST, instance=feedback)
        if form.is_valid():
            with transaction.atomic():
                form.save()
                feedback.is_processed = True
                feedback.processed_time = timezone.now()  # 记录处理时间
                feedback.save()
                messages.success(request, '反馈已处理并回复！')
            return redirect('manage_feedback')
    else:
        form = AdminReplyForm(instance=feedback)

    return render(request, 'process_feedback.html', {'form': form, 'feedback': feedback})


# 公告管理主页
@staff_member_required
def announcement_management(request):
    announcements = Announcement.objects.all().order_by('-created_time')
    return render(request, 'announcement_management.html', {'announcements': announcements})


# 发布公告
@staff_member_required
def create_announcement(request):
    if request.method == "POST":
        form = AnnouncementForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "公告已发布！")
            return redirect('announcement_management')
    else:
        form = AnnouncementForm()

    return render(request, 'create_announcement.html', {'form': form})


# 编辑公告
@staff_member_required
def edit_announcement(request, announcement_id):
    announcement = get_object_or_404(Announcement, id=announcement_id)

    if request.method == "POST":
        form = AnnouncementForm(request.POST, instance=announcement)
        if form.is_valid():
            form.save()
            messages.success(request, "公告已更新！")
            return redirect('announcement_management')
    else:
        form = AnnouncementForm(instance=announcement)

    return render(request, 'edit_announcement.html', {'form': form, 'announcement': announcement})


# 删除公告
@staff_member_required
def delete_announcement(request, announcement_id):
    announcement = get_object_or_404(Announcement, id=announcement_id)
    announcement.delete()
    messages.success(request, "公告已删除！")
    return redirect('announcement_management')


# 公告详情页（可以用于查看和历史记录展示）
@staff_member_required
def announcement_detail(request, announcement_id):
    announcement = get_object_or_404(Announcement, id=announcement_id)
    return render(request, 'announcement_detail.html', {'announcement': announcement})