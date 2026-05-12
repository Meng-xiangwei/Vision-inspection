import argparse
from ultralytics import YOLO
import os


def run_train():
    # 1. 设置参数解析器，接收来自 Agent 的指令
    parser = argparse.ArgumentParser(description="YOLOv8 Autonomous Training Script")
    parser.add_argument('--data', type=str, default='E:/grape/datasets/grape.yaml', help='数据集配置文件路径')
    parser.add_argument('--epochs', type=int, default=50, help='训练轮次')
    parser.add_argument('--batch', type=int, default=16, help='批次大小')
    parser.add_argument('--img', type=int, default=640, help='输入图像尺寸')
    parser.add_argument('--model', type=str, default='yolov8n.pt', help='预训练模型权重')

    args = parser.parse_args()

    print(f"🚀 [TRAINER] 收到指令，准备启动物理训练...")
    print(f"📊 参数概览: Epochs={args.epochs}, Batch={args.batch}, Imgsz={args.img}")

    # 2. 检查数据集是否存在
    if not os.path.exists(args.data):
        print(f"❌ [ERROR] 找不到数据集配置文件: {args.data}")
        return

    # 3. 加载 YOLOv8 模型
    # 如果是第一次运行，它会自动下载 yolov8n.pt 权重文件
    model = YOLO(args.model)

    # 4. 开始训练
    # 结果会自动保存在 runs/detect/trainX 目录下
    results = model.train(
        data=args.data,
        epochs=args.epochs,
        batch=args.batch,
        imgsz=args.img,
        device=0,  # 如果你有 NVIDIA 显卡，填 0；没有则填 'cpu'
        plots=True  # 自动生成损失函数曲线图
    )

    print(f"✅ [SUCCESS] 训练已完成！模型已保存至 runs 目录。")


if __name__ == "__main__":
    run_train()