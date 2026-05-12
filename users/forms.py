from django import forms
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from users.models import Feedback  # 使用 management 中的 Feedback 模型
class CustomUserCreationForm(forms.ModelForm):
    password1 = forms.CharField(label="Password", widget=forms.PasswordInput)
    password2 = forms.CharField(label="Confirm Password", widget=forms.PasswordInput)

    class Meta:
        model = User
        fields = ['username', 'email']

    def clean_password2(self):
        password1 = self.cleaned_data.get('password1')
        password2 = self.cleaned_data.get('password2')
        if password1 != password2:
            raise ValidationError("两次输入的密码不匹配")
        if len(password1) < 8:
            raise ValidationError("密码长度不能少于8个字符")
        return password2

    def clean_username(self):
        username = self.cleaned_data.get('username')
        if User.objects.filter(username=username).exists():
            raise ValidationError("此用户名已被注册")
        return username

class UpdateProfileForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ['username', 'first_name', 'email']  # 包含用户名、昵称和电子邮件
        labels = {
            'username': '用户名',
            'first_name': '昵称',
            'email': '电子邮箱',
        }

class FeedbackForm(forms.ModelForm):
    class Meta:
        model = Feedback
        fields = ['message']
        widgets = {
            'message': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 5,
                'placeholder': '请输入您的反馈内容...',
            }),
        }