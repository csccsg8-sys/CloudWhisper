# ☁️ CloudWhisper · 云心私语

> **开源情绪陪伴AI框架 —— 温暖、共情、始终陪伴。**

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/python-3.10+-green.svg)](https://www.python.org/)
[![API](https://img.shields.io/badge/API-FastAPI-orange.svg)](https://fastapi.tiangolo.com/)
[![PRs Welcome](https://img.shields.io/badge/PRs-Welcome-brightgreen.svg)](CONTRIBUTING.md)

---

**English** · [简体中文](README_zh-CN.md) · [日本語](README_ja.md)

---

## ✨ 什么是 CloudWhisper？

CloudWhisper 是一个**开源情绪陪伴AI框架**，让开发者能够轻松构建以情感连接、共情能力和心理健康为核心价值的AI应用。

不同于传统问答式聊天机器人，CloudWhisper 专为**情感共鸣**而生。它是朋友和搜索引擎的区别 —— CloudWhisper 会倾听、记住你说过的话，并以真挚的温暖回应你。

```python
from src.core.dialogue_engine import DialogueEngine
from src.characters.base import CharacterRegistry

# 开始与云朵（Cloudy）聊天 — 温暖治愈型陪伴者
registry = CharacterRegistry()
engine = registry.create_engine("cloudy")   # 温暖治愈型
# 或：registry.create_engine("xiaoao")    # 傲娇猫系
# 或：registry.create_engine("linyuan")   # 理性导师型

response = await engine.chat(
    user_id="user_001",
    message="明天有场重要面试，心里特别焦虑……",
)
print(response)
# → "哎～面试前紧张是很正常的呀。你已经准备得很充分了，我相信你！🌟
#    要不要说说看，具体是哪部分让你最担心？"
```

---

## 🎯 核心功能

| 功能 | 说明 |
|------|------|
| 🤗 **情绪智能** | 实时情绪识别（12种情绪类型），含强度评分 |
| 🧠 **三层记忆系统** | 短期 → 情景 → 长期，塑造真实的陪伴关系 |
| 💬 **多角色体系** | 3个内置角色 + 轻松创建自定义角色 |
| 🌙 **主动关怀** | 自动发送早安问候、晚安祝福、定时关心 |
| 🛡️ **危机干预** | 自动识别危机关键词，提供专业心理援助资源 |
| 🔄 **多模型支持** | 开箱即用 OpenAI GPT-4o、Anthropic Claude、DeepSeek |
| 🚀 **生产就绪API** | FastAPI 服务，支持 REST、WebSocket、自动生成接口文档 |
| 🐳 **一键部署** | Docker Compose，分分钟本地运行 |

---

## 🏗️ 系统架构

```
┌──────────────────────────────────────────────────────────────┐
│                        用户层                                  │
│              App · 网页 · 微信 · API · 语音设备                 │
└──────────────────────────┬───────────────────────────────────┘
                           │
┌──────────────────────────▼───────────────────────────────────┐
│                      API 网关 (FastAPI)                       │
│              REST · WebSocket · OpenAPI 自动文档                │
└───────┬──────────────────┬───────────────────┬──────────────┘
        │                  │                   │
┌───────▼──────┐  ┌────────▼───────┐  ┌────────▼────────┐
│   对话引擎    │  │    情绪识别     │  │    主动关怀    │
│   (核心)     │  │  (12种情绪)    │  │    调度器      │
└───────┬──────┘  └────────────────┘  └────────────────┘
        │
        ├── 记忆系统（三层）
        │   ├── 短期：Redis / 内存
        │   ├── 情景：SQLite（日总结）
        │   └── 长期：Qdrant / 向量库
        │
        └── LLM 提供商
            ├── OpenAI (GPT-4o / GPT-4o-mini)
            ├── Anthropic (Claude 3.5 Haiku / Sonnet)
            └── DeepSeek (deepseek-chat)
```

---

## 👥 内置角色一览

| 角色 | ID | 风格 | 适合场景 |
|------|-----|------|---------|
| **云朵 ☁️** | `cloudy` | 温暖、柔和、共情 | 通用情绪支持、孤独陪伴 |
| **小傲 😾** | `xiaoao` | 傲娇、嘴硬心软、有点毒舌 | 年轻用户、轻松氛围 |
| **林远 🌲** | `linyuan` | 理性、有深度、启发思考 | 个人成长、职业规划 |

每个角色都有独特的**人格画像**、**背景故事**、**语言习惯**和**关系阶段系统**，会随着对话深入不断成长。

---

## 🚀 快速开始

### 环境要求

- Python 3.10+
- 一个 LLM API 密钥（OpenAI / Anthropic / DeepSeek）

### 1. 克隆 & 安装

```bash
git clone https://github.com/CloudWhisper/CloudWhisper.git
cd CloudWhisper
pip install -r requirements.txt
```

### 2. 配置 API 密钥

```bash
cp .env.example .env
# 编辑 .env 文件，填入你的 API 密钥：
# OPENAI_API_KEY=sk-xxxxx
```

### 3. 运行

```bash
# 启动 API 服务
uvicorn src.api.server:create_app --factory --reload

# 或直接运行
python -m src.api.server
```

### 4. 开始体验

浏览器打开 **http://localhost:8000/docs** 查看交互式 API 文档。

或直接测试：

```bash
curl -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{
    "user_id": "user_001",
    "message": "今天心情很差，工作上出了好多问题……",
    "user_name": "小明"
  }'
```

---

## 🐳 Docker 部署

```bash
# 一键启动全部服务（API + Redis + Qdrant）
cd docker
docker-compose up -d

# 查看日志
docker-compose logs -f api
```

---

## 📖 文档导航

| 文档 | 说明 |
|------|------|
| [README (English)](README.md) | 英文项目介绍 |
| [中文自述](README_zh-CN.md) | 本文档 |
| [贡献指南](CONTRIBUTING.md) | 如何参与贡献 |
| [架构设计](docs/ARCHITECTURE.md) | 深入理解技术架构 |
| [角色设计](docs/CHARACTER_DESIGN.md) | 如何设计你自己的AI角色 |
| [API文档](docs/API_REFERENCE.md) | 完整API参考 |

---

## 🧪 创建自定义角色

CloudWhisper 的角色体系完全可扩展，只需继承 `CharacterConfig` 即可：

```python
from src.models.schemas import CharacterConfig

class YourCharacter(CharacterConfig):
    def __init__(self) -> None:
        super().__init__(
            id="your_id",
            name="你的名字",
            display_name="你的名字 🌟",
            description="是什么让你的角色与众不同",
            # 大五人格 (1-10)
            extraversion=5,
            stability=7,
            openness=8,
            agreeableness=9,
            conscientiousness=6,
            # 交流风格
            sentence_length="short",      # short | medium | long
            response_style="warm",       # warm | humorous | rational | tsundere
            use_emoji=True,
            wave_suffix=True,            # 句尾使用 ～
            verbal_quirks=["哎", "嗯", "～"],
            # 背景故事 & 边界
            backstory="你的角色背景故事……",
            boundaries=["我不会评判你的选择", "我无法提供医疗建议"],
        )

# 注册角色
registry = CharacterRegistry()
registry.register(YourCharacter())
```

---

## 🔌 API 一览

| 接口 | 方法 | 说明 |
|------|------|------|
| `/chat` | POST | 发送消息，获取情感回应 |
| `/chat/stream/{user_id}` | GET | 流式响应（SSE）|
| `/emotion` | POST | 从文本检测情绪 |
| `/characters` | GET | 列出所有可用角色 |
| `/characters/{id}` | GET | 获取角色详情 |
| `/relationship/{user_id}` | GET | 获取关系阶段 |
| `/relationship/{user_id}/advance` | POST | 推进关系阶段 |
| `/health` | GET | 健康检查 |

完整文档：**http://localhost:8000/docs**（Swagger UI）或 **http://localhost:8000/redoc**（ReDoc）。

---

## 📊 项目信息

```
语言：Python 3.10+
协议：MIT
框架：FastAPI + Pydantic
存储：SQLite（默认）+ Redis + Qdrant（可选）
LLM：OpenAI / Anthropic / DeepSeek
```

---

## 🤝 参与贡献

欢迎所有形式的贡献！CloudWhisper 是一个年轻的开源项目 —— 你的想法可以塑造它的未来。

请阅读 [CONTRIBUTING.md](CONTRIBUTING.md) 了解行为规范和 Pull Request 流程。

**开发环境设置：**
```bash
git clone https://github.com/CloudWhisper/CloudWhisper.git
cd CloudWhisper
pip install -r requirements.txt
pytest tests/
```

---

## ⚠️ 免责声明

CloudWhisper 专为**情感支持与陪伴**而设计，不构成专业心理健康治疗。

- 它**不能**替代心理咨询、医疗或法律服务
- 如你或身边的人处于危机状态，请立即联系专业帮助
- 系统会自动检测危机关键词并提供专业心理援助热线

---

<div align="center">

**☁️ 云端细语 —— 在每一次对话中，倾听你，陪伴你。**

**如果 CloudWhisper 对你有帮助，请给我们一颗 ⭐ —— 这对第一次做开源项目的人来说，是莫大的鼓励！**

用 💙 由 CloudWhisper 社区打造

</div>
