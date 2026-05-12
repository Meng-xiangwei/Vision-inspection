from django.db import models
from django.contrib.auth.models import User

# 1. 用户反馈模型 (整合版)
class Feedback(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, null=True, blank=True, verbose_name="用户")
    user_name = models.CharField(max_length=100, null=True, blank=True, verbose_name="用户名称") # 建议加上 null=True 防止旧数据报错
    email = models.EmailField(null=True, blank=True, verbose_name="邮箱")
    message = models.TextField(verbose_name="反馈内容")
    admin_reply = models.TextField(blank=True, null=True, verbose_name="管理员回复")
    is_processed = models.BooleanField(default=False, verbose_name="是否已处理")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="创建时间")
    processed_time = models.DateTimeField(blank=True, null=True, verbose_name="处理时间")

    def __str__(self):
        if self.user:
            return f"Feedback by {self.user.username} at {self.created_at}"
        return f"Feedback {self.id}"

    class Meta:
        verbose_name = "用户反馈"
        verbose_name_plural = "用户反馈"

# 2. 系统公告模型
class Announcement(models.Model):
    title = models.CharField(max_length=200)
    content = models.TextField()
    created_time = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.title

class HardSample(models.Model):
    # 存原图的路径或 URL
    image_url = models.CharField(max_length=500, verbose_name="原始图片路径")
    # AI 当时的误判结果 (比如: YOLO把什么认错了)
    ai_prediction = models.CharField(max_length=100, verbose_name="AI误判结果")
    # 农技专家（你）手工纠正的真实结果
    true_label = models.CharField(max_length=100, verbose_name="人工真实标签")
    # 记录时间
    created_at = models.DateTimeField(auto_now_add=True)
    # 标记这张图是否已经被你拿去重新训练过模型了
    is_retrained = models.BooleanField(default=False, verbose_name="是否已用于重训")

    def __str__(self):
        return f"把 [{self.true_label}] 错认成了 [{self.ai_prediction}]"