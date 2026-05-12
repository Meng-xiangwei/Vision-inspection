from django import forms
from users.models import Feedback
from .models import Announcement
class AdminReplyForm(forms.ModelForm):
    class Meta:
        model = Feedback
        fields = ['admin_reply']  # 只允许管理员编辑回复字段

class AnnouncementForm(forms.ModelForm):
    class Meta:
        model = Announcement
        fields = ['title', 'content', 'is_published']

from django import forms
from django.contrib.auth.models import User

class UserEditForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ['username', 'email', 'is_staff', 'is_active']
        labels = {
            'username': '用户名',
            'email': '邮箱',
            'is_staff': '是否为管理员',
            'is_active': '是否启用'
        }
