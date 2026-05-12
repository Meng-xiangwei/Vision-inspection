from django.db import models
from django.contrib.auth.models import User

class ModelFile(models.Model):
    name = models.CharField(max_length=255, verbose_name="模型名称")
    description = models.TextField(blank=True, verbose_name="模型描述")
    model_file = models.FileField(upload_to='models/', verbose_name="模型文件")
    uploaded_by = models.ForeignKey(User, on_delete=models.CASCADE, verbose_name="上传者")
    uploaded_at = models.DateTimeField(auto_now_add=True, verbose_name="上传时间")
    is_approved = models.BooleanField(default=False, verbose_name="是否审核通过")

    def __str__(self):
        return self.name

    class Meta:
        verbose_name = "模型文件"
        verbose_name_plural = "模型文件"
