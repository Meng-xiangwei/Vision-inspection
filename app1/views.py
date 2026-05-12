import json
from django.shortcuts import render
from django.http import JsonResponse, StreamingHttpResponse
from django.views.decorators.csrf import csrf_exempt
from django.conf import settings
import os
import cv2
import numpy as np
from ultralytics import YOLO
from django.core.files.storage import FileSystemStorage
from PIL import Image
import urllib.request
import uuid
import requests

# 全局变量
models = {}  # 存储多个已加载的模型
camera_active = True  # 摄像头状态

# 定义不同模型的颜色
model_colors = {
    "yolov8n.pt": (0, 255, 0),  # 绿色
}

# 获取模型目录下的所有 .pt 文件
def get_model_files():
    return [f for f in os.listdir(settings.MODELS_DIR) if f.endswith('.pt')]

# 加载默认模型
def load_default_model():
    global models
    default_model_path = os.path.join(settings.MODELS_DIR, settings.DEFAULT_MODEL)
    models[settings.DEFAULT_MODEL] = YOLO(default_model_path)

load_default_model()

# 检测页面
def predict(request):
    return render(request, 'predict.html', {
        'camera_active': camera_active,
        'model_files': get_model_files(),
    })

# 更新模型（支持选择多个模型）
@csrf_exempt
def update_model(request):
    if request.method == 'POST':
        data = json.loads(request.body)
        selected_models = data.get('models', [])

        if not selected_models:
            return JsonResponse({'success': False, 'error': '未选择模型'}, status=400)

        try:
            global models
            models = {}
            for model_name in selected_models:
                model_path = os.path.join(settings.MODELS_DIR, model_name)
                if not os.path.exists(model_path):
                    return JsonResponse({'success': False, 'error': f'模型文件 {model_name} 不存在'}, status=404)
                models[model_name] = YOLO(model_path)

            return JsonResponse({'success': True})
        except Exception as e:
            return JsonResponse({'success': False, 'error': str(e)}, status=500)

    return JsonResponse({'error': '无效请求'}, status=400)

# 处理图片
def upload_image(request):
    if request.method == 'POST' and request.FILES.get('image'):
        image = request.FILES['image']

        if image.size > 10 * 1024 * 1024:
            return JsonResponse({'error': '文件大小超过 10MB 限制。'}, status=400)

        if not image.name.lower().endswith(('.jpg', '.jpeg', '.png')):
            return JsonResponse({'error': '无效的文件类型。请上传图像文件。'}, status=400)

        fs = FileSystemStorage()
        filename = fs.save(image.name, image)
        image_path = os.path.join(settings.MEDIA_ROOT, filename)

        # 调整图片尺寸
        img = Image.open(image_path)
        img.thumbnail((400, 400))  # 调整图片尺寸为最大800x800
        img.save(image_path)  # 保存调整后的图片

        global models
        results = {}

        for model_name, model in models.items():
            img_cv = cv2.cvtColor(np.array(img), cv2.COLOR_RGB2BGR)  # 将PIL图像转换为OpenCV格式

            # 使用模型进行预测
            results_list = model(img_cv)
            result = results_list[0]

            # 获取当前模型的颜色
            color = model_colors.get(model_name, (0, 255, 0))  # 默认绿色

            # 手动绘制边界框和标签
            for box in result.boxes:
                x1, y1, x2, y2 = box.xyxy[0].tolist()
                label = f"{result.names[int(box.cls)]}"
                confidence = box.conf[0].item()

                # 绘制边界框
                cv2.rectangle(img_cv, (int(x1), int(y1)), (int(x2), int(y2)), color, 2)

                # 在边界框上标注类别、准确率和模型名称
                box_label = f"{label} {confidence:.2f} ({model_name})"
                cv2.putText(img_cv, box_label, (int(x1), int(y1) - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.9, color, 2)

            # 将OpenCV图像转换回PIL格式
            result_img_pil = Image.fromarray(cv2.cvtColor(img_cv, cv2.COLOR_BGR2RGB))

            result_img_filename = f"detected_{model_name}.jpg"
            result_img_path = os.path.join(settings.MEDIA_ROOT, result_img_filename)
            result_img_pil.save(result_img_path)

            results[model_name] = f'{settings.MEDIA_URL}{result_img_filename}'

        return JsonResponse({
            'original_image': f'{settings.MEDIA_URL}{filename}',
            'detected_images': results
        })

    return JsonResponse({'error': '无效请求'}, status=400)

# 处理视频
def upload_video(request):
    if request.method == 'POST' and request.FILES.get('video'):
        video = request.FILES['video']

        # 新增文件类型严格校验
        valid_ext = ('.mp4', '.avi', '.mov')
        if not video.name.lower().endswith(valid_ext):
            return JsonResponse({'error': f'无效视频格式，仅支持以下格式：{", ".join(valid_ext)}'}, status=400)

        # 文件大小校验
        max_size = 50 * 1024 * 1024  # 50MB
        if video.size > max_size:
            return JsonResponse({'error': f'文件大小超过 {max_size // (1024 * 1024)}MB 限制。'}, status=400)

        try:
            fs = FileSystemStorage()
            filename = fs.save(video.name, video)
            video_path = os.path.join(settings.MEDIA_ROOT, filename)

            # 检查视频是否可读
            cap = cv2.VideoCapture(video_path)
            if not cap.isOpened():
                return JsonResponse({'error': '无法打开视频文件'}, status=400)

            # 动态获取帧尺寸
            ret, frame = cap.read()
            if not ret:
                return JsonResponse({'error': '空视频文件'}, status=400)
            height, width = frame.shape[:2]

            # 修改编码格式
            fourcc = cv2.VideoWriter_fourcc(*'H264')
            fps = int(cap.get(cv2.CAP_PROP_FPS)) or 30  # 默认FPS为30
            output_videos = {}

            # 遍历模型进行视频处理
            for model_name in models.keys():
                output_path = os.path.join(settings.MEDIA_ROOT, f'output_{model_name}.mp4')
                out = cv2.VideoWriter(output_path, fourcc, fps, (width, height))

                # 逐帧处理并写入视频
                while cap.isOpened():
                    ret, frame = cap.read()
                    if not ret:
                        break

                    # 使用当前模型处理帧
                    img_cv = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                    results = models[model_name](img_cv)
                    result_frame = results[0].plot(img=img_cv)  # 绘制检测结果

                    # 转换回BGR格式
                    result_frame = cv2.cvtColor(result_frame, cv2.COLOR_RGB2BGR)

                    # 写入输出视频
                    out.write(result_frame)

                # 释放资源
                out.release()
                output_videos[model_name] = f'{settings.MEDIA_URL}output_{model_name}.mp4'

            cap.release()
            return JsonResponse({
                'original_video': f'{settings.MEDIA_URL}{filename}',
                'processed_videos': output_videos
            })

        except Exception as e:
            return JsonResponse({'error': f'处理视频时发生错误：{str(e)}'}, status=500)

    return JsonResponse({'error': '无效请求'}, status=400)

# 切换摄像头状态
@csrf_exempt
def toggle_camera(request):
    global camera_active
    if request.method == 'POST':
        camera_active = not camera_active
        return JsonResponse({'camera_active': camera_active})
    return JsonResponse({'error': '无效请求'}, status=400)

# 实时视频流处理
def video_stream(request):
    global models, camera_active

    def generate():
        cap = cv2.VideoCapture(0)  # 使用默认摄像头
        if not cap.isOpened():
            print("无法打开摄像头")
            return

        try:
            while camera_active:
                ret, frame = cap.read()
                if not ret:
                    print("无法抓取帧")
                    break

                # 获取选中的模型列表
                selected_models = request.GET.get('models', '').split(',')
                if not selected_models:
                    selected_models = list(models.keys())  # 如果没有选择模型，默认使用所有模型

                # 使用所有选中的模型处理帧
                result_frame = frame.copy()  # 复制原始帧
                for model_name in selected_models:
                    if model_name in models:
                        model = models[model_name]
                        results = model(result_frame)  # YOLOv8 支持直接传入帧
                        result_frame = results[0].plot(img=result_frame)  # 在当前帧上绘制检测结果

                # 编码为 JPEG 格式
                is_success, buffer = cv2.imencode('.jpg', result_frame)
                if not is_success:
                    print("无法编码帧")
                    continue

                # 生成视频流数据
                yield (b'--frame\r\n'
                       b'Content-Type: image/jpeg\r\n\r\n' + buffer.tobytes() + b'\r\n')
        finally:
            cap.release()
            print("摄像头已释放")

    return StreamingHttpResponse(generate(), content_type='multipart/x-mixed-replace; boundary=frame')

# 获取模型列表
def get_models(request):
    return JsonResponse({'models': list(models.keys())})

