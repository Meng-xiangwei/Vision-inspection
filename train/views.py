from django.shortcuts import render, HttpResponse
from django.http import JsonResponse
from django.conf import settings
from .forms import TrainingConfigForm
import os
import time
import threading
import json
from ultralytics import YOLO
from django.core.cache import cache

# 全局变量
model = None  # 全局模型变量

# 异步训练任务
def train_model_async(config_id, epochs, save_path, yaml_file, custom_model_name):
    try:
        # 模拟训练过程
        for epoch in range(epochs):
            time.sleep(1)  # 模拟训练时间
            progress = (epoch + 1) / epochs * 100
            cache.set(f'train_progress_{config_id}', progress)  # 保存进度到缓存
            print(f"Epoch {epoch + 1}/{epochs} - {progress:.2f}% 完成")

        # 使用 YOLO 进行训练
        yolo_model = YOLO('yolov8n.pt')  # 加载预训练的 YOLO 模型
        yolo_model.train(data=yaml_file, epochs=epochs, amp=False)  # 使用自定义的 .yaml 文件
        yolo_model.save(save_path)  # 保存训练后的模型

        # 设置文件权限，确保其他用户可以访问
        os.chmod(save_path, 0o755)

        # 更新全局模型变量
        global model
        model = YOLO(save_path)  # 加载训练后的模型

        cache.set(f'train_progress_{config_id}', 100)  # 训练完成，设置进度为100%
        print(f"模型训练完成！模型已保存到：{save_path}")
    except Exception as e:
        print(f"训练失败: {str(e)}")
        cache.set(f'train_progress_{config_id}', -1)  # 训练失败，设置进度为-1

# 训练功能
def train_model(request):
    if request.method == 'POST':
        form = TrainingConfigForm(request.POST, request.FILES)
        if form.is_valid():
            config = form.save(commit=False)
            config.save()  # 保存到数据库，生成 config.id

            # 获取自定义模型名称
            custom_model_name = form.cleaned_data.get('custom_model_name', f'model_{config.id}')

            # 定义模型保存路径
            save_dir = os.path.join(settings.MEDIA_ROOT, 'models', 'save_models')
            os.makedirs(save_dir, exist_ok=True)
            save_path = os.path.join(save_dir, f'{custom_model_name}.pt')

            # 使用自定义的 .yaml 文件
            yaml_file = 'D:/test/djangoproject2_copy/data/custom_dataset/data.yaml'  # 替换为您的 .yaml 文件路径

            # 使用线程启动异步任务
            threading.Thread(target=train_model_async, args=(config.id, config.epochs, save_path, yaml_file, custom_model_name)).start()

            return JsonResponse({
                'status': 'success',
                'message': '模型训练已开始，请稍后查看结果。',
                'config_id': config.id  # 返回训练任务的ID
            })
        else:
            return JsonResponse({
                'status': 'error',
                'message': '表单数据无效',
                'errors': form.errors
            }, status=400)
    else:
        form = TrainingConfigForm()
    return render(request, 'train.html', {'form': form})

# 获取训练进度
def get_train_progress(request, config_id):
    progress = cache.get(f'train_progress_{config_id}')
    if progress is None:
        progress = 0  # 如果没有进度信息，返回0
    return JsonResponse({'progress': progress})

# 更新模型
def update_model(request):
    if request.method == 'POST':
        data = json.loads(request.body)
        selected_model = data.get('model')

        if selected_model:
            try:
                global model
                model_path = os.path.join(settings.MODELS_DIR, selected_model)  # 动态获取模型路径
                print(f"正在加载模型：{model_path}")  # 调试信息
                model = YOLO(model_path)  # 重新加载模型
                return JsonResponse({'success': True})
            except Exception as e:
                print(f"加载模型失败: {str(e)}")  # 调试信息
                return JsonResponse({'success': False, 'error': str(e)}, status=500)
        else:
            return JsonResponse({'success': False, 'error': '未选择模型'}, status=400)
    return JsonResponse({'error': '无效请求'}, status=400)