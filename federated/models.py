import uuid
from django.db import models


# =====================================================================
# 🌐 联邦生态基座 (Federated Ecosystem Infrastructure)
# =====================================================================

# 1. 联邦客户端节点表 (Edge Nodes)
class FederatedClientNode(models.Model):
    """边缘节点花名册：管理所有接入联邦网络的农场终端/无人机基站"""
    node_id = models.UUIDField(default=uuid.uuid4, editable=False, unique=True, verbose_name="边缘节点UID")
    node_name = models.CharField(max_length=100, verbose_name="客户端名称 (如: 山东试验田A区)")
    api_key = models.CharField(max_length=64, unique=True, verbose_name="专属通信秘钥 (用于加密上传)")
    region = models.CharField(max_length=50, blank=True, null=True, verbose_name="部署地域 (气候防区)")

    # 边缘节点状态监控 (IoT Heartbeat)
    is_online = models.BooleanField(default=False, verbose_name="在线状态")
    last_heartbeat = models.DateTimeField(auto_now_add=True, verbose_name="最后握手时间")
    hardware_status = models.CharField(max_length=100, default="GPU: IDLE | RAM: Normal",
                                       verbose_name="底层算力与硬件状态")

    class Meta:
        verbose_name = "联邦客户端节点"
        verbose_name_plural = "联邦客户端节点"

    def __str__(self):
        return f"{self.node_name} [{self.region}]"


# 2. 个性化联邦模型注册表 (Personalized Models for Online-FCL)
class PersonalizedModelRegistry(models.Model):
    """
    核心壁垒：为每个边缘节点保存独有的个性化权重。
    支撑在线联邦连续学习，感知不同地域的特征边界，防止灾难性遗忘。
    """
    node = models.ForeignKey(FederatedClientNode, on_delete=models.CASCADE, related_name='personalized_models')
    model_version = models.CharField(max_length=50, verbose_name="模型版本号 (如: v2.1.local)")
    weight_file_path = models.CharField(max_length=255, verbose_name="个性化权重物理路径 (.pt)")

    # 模型性能指标 (用于决定在聚合时给予该节点的权重比例)
    local_map_score = models.FloatField(default=0.0, verbose_name="本地环境mAP精度")
    global_sync_round = models.IntegerField(default=0, verbose_name="已参与的全局聚合轮数")

    created_at = models.DateTimeField(auto_now_add=True)
    is_active = models.BooleanField(default=True, verbose_name="是否为激活状态")

    class Meta:
        verbose_name = "个性化联邦模型"
        verbose_name_plural = "个性化联邦模型"

    def __str__(self):
        return f"{self.node.node_name} - {self.model_version} (mAP: {self.local_map_score})"


# 3. 联邦数据与参数上传流水表 (Data & Gradient Uploads)
class FederatedUploadLog(models.Model):
    """记录边缘节点向中央上传的数据载荷（图像数据或模型梯度参数）"""
    UPLOAD_TYPES = (
        ('HARD_SAMPLE', '图像数据 (本地困难样本挖掘)'),
        ('GRADIENTS', '模型参数/梯度 (用于云端 FedAvg 聚合)'),
        ('LOGS', '运行日志/异常警报'),
    )
    node = models.ForeignKey(FederatedClientNode, on_delete=models.CASCADE, related_name='upload_logs')
    upload_type = models.CharField(max_length=20, choices=UPLOAD_TYPES, verbose_name="传输载荷类型")
    file_url = models.CharField(max_length=500, verbose_name="加密载荷存储路径")

    uploaded_at = models.DateTimeField(auto_now_add=True)
    is_merged = models.BooleanField(default=False, verbose_name="是否已并入全局大模型")

    class Meta:
        verbose_name = "联邦传输流水"
        verbose_name_plural = "联邦传输流水"

    def __str__(self):
        return f"[{self.get_upload_type_display()}] {self.node.node_name} @ {self.uploaded_at.strftime('%Y-%m-%d')}"