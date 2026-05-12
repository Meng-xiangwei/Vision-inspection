from django import forms
from .models import TrainingConfig

class TrainingConfigForm(forms.ModelForm):
    custom_model_name = forms.CharField(label='自定义模型文件名', required=False, help_text='可选：为训练后的模型指定一个文件名（不包含.pt扩展名）')

    class Meta:
        model = TrainingConfig
        exclude = ['saved_model_path']
        labels = {
            'epochs': '训练轮数',
            'batch_size': '批量大小',
            'image_size': '图像尺寸',
            'initial_learning_rate': '初始学习率',
            'final_learning_rate': '最终学习率',
            'data_augmentation': '是否启用数据增强',
        }
        help_texts = {
            'epochs': '训练模型的轮数',
            'batch_size': '每次训练的批量大小',
            'image_size': '输入图像的尺寸',
            'initial_learning_rate': '训练开始时的学习率',
            'final_learning_rate': '训练结束时的学习率',
            'data_augmentation': '是否在训练过程中启用数据增强',
        }

    def __init__(self, *args, **kwargs):
        super(TrainingConfigForm, self).__init__(*args, **kwargs)
        self.fields['epochs'].initial = 10
        self.fields['batch_size'].initial = 32
        self.fields['image_size'].initial = 224
        self.fields['initial_learning_rate'].initial = 0.001
        self.fields['final_learning_rate'].initial = 0.0001
        self.fields['data_augmentation'].initial = False