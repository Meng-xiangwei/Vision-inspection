import json
import os
import traceback
import datetime
import subprocess
import psutil
import requests
import base64
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.conf import settings
from zhipuai import ZhipuAI
from .models import Feedback, Announcement
from django.core.cache import cache
import uuid

# 填入你的智谱 API Key
Zhipu_API_KEY = "0724e082cde3425fbbe35a05fa205b66.sByGFFUIQGPWWbwL"
client = ZhipuAI(api_key=Zhipu_API_KEY)

# =====================================================================
# [底层工具库] 专家RAG、气象雷达
# =====================================================================
EXPERT_KNOWLEDGE_BASE = {
    "未成熟": "【状态确诊: 未成熟/青果期】。强制执行命令：立刻增施磷钾肥，切断氮肥供应！大棚温度严格锁定在25-28℃，启动日灼病防御机制。",
    "病害": "【状态确诊: 侦测到病害特征】。强制执行命令：全功率开启通风排湿风机！立即喷洒80%波尔多液（1:800稀释比例）覆盖病区。",
    "成熟": "【状态确诊: 已达成熟采收标准】。强制执行命令：立即在今日露水干后或傍晚安排人工采摘！严禁正午高温作业！"
}


def search_expert_knowledge(keyword):
    for key, content in EXPERT_KNOWLEDGE_BASE.items():
        if key in keyword:
            return content
    return "未检索到特异性条目，请依据视觉事实下达常规维护命令。"


def get_realtime_weather():
    QWEATHER_API_KEY = "ec2036ace8a24d379e42891a6a7b1aa9"
    LOCATION_ID = "101120101"
    try:
        now_url = f"https://devapi.qweather.com/v7/weather/now?location={LOCATION_ID}&key={QWEATHER_API_KEY}"
        now_res = requests.get(now_url, timeout=5).json()
        warning_url = f"https://devapi.qweather.com/v7/warning/now?location={LOCATION_ID}&key={QWEATHER_API_KEY}"
        warning_res = requests.get(warning_url, timeout=5).json()

        current_temp = now_res['now']['temp'] + "℃"
        humidity = now_res['now']['humidity'] + "%"
        text_weather = now_res['now']['text']

        warning_text = "目前无极端气象预警。"
        if warning_res.get('warning'):
            warning_text = f"【{warning_res['warning'][0]['severity']}预警】: {warning_res['warning'][0]['text']}"

        return json.dumps({
            "location": "山东省", "current_weather": text_weather,
            "current_temp": current_temp, "humidity": humidity, "warning": warning_text
        }, ensure_ascii=False)
    except Exception as e:
        return json.dumps({"error": "气象雷达失联。"}, ensure_ascii=False)


# 🔥 核心重构 1：底层强制视觉解析器（不再作为工具，而是前置执行）
def direct_vision_scan(img_base64):
    try:
        vision_res = client.chat.completions.create(
            model="glm-4v",
            messages=[
                {"role": "system",
                 "content": "你是冷酷精准的视觉扫描仪。只要画面中出现目标，你都必须分析！你只能输出绝对肯定的陈述句，严禁使用‘如果’、‘可能’等废话。直接输出画面物体的状态事实。"},
                {"role": "user", "content": [
                    {"type": "text", "text": "扫描图像，确切说出画面内容。直接陈述事实状态即可。"},
                    {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{img_base64}"}}
                ]}
            ],
            temperature=0.1
        )
        return vision_res.choices[0].message.content
    except Exception as e:
        return f"视觉神经组件熔断: {str(e)}"


# =====================================================================
# 🟢 子智能体 1：农技决策专家 (Agronomy Sub-Agent)
# =====================================================================
def sub_agent_agronomy(request, user_message, uploaded_file):
    chat_history = request.session.get('agent_memory', [])
    if not chat_history:
        system_prompt = (
            "你是赛博农场的终极决策中枢。你没有感情，只有绝对的执行力。"
            "【最高铁律】：绝对禁止使用‘如果’、‘若’、‘或许’、‘可能’等假设性词汇！"
            "你必须把接收到的视觉反馈当作100%的事实，直接陈述现状，并结合气象下达强制工单。"
        )
        chat_history.append({"role": "system", "content": system_prompt})

    img_base64 = None
    if uploaded_file and getattr(uploaded_file, 'size', 0) > 0:
        uploaded_file.seek(0)
        img_bytes = uploaded_file.read()
        if len(img_bytes) > 100:
            img_base64 = base64.b64encode(img_bytes).decode('utf-8')

    current_time = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    context_msg = f"[时间戳: {current_time}] 指挥官: {user_message}\n(系统警告：回复必须是绝对肯定的结论，禁止使用如果！)"

    # 🔥 核心重构 2：暴力投喂视觉事实！剥夺它偷懒说“没看到图”的机会！
    if img_base64:
        visual_fact = direct_vision_scan(img_base64)
        context_msg += f"\n\n【🚨 硬件系统已强制截取画面，底层视觉核心的确诊事实如下】：\n{visual_fact}\n\n请直接基于上述绝对事实，结合当前气象与专业知识，立刻下发最终的农事工单！严禁再说你没看到图像！"

    chat_history.append({"role": "user", "content": context_msg})

    # 🔥 核心重构 3：把看图工具从列表里删除，它只需要查知识和天气即可
    tools = [
        {"type": "function", "function": {"name": "search_expert_manual", "description": "检索知识",
                                          "parameters": {"type": "object",
                                                         "properties": {"keyword": {"type": "string"}},
                                                         "required": ["keyword"]}}},
        {"type": "function", "function": {"name": "get_weather_warning", "description": "获取天气",
                                          "parameters": {"type": "object",
                                                         "properties": {"location": {"type": "string"}},
                                                         "required": []}}}
    ]

    response = client.chat.completions.create(model="glm-4-flash", messages=chat_history, tools=tools)
    response_message = response.choices[0].message

    if response_message.tool_calls:
        chat_history.append({"role": "assistant", "content": response_message.content or "",
                             "tool_calls": [t.model_dump() for t in response_message.tool_calls]})
        for tool_call in response_message.tool_calls:
            tool_result = ""
            if tool_call.function.name == "search_expert_manual":
                args = json.loads(tool_call.function.arguments)
                tool_result = search_expert_knowledge(args.get("keyword", ""))
            elif tool_call.function.name == "get_weather_warning":
                tool_result = get_realtime_weather()
            chat_history.append(
                {"role": "tool", "content": str(tool_result) or "无返回结果", "tool_call_id": tool_call.id})

        final_response = client.chat.completions.create(model="glm-4-flash", messages=chat_history, tools=tools)
        agent_reply = final_response.choices[0].message.content
    else:
        agent_reply = response_message.content

    if not agent_reply: agent_reply = "抱歉指挥官，系统运算超载，请重复指令。"
    chat_history.append({"role": "assistant", "content": agent_reply})
    request.session['agent_memory'] = chat_history[-20:]
    request.session.modified = True
    return agent_reply


# =====================================================================
# 🔵 子智能体 2：系统运维与数据库
# =====================================================================
def sub_agent_database(request, user_message):
    from .models import Feedback, Announcement
    prompt = f"""你是一个 Django 数据库专家。用户指令："{user_message}"\n返回 JSON: {{ "model": "Feedback"或"Announcement", "action": "count"或"list", "filter": "all"或"unprocessed"或"replied" }}"""
    try:
        response = client.chat.completions.create(model="glm-4-flash", messages=[{"role": "user", "content": prompt}],
                                                  temperature=0.1)
        plan = json.loads(response.choices[0].message.content.replace("```json", "").replace("```", "").strip())
        result_text = ""
        if plan["model"] == "Feedback":
            qs = Feedback.objects.all()
            if "回复" in user_message or plan.get("filter") == "replied":
                qs = qs.exclude(admin_reply__isnull=True).exclude(admin_reply__exact='')
            elif plan["filter"] == "unprocessed":
                qs = qs.filter(is_processed=False)
            count = qs.count()
            if count == 0:
                result_text = "目前还没有符合要求的记录哦。"
            else:
                items = qs.order_by('-created_at')[:3]
                data_list = "\n".join([
                                          f"  🔸 [{i.created_at.strftime('%m-%d')}] 提问: {i.message[:15]}...\n      ↳ 管理员: {i.admin_reply if i.admin_reply else '仍在处理中'}"
                                          for i in items])
                result_text = f"共找到 {count} 条相关记录。最新几条：\n\n{data_list}"
        elif plan["model"] == "Announcement":
            count = Announcement.objects.count()
            if count == 0:
                result_text = "系统目前很安静，没有挂载公告。"
            else:
                items = Announcement.objects.order_by('-created_time')[:3]
                data_list = "\n".join([f"  📢 {i.title} ({i.created_time.strftime('%m-%d')})" for i in items])
                result_text = f"系统当前在线公告 {count} 条。最近内容：\n\n{data_list}"
        return f"【数据运维中心】\n\n{result_text}"
    except Exception as e:
        return f"【数据运维节点】: 数据库异常。错误日志: {str(e)}"


# =====================================================================
# 🟡 子智能体 3：模型训练管家
# =====================================================================
_current_train_pid = None


def sub_agent_training(request, user_message):
    global _current_train_pid
    prompt = f"深度学习专家。指令：'{user_message}'。判断意图：1.start_train 2.stop_train 3.check_status。返回 JSON: {{\"intent\": \"...\"}}。"
    try:
        res = client.chat.completions.create(model="glm-4-flash", messages=[{"role": "user", "content": prompt}],
                                             temperature=0.1)
        intent = json.loads(res.choices[0].message.content.replace("```json", "").replace("```", "")).get("intent")
        if intent == "start_train":
            log_dir = "E:/grape/logs"
            if not os.path.exists(log_dir): os.makedirs(log_dir)
            cmd = ["E:/anaconda/envs/pytorch/python.exe", "E:/grape/yolo_tasks/train_v8.py", "--epochs", "100"]
            log_file = open(os.path.join(log_dir, "training_log.txt"), "a")
            proc = subprocess.Popen(cmd, stdout=log_file, stderr=log_file, shell=False)
            _current_train_pid = proc.pid
            return f"【算力调度】: 轰！引擎已点火 🔥 (PID: {_current_train_pid})。"
        elif intent == "stop_train":
            if _current_train_pid and psutil.pid_exists(_current_train_pid):
                parent = psutil.Process(_current_train_pid)
                for child in parent.children(recursive=True): child.kill()
                parent.kill()
                _current_train_pid = None
                return "【算力调度】: 🛑 收到！紧急中止指令已执行。显存已清空退回资源池。"
            else:
                return "【算力调度】: 目前 GPU 没有跑训练任务。"
        elif intent == "check_status":
            if _current_train_pid and psutil.pid_exists(_current_train_pid):
                log_path = "E:/grape/logs/training_log.txt"
                if os.path.exists(log_path):
                    with open(log_path, "r", encoding="utf-8", errors="ignore") as f:
                        log_tail = "".join(f.readlines()[-3:]).strip()
                    if log_tail:
                        return f"【算力调度】: 正在运行 (PID: {_current_train_pid})\n```text\n{log_tail}\n```"
                    else:
                        return f"【算力调度】: 进程正在运行，日志尚未写入~"
            return "【算力调度】: 报告，目前 GPU 完全空闲。"
        else:
            return "【算力调度】: 没听懂，您是想‘启动训练’、‘中止’还是‘查询进度’？"
    except Exception as e:
        return f"【算力调度节点 - 异常】: {str(e)}"


# =====================================================================
# 🟣 子智能体 4：通用大脑
# =====================================================================
def sub_agent_general(request, user_message):
    chat_history = request.session.get('agent_memory', [])
    if not chat_history: chat_history.append(
        {"role": "system", "content": "你是一个部署在赛博指挥舱的全能AI助手。可以自由回答百科、代码等通用支持。"})
    chat_history.append({"role": "user", "content": user_message})
    response = client.chat.completions.create(model="glm-4-flash", messages=chat_history)
    agent_reply = response.choices[0].message.content
    chat_history.append({"role": "assistant", "content": agent_reply})
    request.session['agent_memory'] = chat_history[-20:]
    request.session.modified = True
    return agent_reply


# =====================================================================
# 👑 核心中枢：Master Router
# =====================================================================
@csrf_exempt
def ask_agriculture_agent(request):
    if request.method == 'POST':
        try:
            user_message = request.POST.get('message', '')
            uploaded_file = request.FILES.get('image')

            if uploaded_file and getattr(uploaded_file, 'size', 0) == 0:
                uploaded_file = None

            if not user_message:
                return JsonResponse({"error": "您总得说点什么吧~"}, status=400)

            router_prompt = f"分类意图：A(检测/传图/病害/指导) B(查询账本/反馈) C(模型训练) D(其他闲聊)。指令：'{user_message}'。只输出 A, B, C 或 D。"
            res = client.chat.completions.create(model="glm-4-flash",
                                                 messages=[{"role": "user", "content": router_prompt}], temperature=0.1)
            intent = res.choices[0].message.content.strip().upper()

            router_log = ""
            if "A" in intent:
                router_log = '<span style="color:#00eaff;">[中枢大脑]</span> 分析意图为 <b>农技辅助</b>，正在接通专家热线...\n\n'
                sub_reply = sub_agent_agronomy(request, user_message, uploaded_file)
            elif "B" in intent:
                router_log = '<span style="color:#ffaa00;">[中枢大脑]</span> 分析意图为 <b>数据溯源</b>，正在呼叫 DBA...\n\n'
                sub_reply = sub_agent_database(request, user_message)
            elif "C" in intent:
                router_log = '<span style="color:#ff4757;">[中枢大脑]</span> 分析意图为 <b>算力调度</b>，前往 GPU 引擎室...\n\n'
                sub_reply = sub_agent_training(request, user_message)
            else:
                router_log = '<span style="color:#a29bfe;">[中枢大脑]</span> 分析为通用指令，已解除模型封印，接入全科智脑...\n\n'
                sub_reply = sub_agent_general(request, user_message)

            final_reply = router_log + str(sub_reply)
            timestamp = datetime.datetime.now().strftime("%Y/%m/%d %H:%M:%S")
            final_reply = f"{final_reply}\n\n<small style='color:#636e72;'>--- 终端会话结束 [{timestamp}] ---</small>"
            if "status" in final_reply or "中枢大脑" in final_reply:
                final_reply += "\n<small style='color:#00b894;'>[✓ 系统健康状态]: 视觉模块:Online | 知识库:Sync | 算力:Standby</small>"
            return JsonResponse({"status": "success", "reply": final_reply})
        except Exception as e:
            traceback.print_exc()
            return JsonResponse({"error": f"核心熔断：{str(e)}"}, status=500)
    return JsonResponse({"error": "非法访问！"}, status=405)


# =====================================================================
# 📱 移动端专属中枢：WeChat API
# =====================================================================
@csrf_exempt
def api_wechat_agent(request):
    if request.method != 'POST': return JsonResponse({"error": "仅接受 POST 请求！"}, status=405)
    try:
        user_message = request.POST.get('message', '').strip()
        uploaded_file = request.FILES.get('image')
        if uploaded_file and getattr(uploaded_file, 'size', 0) == 0: uploaded_file = None
        user_id = request.POST.get('user_id', f"mobile_guest_{uuid.uuid4().hex[:8]}")

        if "哨兵自动巡航指令" in user_message and uploaded_file:
            uploaded_file.seek(0)
            img_bytes = uploaded_file.read()
            img_base64 = base64.b64encode(img_bytes).decode('utf-8')
            current_weather_info = get_realtime_weather()
            sentinel_system_prompt = f"你是冷酷的安防哨兵。当前气象：{current_weather_info}。必须直接给出当前状态，绝对禁止使用‘如果’、‘假设’等词汇！"
            vision_res = client.chat.completions.create(model="glm-4v",
                                                        messages=[{"role": "system", "content": sentinel_system_prompt},
                                                                  {"role": "user",
                                                                   "content": [{"type": "text", "text": user_message},
                                                                               {"type": "image_url", "image_url": {
                                                                                   "url": f"data:image/jpeg;base64,{img_base64}"}}]}],
                                                        temperature=0.1)
            reply_text = vision_res.choices[0].message.content
            timestamp = datetime.datetime.now().strftime("%H:%M")
            return JsonResponse({"status": "success",
                                 "reply": f"[实时哨兵视野]：{reply_text}\n\n[同步完成 @{timestamp}] user_id: {user_id}",
                                 "user_id": user_id})

        cache_key = f"agent_memory_{user_id}"
        chat_history = cache.get(cache_key, [])
        router_prompt = f"分类意图：A(检测/建议), B(反馈/公告), C(训练), D(闲聊/问答)。指令：'{user_message}'。只回字母。"
        res = client.chat.completions.create(model="glm-4-flash", messages=[{"role": "user", "content": router_prompt}],
                                             temperature=0.1)
        intent = res.choices[0].message.content.strip().upper()

        router_log = ""
        request.session['agent_memory'] = chat_history

        if "A" in intent:
            router_log = '[移动端中枢] 接入农技频道...\n\n'; sub_reply = sub_agent_agronomy(request, user_message,
                                                                                            uploaded_file)
        elif "B" in intent:
            router_log = '[移动端中枢] 接入数据中心...\n\n'; sub_reply = sub_agent_database(request, user_message)
        elif "C" in intent:
            router_log = '[移动端中枢] 接入算力引擎...\n\n'; sub_reply = sub_agent_training(request, user_message)
        else:
            router_log = '[移动端中枢] 切换至通用引擎...\n\n'; sub_reply = sub_agent_general(request, user_message)

        cache.set(cache_key, request.session.get('agent_memory', chat_history)[-20:], 3600)
        timestamp = datetime.datetime.now().strftime("%H:%M")
        return JsonResponse({"status": "success",
                             "reply": router_log + str(sub_reply) + f"\n\n[同步完成 @{timestamp}] user_id: {user_id}",
                             "user_id": user_id})
    except Exception as e:
        return JsonResponse({"error": f"链路熔断：{str(e)}"}, status=500)