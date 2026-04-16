# ☁️ CloudWhisper · 云心私语

> **An open-source emotional companion AI framework — warm, empathetic, and always there.**

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/python-3.10+-green.svg)](https://www.python.org/)
[![API](https://img.shields.io/badge/API-FastAPI-orange.svg)](https://fastapi.tiangolo.com/)
[![PRs Welcome](https://img.shields.io/badge/PRs-Welcome-brightgreen.svg)](CONTRIBUTING.md)

<!-- ALL-CONTRIBUTORS-BADGE:START - Do not remove or modify this section -->
[![All Contributors](https://img.shields.io/badge/all_contributors-1-orange.svg?style=flat-square)](#contributors-)
<!-- ALL-CONTRIBUTORS-BADGE:END -->

---

**English** · [简体中文](README_zh-CN.md) · [日本語](README_ja.md)

---

## ✨ What is CloudWhisper?

CloudWhisper is an **open-source emotional companion AI framework** that makes it easy to build AI applications focused on human connection, empathy, and emotional well-being.

Unlike traditional chatbots built for task completion, CloudWhisper is built for **emotional resonance**. It's the difference between a search engine and a friend — CloudWhisper listens, remembers, and responds with genuine warmth.

```python
from src.core.dialogue_engine import DialogueEngine
from src.characters.base import CharacterRegistry

# Start chatting with Cloudy, the warm companion
registry = CharacterRegistry()
engine = registry.create_engine("cloudy")  # warm, empathetic friend
# or: registry.create_engine("xiaoao")    # 傲娇 cat-type
# or: registry.create_engine("linyuan")  # rational mentor

response = await engine.chat(
    user_id="user_001",
    message="I'm feeling really anxious about my job interview tomorrow...",
)
print(response)
# → "Hey, it's completely normal to feel nervous before something important. 
#    You've prepared well, and I believe in you~ 🌟 
#    Want to talk through what's worrying you?"
```

---

## 🎯 Key Features

| Feature | Description |
|---------|-------------|
| 🤗 **Emotional Intelligence** | Real-time emotion detection (12 emotion types) with intensity scoring |
| 🧠 **Three-Layer Memory** | Short-term → Episodic → Long-term, creating genuine relationship continuity |
| 💬 **Multi-Character System** | 3 built-in personas + easy custom character creation |
| 🌙 **Proactive Caring** | Sends morning greetings, evening wind-downs, and check-ins automatically |
| 🛡️ **Crisis Detection** | Automatically detects crisis keywords and provides professional resources |
| 🔄 **Multi-Model Support** | Works with OpenAI GPT-4o, Anthropic Claude, and DeepSeek out of the box |
| 🚀 **Production-Ready API** | FastAPI server with REST endpoints, WebSocket support, and OpenAPI docs |
| 🐳 **One-Click Deploy** | Docker Compose for instant local deployment |

---

## 🏗️ Architecture

```
┌──────────────────────────────────────────────────────────────┐
│                        User Layer                             │
│         App · Web · WeChat · API · Voice Device              │
└──────────────────────────┬───────────────────────────────────┘
                           │
┌──────────────────────────▼───────────────────────────────────┐
│                      API Gateway (FastAPI)                    │
│              REST · WebSocket · OpenAPI Docs                  │
└───────┬──────────────────┬───────────────────┬────────────────┘
        │                  │                   │
┌───────▼──────┐  ┌────────▼───────┐  ┌───────▼────────┐
│   Dialogue    │  │     Emotion     │  │    Proactive   │
│   Engine      │  │   Recognizer   │  │     Sender     │
│   (Core)      │  │  (12 types)   │  │  (Scheduler)   │
└───────┬──────┘  └────────────────┘  └────────────────┘
        │
        ├── Memory System (3 layers)
        │   ├── Short-term: Redis / In-memory
        │   ├── Episodic: SQLite (daily summaries)
        │   └── Long-term: Qdrant / Vector store
        │
        └── LLM Providers
            ├── OpenAI (GPT-4o / GPT-4o-mini)
            ├── Anthropic (Claude 3.5 Haiku / Sonnet)
            └── DeepSeek (deepseek-chat)
```

---

## 👥 Built-in Characters

| Character | ID | Style | Best For |
|-----------|-----|-------|---------|
| **Cloudy ☁️** | `cloudy` | Warm, gentle, empathetic | General emotional support |
| **小傲 😾** | `xiaoao` | 傲娇, teasing, secretly caring | Younger audiences, playful dynamic |
| **林远 🌲** | `linyuan` | Rational, thoughtful, insightful | Personal growth, career guidance |

Each character has a unique **personality profile**, **backstory**, **verbal quirks**, and **relationship dynamics** that evolve over time.

---

## 🚀 Quick Start

### Prerequisites

- Python 3.10+
- An LLM API key (OpenAI / Anthropic / DeepSeek)

### 1. Clone & Install

```bash
git clone https://github.com/CloudWhisper/CloudWhisper.git
cd CloudWhisper
pip install -r requirements.txt
```

### 2. Configure API Key

```bash
cp .env.example .env
# Edit .env and add your API key:
# OPENAI_API_KEY=sk-xxxxx
```

### 3. Run

```bash
# Start the API server
uvicorn src.api.server:create_app --factory --reload

# Or run directly
python -m src.api.server
```

### 4. Try It Out

Open your browser to **http://localhost:8000/docs** for the interactive API docs.

Or test directly:

```bash
curl -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{
    "user_id": "user_001",
    "message": "I'm feeling really anxious about my job interview tomorrow...",
    "user_name": "Alex"
  }'
```

---

## 🐳 Docker Deployment

```bash
# Start all services (API + Redis + Qdrant)
cd docker
docker-compose up -d

# View logs
docker-compose logs -f api
```

---

## 📖 Documentation

| Document | Description |
|----------|-------------|
| [README (English)](README.md) | Project overview |
| [README 简体中文](README_zh-CN.md) | 中文项目介绍 |
| [CONTRIBUTING.md](CONTRIBUTING.md) | How to contribute |
| [ARCHITECTURE.md](docs/ARCHITECTURE.md) | Deep dive into the technical architecture |
| [CHARACTER_DESIGN.md](docs/CHARACTER_DESIGN.md) | How to design your own AI character |
| [API_REFERENCE.md](docs/API_REFERENCE.md) | Full API documentation |

---

## 🧪 Creating Your Own Character

CloudWhisper's character system is fully extensible. Here's how to create a custom character:

```python
from src.models.schemas import CharacterConfig

class YourCharacter(CharacterConfig):
    def __init__(self) -> None:
        super().__init__(
            id="your_id",
            name="Your Name",
            display_name="Your Name 🌟",
            description="What makes your character special",
            # Big Five personality (1-10)
            extraversion=5,
            stability=7,
            openness=8,
            agreeableness=9,
            conscientiousness=6,
            # Communication style
            sentence_length="short",     # short | medium | long
            response_style="warm",      # warm | humorous | rational | tsundere
            use_emoji=True,
            wave_suffix=True,           # Use ～ at end of sentences
            verbal_quirks=["哎", "嗯", "～"],
            # Story & boundaries
            backstory="Your character's background story...",
            boundaries=["I won't judge you", "I can't give medical advice"],
        )

# Register it
registry = CharacterRegistry()
registry.register(YourCharacter())
```

---

## 🔌 API Overview

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/chat` | POST | Send a message, get an emotional response |
| `/chat/stream/{user_id}` | GET | Stream response (SSE) |
| `/emotion` | POST | Detect emotion from text |
| `/characters` | GET | List all available characters |
| `/characters/{id}` | GET | Get character details |
| `/relationship/{user_id}` | GET | Get relationship level |
| `/relationship/{user_id}/advance` | POST | Advance relationship stage |
| `/health` | GET | Health check |

Full documentation available at **http://localhost:8000/docs** (Swagger UI) or **http://localhost:8000/redoc** (ReDoc).

---

## 📊 Project Stats

```text
Language: Python 3.10+
License: MIT
Framework: FastAPI + Pydantic
Storage: SQLite (default) + Redis + Qdrant (optional)
LLM: OpenAI / Anthropic / DeepSeek
```

---

## 🤝 Contributing

Contributions are warmly welcome! CloudWhisper is a young project — your ideas can shape its direction.

Please read [CONTRIBUTING.md](CONTRIBUTING.md) for details on our code of conduct and the pull request process.

**Development setup:**
```bash
git clone https://github.com/CloudWhisper/CloudWhisper.git
cd CloudWhisper
pip install -r requirements.txt
pip install -r requirements-dev.txt  # if available
pytest tests/
```

---

## ⚠️ Disclaimer

CloudWhisper is designed for **emotional support and companionship**, not professional mental health treatment.

- It is **not** a substitute for therapy, counseling, or medical care
- If you or someone you know is in crisis, please contact professional help immediately
- Crisis resources are automatically triggered when relevant keywords are detected

---

## 🙏 Acknowledgments

CloudWhisper draws inspiration from:
- [Replika](https://replika.com/) — pioneering emotional AI
- [Pi (Inflection AI)](https://pi.ai/) — empathetic conversational AI
- [Character.AI](https://character.ai/) — AI character platform
- [LangChain](https://python.langchain.com/) — LLM application framework
- The open-source community

---

<div align="center">

**☁️ A whisper in the clouds — understanding emotions, one conversation at a time.**

**If CloudWhisper helps you, please give it a ⭐ — it means the world to a first-time open-source maintainer!**

Built with 💙 by the CloudWhisper community

</div>
