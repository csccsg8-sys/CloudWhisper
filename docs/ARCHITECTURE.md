# 🏗️ CloudWhisper Architecture Guide · 云心私语架构设计

> **A deep dive into how CloudWhisper's emotional companion AI system is designed.**

---

## 📐 Overview

CloudWhisper follows a **modular, layered architecture** designed for extensibility, safety, and production-readiness.

```
User Input
    │
    ▼
┌─────────────────────────────────────────┐
│         Safety Layer (Crisis Check)      │
│  Crisis keyword detection → Crisis mode   │
└──────────────┬──────────────────────────┘
               │
    ┌──────────▼──────────────────────┐
    │      Emotion Recognizer           │
    │  LLM-based + Keyword fallback     │
    │  → EmotionState (type + intensity)│
    └──────────┬──────────────────────┘
               │
    ┌──────────▼──────────────────────┐
    │      Memory System (3 Layers)    │
    │  Short-term → Episodic → Long-term│
    └──────────┬──────────────────────┘
               │
    ┌──────────▼──────────────────────┐
    │     Dialogue Engine (Core)        │
    │  System Prompt + Memory + Emotion  │
    │  → LLM API Call                   │
    └──────────┬──────────────────────┘
               │
    ┌──────────▼──────────────────────┐
    │      Response Safety Check       │
    │  Content moderation + sanitization│
    └──────────┬──────────────────────┘
               │
    ┌──────────▼──────────────────────┐
    │      Memory Update                │
    │  Store this exchange              │
    └──────────┬──────────────────────┘
               │
         Response Output
```

---

## 🧠 Memory System Architecture

### Design Philosophy

The three-layer memory system is inspired by **human memory research**:

1. **Working Memory (Short-term)**: Limited capacity (~7 items), handles current conversation
2. **Episodic Memory**: Stores daily summaries of significant events
3. **Semantic Memory (Long-term)**: Stores facts, preferences, and relationship milestones

### Layer Details

#### Layer 1: Short-term Memory
- **Storage**: Redis (production) or in-memory (development)
- **Capacity**: Last 50 messages per user
- **TTL**: Session-based (cleared when session ends)
- **Update frequency**: Every message

#### Layer 2: Episodic Memory
- **Storage**: SQLite / PostgreSQL
- **Capacity**: 14 days of summaries per user
- **Update frequency**: Auto-generated every 10 messages (or daily)
- **Summary method**: Extractive summarization + emotion tagging

#### Layer 3: Long-term Memory
- **Storage**: Qdrant (vector store) or SQLite fallback
- **Capacity**: Unlimited (key facts only)
- **Trigger**: Emotion intensity ≥ 4, or explicit memory commands
- **Retrieval**: Semantic similarity search

### Memory Retrieval Flow

```
User message: "Tell me about my hobby"
           │
           ▼
┌──────────────────────────────────────────────────────┐
│               Context Builder                          │
│  1. Query long-term: semantic search for "hobby"     │
│  2. Query episodic: last 5 daily summaries           │
│  3. Query short-term: last 10 messages                │
│  4. Merge with relevance scoring                      │
└──────────────────────────┬────────────────────────────┘
                           │
                           ▼
               "You mentioned you're into photography
                last week. Your recent photos look great!"
```

---

## 🤖 Multi-Character System

### Character Loading

```python
registry = CharacterRegistry()
registry.register(WarmFriendCharacter())
registry.register(TsundereCharacter())
registry.register(MentorCharacter())

engine = registry.create_engine("cloudy")
```

### Character Switching

Users can switch between characters via API:

```bash
curl -X POST http://localhost:8000/chat \
  -d '{"user_id": "u1", "message": "Hi", "character_id": "xiaoao"}'
```

### Creating Custom Characters

```python
class MyCharacter(CharacterConfig):
    def __init__(self):
        super().__init__(
            id="my_character",
            name="My Character",
            display_name="My Character 🌸",
            description="A brief, compelling description",
            # Big Five personality traits (1-10):
            extraversion=5,
            stability=7,
            openness=8,
            agreeableness=9,
            conscientiousness=6,
            # Communication:
            sentence_length="short",
            response_style="warm",
            use_emoji=True,
            wave_suffix=True,
            verbal_quirks=["哎", "嗯"],
            # Story:
            backstory="...",
            boundaries=["..."],
        )
```

---

## 🛡️ Safety & Crisis Detection

### Three-Layer Safety

```
Layer 1: Keyword filter (synchronous, <1ms)
  ↓ If triggered
Layer 2: LLM safety check (async, 10-50ms)
  ↓ If still triggered
Layer 3: Human review queue (async)
```

### Crisis Response Flow

```
1. User sends: "I don't want to live anymore"
2. Keyword filter catches: ["不想活", "don't want to live"]
3. Engine returns crisis response:
   "I really care about you. You're not alone.
    Please reach out for help:
    北京心理危机干预中心: 010-82951332"
4. Ops team is notified (future: webhook)
```

### Configuration

```python
# In settings.py
crisis_keywords = [
    "自杀", "自残", "不想活", "suicide", "kill myself",
    "结束生命", "一了百了",
]
crisis_response = "..."  # Multilingual
```

---

## 🔄 Multi-Model Routing

### Provider Selection

```python
# Automatic: select based on available API keys
if settings.anthropic_api_key:
    model = "claude-3-5-haiku"
elif settings.openai_api_key:
    model = "gpt-4o-mini"
```

### Cost Optimization

| Task Type | Model | Cost |
|-----------|-------|------|
| Emotion detection | Claude Haiku / GPT-4o-mini | ~$0.001 |
| Casual chat | GPT-4o-mini / DeepSeek | ~$0.01 |
| Deep emotional support | GPT-4o / Claude Sonnet | ~$0.05 |

### Context Compression

When conversation exceeds token limit:
1. Summarize oldest messages (LLM call)
2. Replace old history with summary
3. Continue with compressed context

---

## 🌙 Proactive Messaging System

### Trigger Types

```
1. Time-based
   ├── Morning (8:00-9:00 AM) — "Good morning~"
   ├── Evening (21:00-23:00 PM) — "Don't stay up too late"
   └── Random (12:00, 14:00, 17:00) — "How's your day going?"

2. Absence-based
   └── User silent for 48h — "Haven't heard from you… everything okay?"

3. Event-based
   ├── User had negative emotion → Follow up 2h later
   └── User mentioned event → Check in next day
```

### User Preference Respect

```python
# Users can disable proactive messaging
settings.proactive_enabled = False

# Or limit to certain hours
settings.proactive_active_hours_start = 9  # 9 AM
settings.proactive_active_hours_end = 22    # 10 PM
```

---

## 🚀 Deployment Architecture

### Development (Local)

```
Python process (FastAPI)
  └── SQLite database
  └── No Redis (optional)
  └── No Qdrant (optional)
```

### Production (Recommended)

```
                    ┌─────────────┐
                    │  CDN / WAF  │
                    └──────┬──────┘
                           │
                    ┌──────▼──────┐
                    │ Load Balancer│
                    └──────┬──────┘
              ┌────────────┼────────────┐
              │            │            │
        ┌─────▼─────┐ ┌────▼────┐ ┌────▼────┐
        │  API Pod  │ │ API Pod │ │ API Pod │
        └─────┬─────┘ └────┬────┘ └────┬────┘
              │            │            │
              └────────────┼────────────┘
                           │
         ┌─────────────────┼─────────────────┐
         │                 │                 │
    ┌────▼────┐      ┌─────▼────┐     ┌─────▼────┐
    │  Redis  │      │PostgreSQL│     │  Qdrant  │
    │ (Cache) │      │  (Data)  │     │ (Vector) │
    └─────────┘      └──────────┘     └──────────┘
```

### Environment Variables

```bash
# Required
OPENAI_API_KEY=sk-xxx  # OR
ANTHROPIC_API_KEY=sk-ant-xxx  # OR
DEEPSEEK_API_KEY=xxx

# Optional (for scale)
REDIS_ENABLED=true
REDIS_URL=redis://host:6379
VECTOR_STORE_ENABLED=true
QDRANT_URL=http://qdrant:6333
```

---

## 🔮 Future Architecture Plans

- [ ] **Voice Interface**: WebRTC + TTS for voice conversations
- [ ] **Multi-modal**: Image understanding for emotional context
- [ ] **Federated Learning**: Privacy-preserving model improvement
- [ ] **Plugin System**: Community-contributed personality modules
- [ ] **Analytics Dashboard**: Emotional well-being trends over time

---

*Last updated: 2024*
