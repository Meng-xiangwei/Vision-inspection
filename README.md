# 葡萄智能检测与联邦学习平台（Django）

基于 Django 的 Web 平台：YOLO 检测、模型与训练管理、用户与公告反馈、联邦学习客户端接入等。

## 仓库说明与安全提示

- **建议优先创建 GitHub「私有仓库」**：当前 `djangoProject2/settings.py` 内含开发用密钥与数据库口令示例；若改为公开仓库，请务必轮换 `SECRET_KEY`、数据库密码，并改用环境变量或独立本地配置文件（勿提交）。
- 复制 `.env.example` 为 `.env`，仅在本地填写秘密信息（`.env` 已被忽略）。

## 技术栈

| 类别 | 说明 |
|------|------|
| 后端框架 | Django 5.1 |
| 数据库 | MySQL |
| 视觉检测 | Ultralytics YOLO、OpenCV |
| 可选 | Celery + Redis、`zhipuai`（智能问答 Agent） |

## 项目分类（目录结构）

| 路径 | 职责 |
|------|------|
| `djangoProject2/` | 工程配置：`settings.py`、`urls.py`、`wsgi.py`、`asgi.py` |
| `app1/` | 检测页、YOLO 推理与温室/大屏等业务视图 |
| `users/` | 注册登录、个人资料、反馈、公告、Agent API |
| `train/` | 训练任务配置与相关视图 |
| `models/` | 模型文件管理与上传 |
| `management/` | 管理侧公告与用户管理等 |
| `federated/` | 联邦节点、上传日志、个性化模型注册 |
| `templates/` | 全局模板 |
| `static/` | 静态资源（Bootstrap 等） |
| `yolo_tasks/` | YOLO 训练脚本（如 `train_v8.py`） |
| `datasets/` | 数据集配置（如 `grape.yaml`） |

## 本地运行（概要）

1. Python 虚拟环境：`python -m venv .venv` 并激活。  
2. 安装依赖：`pip install -r requirements.txt`（MySQL 客户端库需与本机一致）。  
3. 创建 MySQL 数据库并修改 `djangoProject2/settings.py` 中 `DATABASES`（或使用规划中的环境变量方案）。  
4. `python manage.py migrate`  
5. `python manage.py runserver`

模型权重（`.pt` / `.h5`）、`media/` 上传、`runs/` 训练输出等已通过 `.gitignore` 排除；克隆仓库后请在本机放置模型或从其它渠道同步。

## 推送到 GitHub

在项目根目录执行（需已安装 [GitHub CLI](https://cli.github.com/) 并完成 `gh auth login`）：

```bash
git init
git add .
git commit -m "Initial commit: grape Django platform"
gh repo create <你的用户名>/<仓库名> --private --source=. --remote=origin --push
```

若无 `gh`，可在 GitHub 网页新建空仓库后：

```bash
git remote add origin https://github.com/<用户名>/<仓库名>.git
git branch -M main
git push -u origin main
```
