import json
import os
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.utils import timezone
from django.conf import settings
from django.core.files.storage import FileSystemStorage
from .models import FederatedClientNode, FederatedUploadLog, PersonalizedModelRegistry
from django.shortcuts import render

# =====================================================================
# 📡 接口 1：联邦节点握手与心跳同步 (Heartbeat & Auth)
# =====================================================================
@csrf_exempt
def node_heartbeat(request):
    """
    接收边缘节点的心跳包。
    用于验证节点存活状态，并实时监控其底层的 GPU/RAM 算力负荷。
    """
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            api_key = data.get('api_key')
            hw_status = data.get('hardware_status', 'Status Unknown')

            # 1. 顶级防御：校验专属通信秘钥
            try:
                node = FederatedClientNode.objects.get(api_key=api_key)
            except FederatedClientNode.DoesNotExist:
                return JsonResponse({'status': 'error', 'message': '【拦截】未授权的节点，API Key 无效！'}, status=403)

            # 2. 更新心跳与硬件状态
            node.is_online = True
            node.last_heartbeat = timezone.now()
            node.hardware_status = hw_status
            node.save()

            return JsonResponse({
                'status': 'success',
                'message': f'节点 [{node.node_name}] 握手成功，链路已建立。',
                'region': node.region
            })
        except Exception as e:
            return JsonResponse({'status': 'error', 'message': f'心跳解析异常: {str(e)}'}, status=500)

    return JsonResponse({'error': '仅支持 POST 加密请求'}, status=405)


# =====================================================================
# 📦 接口 2：联邦加密载荷上传通道 (Data & Gradient Upload)
# =====================================================================
@csrf_exempt
def upload_payload(request):
    """
    接收边缘节点上传的“困难样本图像”或“个性化模型梯度参数”。
    支撑 Online-FCL 的持续学习与特征聚合。
    """
    if request.method == 'POST':
        api_key = request.POST.get('api_key')
        upload_type = request.POST.get('upload_type')  # 'HARD_SAMPLE' 或 'GRADIENTS' 或 'LOGS'

        # 1. 鉴权：确认数据来源边界
        try:
            node = FederatedClientNode.objects.get(api_key=api_key)
        except FederatedClientNode.DoesNotExist:
            return JsonResponse({'status': 'error', 'message': '【拦截】非法入侵，拒绝接收数据！'}, status=403)

        # 2. 提取物理文件载荷
        uploaded_file = request.FILES.get('file')
        if not uploaded_file:
            return JsonResponse({'status': 'error', 'message': '未检测到物理数据载荷！'}, status=400)

        try:
            # 3. 确保存储安全区存在
            upload_dir = os.path.join(settings.MEDIA_ROOT, 'federated_payloads')
            if not os.path.exists(upload_dir):
                os.makedirs(upload_dir)

            # 4. 将文件安全着陆至中央服务器
            fs = FileSystemStorage(location=upload_dir)
            # 文件名加入 node_id 防止不同节点文件重名覆盖
            safe_filename = f"{node.node_id}_{uploaded_file.name}"
            filename = fs.save(safe_filename, uploaded_file)
            file_url = fs.url(f"federated_payloads/{filename}")

            # 5. 写入不可篡改的传输流水账
            FederatedUploadLog.objects.create(
                node=node,
                upload_type=upload_type,
                file_url=file_url
            )

            return JsonResponse({
                'status': 'success',
                'message': f'[{node.node_name}] 的载荷接收完毕。载荷类型: {upload_type}',
                'file_path': file_url
            })

        except Exception as e:
            return JsonResponse({'status': 'error', 'message': f'落盘失败: {str(e)}'}, status=500)

    return JsonResponse({'error': '仅支持 POST 加密请求'}, status=405)


def federated_dashboard(request):
    """
    渲染全息监控大屏。
    拉取所有边缘节点的状态、算力信息，以及最近上传的特征载荷流水。
    """
    # 按照最后心跳时间排序获取所有节点
    nodes = FederatedClientNode.objects.all().order_by('-last_heartbeat')

    # 获取最近的 15 条数据上传记录
    recent_logs = FederatedUploadLog.objects.all().order_by('-uploaded_at')[:15]

    # 统计核心指标
    total_nodes = nodes.count()
    online_nodes = nodes.filter(is_online=True).count()
    total_uploads = FederatedUploadLog.objects.count()

    context = {
        'nodes': nodes,
        'recent_logs': recent_logs,
        'total_nodes': total_nodes,
        'online_nodes': online_nodes,
        'total_uploads': total_uploads,
        'active_page': 'federated_dashboard'  # 用于高亮导航栏
    }
    return render(request, 'federated_dashboard.html', context)


# =====================================================================
# ⬇️ 接口 3：联邦模型个性化下发通道 (Model Sync & Download)
# =====================================================================
@csrf_exempt
def sync_model(request):
    """
    边缘节点向中央请求最新的全局/个性化模型权重。
    实现云边协同与在线连续学习闭环。
    """
    if request.method == 'POST':
        api_key = request.POST.get('api_key')

        # 1. 鉴权
        try:
            node = FederatedClientNode.objects.get(api_key=api_key)
        except FederatedClientNode.DoesNotExist:
            return JsonResponse({'status': 'error', 'message': '【拦截】身份未明，拒绝下发核心机密权重！'}, status=403)

        # 2. 在“个性化联邦模型注册表”中寻找属于该节点激活状态的武器
        active_model = PersonalizedModelRegistry.objects.filter(node=node, is_active=True).first()

        if active_model:
            return JsonResponse({
                'status': 'success',
                'message': f'匹配到 [{node.node_name}] 的专属权重节点。',
                'model_version': active_model.model_version,
                'download_url': active_model.weight_file_path,
                'local_map': active_model.local_map_score,
                'global_round': active_model.global_sync_round
            })
        else:
            return JsonResponse({
                'status': 'pending',
                'message': '当前节点暂无定制的个性化权重，请继续使用全局通用大模型兜底。'
            })

    return JsonResponse({'error': '仅支持 POST 加密请求'}, status=405)


# =====================================================================
# ⚡ 接口 4：大屏专属 - 快捷注册边缘节点 (Quick Register)
# =====================================================================
def quick_add_node(request):
    """大屏前端 AJAX 快捷注册节点，免除切入 Admin 的繁琐"""
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            node_name = data.get('node_name', '').strip()
            api_key = data.get('api_key', '').strip()
            region = data.get('region', '未知防区').strip()

            if not node_name or not api_key:
                return JsonResponse({'status': 'error', 'message': '节点名称和通信秘钥为必填项！'})

            # 检查秘钥是否冲突
            if FederatedClientNode.objects.filter(api_key=api_key).exists():
                return JsonResponse({'status': 'error', 'message': '该通信秘钥已被占用，请更换！'})

            # 签发通行证
            FederatedClientNode.objects.create(
                node_name=node_name,
                api_key=api_key,
                region=region
            )
            return JsonResponse({'status': 'success', 'message': f'节点 [{node_name}] 注册成功，已并入联邦网络！'})
        except Exception as e:
            return JsonResponse({'status': 'error', 'message': f'注册失败: {str(e)}'})

    return JsonResponse({'error': 'Method not allowed'}, status=405)


14# =====================================================================
# 📱 接口 5：微信小程序专属 - 移动端众包数据汇聚 (Crowdsourced Upload)
# =====================================================================
@csrf_exempt
def wechat_federated_upload(request):
    """
    接收小程序端的检测结果。
    如果该微信用户是第一次上传，自动为其在联邦星图上注册一个移动节点。
    """
    if request.method == 'POST':
        # 1. 提取小程序传来的用户信息 (可以是微信昵称、OpenID 或手机号)
        wx_user_id = request.POST.get('user_id', '匿名果农').strip()
        region = request.POST.get('region', '移动端未知防区')

        # 2. 核心逻辑：自动办证！如果没有这个节点，就当场建一个！
        # 我们用 wx_user_id 作为生成 api_key 的基础
        mobile_api_key = f"WX_MOBILE_{wx_user_id}"

        node, created = FederatedClientNode.objects.get_or_create(
            api_key=mobile_api_key,
            defaults={
                'node_name': f"📱 移动终端 - {wx_user_id}",
                'region': region,
                'is_online': True,
                'hardware_status': "Mobile Device (WeChat Client)"
            }
        )

        # 刷新一下它的心跳时间
        node.is_online = True
        node.last_heartbeat = timezone.now()
        node.save()

        # 3. 接收并保存小程序刚刚检测完的葡萄图片
        uploaded_file = request.FILES.get('file')
        if not uploaded_file:
            return JsonResponse({'status': 'error', 'message': '未检测到图像载荷'})

        try:
            upload_dir = os.path.join(settings.MEDIA_ROOT, 'federated_payloads')
            if not os.path.exists(upload_dir):
                os.makedirs(upload_dir)

            fs = FileSystemStorage(location=upload_dir)
            safe_filename = f"wechat_{node.node_id}_{uploaded_file.name}"
            filename = fs.save(safe_filename, uploaded_file)
            file_url = fs.url(f"federated_payloads/{filename}")

            # 4. 写入联邦流水账，打上标签
            FederatedUploadLog.objects.create(
                node=node,
                upload_type='HARD_SAMPLE',  # 小程序传来的都视为特征样本
                file_url=file_url
            )

            return JsonResponse({
                'status': 'success',
                'message': f'来自移动终端 [{wx_user_id}] 的特征已汇聚至总网！'
            })

        except Exception as e:
            return JsonResponse({'status': 'error', 'message': f'入库异常: {str(e)}'})

    return JsonResponse({'error': '仅支持 POST 请求'}, status=405)