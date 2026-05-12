import requests
import time
import os

# 中央指挥部地址
BASE_URL = "http://127.0.0.1:8000/federated/api"


def simulate_edge_node(node_name, api_key, hw_status):
    """边缘节点完整生命周期测试"""
    print(f"\n[{node_name}] 🟢 正在启动底层通讯引擎...")

    # 1. 发送心跳
    try:
        res = requests.post(f"{BASE_URL}/heartbeat/", json={"api_key": api_key, "hardware_status": hw_status})
        print(f"[{node_name}] 📡 心跳同步: {res.json().get('message', res.text)}")
    except Exception as e:
        print(f"[{node_name}] ❌ 心跳失败: {e}")
        return

    time.sleep(1)

    # 2. 模拟上传困难样本
    img_name = f"dummy_{api_key}.jpg"
    with open(img_name, "wb") as f:
        f.write(b"Fake image bytes for dynamic testing.")

    try:
        with open(img_name, "rb") as f:
            res = requests.post(f"{BASE_URL}/upload/",
                                data={"api_key": api_key, "upload_type": "HARD_SAMPLE"},
                                files={"file": (img_name, f, "image/jpeg")})
            print(f"[{node_name}] 📦 载荷上传: {res.json().get('message', res.text)}")
    except Exception as e:
        print(f"[{node_name}] ❌ 上传失败: {e}")
    finally:
        if os.path.exists(img_name): os.remove(img_name)

    time.sleep(1)

    # 3. 请求最新的个性化模型权重
    try:
        res = requests.post(f"{BASE_URL}/sync/", data={"api_key": api_key})
        data = res.json()
        if data.get('status') == 'success':
            print(f"[{node_name}] ⬇️ 获取新权重成功! 版本: {data['model_version']}, 下载地址: {data['download_url']}")
        else:
            print(f"[{node_name}] ⬇️ 模型同步: {data.get('message', res.text)}")
    except Exception as e:
        print(f"[{node_name}] ❌ 同步失败: {e}")

    print(f"[{node_name}] 🔴 本轮压测任务结束。\n")


if __name__ == "__main__":
    print("=" * 60)
    print(" 🛸 联邦生态：动态边缘终端测试探针 ".center(50))
    print("=" * 60 + "\n")

    # 交互式动态输入，彻底告别写死代码！
    api_key = input("👉 请输入在监控大屏注册的 [专属通信秘钥 (API Key)]: ").strip()
    node_name = input("👉 请输入模拟的 [节点代号] (如: 华北5号机): ").strip()

    # 硬件状态给个默认值，直接回车跳过即可
    hw_status = input("👉 请输入 [模拟算力状态] (直接回车默认 RTX 4090): ").strip()
    if not hw_status:
        hw_status = "GPU: NVIDIA RTX 4090 | Temp: 52°C | RAM: 32GB"

    if not api_key or not node_name:
        print("\n[拦截] 秘钥和节点代号不能为空，测试中止。")
    else:
        simulate_edge_node(node_name, api_key, hw_status)
        print(">>> 探针测试完毕。请刷新 Web 监控大屏查看战果！")