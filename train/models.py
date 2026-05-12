from django.db import models

class TrainingConfig(models.Model):
    dataset = models.FileField(upload_to='datasets/')
    model = models.FileField(upload_to='models/')
    epochs = models.IntegerField(default=10)  # 默认训练轮数为10
    batch_size = models.IntegerField(default=32)  # 默认批次大小为32
    image_size = models.IntegerField(default=224)  # 默认图像大小为224
    initial_learning_rate = models.FloatField(default=0.001)  # 默认初始学习率
    final_learning_rate = models.FloatField(default=0.0001)  # 默认最终学习率
    data_augmentation = models.BooleanField(default=False)  # 默认不使用数据增强
    created_at = models.DateTimeField(auto_now_add=True)
    saved_model_path = models.CharField(max_length=255, blank=True, null=True)
