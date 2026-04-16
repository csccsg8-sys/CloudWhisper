# 📡 CloudWhisper API Reference · 云心私语 API 参考

> **Full API documentation for CloudWhisper v1.0.0**

Interactive API docs: http://localhost:8000/docs (Swagger UI) or http://localhost:8000/redoc (ReDoc)

---

## Base URL

```
http://localhost:8000  # Local development
```

---

## 🔐 Authentication

Currently open (no auth required in v1.0). For production, add middleware:

```python
# Example: API key middleware
@app.middleware("http")
async def verify_api_key(request: Request, call_next):
    if request.url.path not in ["/health", "/docs"]:
        key = request.headers.get("X-API-Key")
        if key != settings.api_key:
            return JSONResponse({"error": "Unauthorized"}, status_code=401)
    return await call_next(request)
```

---

## 💬 Conversation Endpoints

### `POST /chat`

Send a message and receive an emotional companion's response.

**Request Body:**

| Field | Type | Required | Description |
|-------|------|---------|-------------|
| `user_id` | string | ✅ | Unique user identifier (1-100 chars) |
| `message` | string | ✅ | Message content (1-4000 chars) |
| `user_name` | string | ❌ | User's display name |
| `character_id` | string | ❌ | Character ID (default: "cloudy") |

**Response:**

```json
{
  "response": "Hey, it's completely normal to feel nervous before something important. You've prepared well, and I believe in you~ 🌟 Want to talk through what's worrying you?",
  "character_id": "cloudy",
  "character_name": "Cloudy ☁️",
  "timestamp": "2024-01-15T10:30:00",
  "emotion_detected": null,
  "relationship": "friend"
}
```

**Example:**

```bash
curl -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{
    "user_id": "user_001",
    "message": "I have an important job interview tomorrow and I'm really nervous...",
    "user_name": "Alex"
  }'
```

---

### `GET /chat/stream/{user_id}`

Stream responses using Server-Sent Events (SSE).

**Query Parameters:**

| Parameter | Type | Description |
|-----------|------|-------------|
| `message` | string | Message content |
| `user_name` | string | User's display name |
| `character_id` | string | Character ID (default: "cloudy") |

**Response:** `text/event-stream`

```
data: Hey, I understand you're feeling nervous about the interview...

data: You've worked really hard preparing for this, and that effort matters~

data: Would you like to do a quick mock interview together?
```

---

## 🫀 Emotion Endpoints

### `POST /emotion`

Detect emotional state from text.

**Request Body:**

| Field | Type | Required | Description |
|-------|------|---------|-------------|
| `text` | string | ✅ | Text to analyze |
| `user_id` | string | ❌ | User identifier |

**Response:**

```json
{
  "emotion": "anxious",
  "intensity": 4,
  "trigger": "job interview",
  "suggested_tone": "reassure",
  "is_negative": true
}
```

**Supported Emotions:**

| Emotion | Chinese | Description |
|---------|---------|-------------|
| `happy` | 开心 | Positive, joyful state |
| `sad` | 难过 | Low mood, grief |
| `anxious` | 焦虑 | Worry, nervousness |
| `angry` | 生气 | Frustration, irritation |
| `lonely` | 孤独 | Isolation, missing connection |
| `tired` | 疲惫 | Fatigue, exhaustion |
| `excited` | 兴奋 | High energy, enthusiasm |
| `confused` | 迷茫 | Uncertainty, puzzlement |
| `grateful` | 感激 | Thankfulness, appreciation |
| `frustrated` | 挫败 | Blocked, demotivated |
| `hopeful` | 希望 | Optimism, anticipation |
| `neutral` | 中性 | No strong emotion detected |

---

## 👥 Character Endpoints

### `GET /characters`

List all available companion characters.

**Response:**

```json
{
  "characters": [
    {
      "id": "cloudy",
      "name": "Cloudy ☁️",
      "description": "A warm and gentle emotional companion",
      "personality": {
        "extraversion": 5,
        "stability": 8,
        "openness": 8,
        "agreeableness": 9,
        "conscientiousness": 6
      },
      "style": {
        "response_length": "short",
        "response_style": "warm",
        "use_emoji": true
      }
    }
  ]
}
```

---

### `GET /characters/{character_id}`

Get detailed information about a specific character.

**Response:**

```json
{
  "id": "cloudy",
  "name": "Cloudy ☁️",
  "description": "A warm and gentle emotional companion who listens with her whole heart",
  "personality": {...},
  "verbal_quirks": ["嗯～", "哎", "抱抱", "我也是这样诶"],
  "backstory": "I've walked through dark nights too...",
  "boundaries": [
    "I won't judge your choices, ever",
    "I won't give medical or legal advice",
    "I won't pretend to be perfect"
  ]
}
```

---

## 💞 Relationship Endpoints

### `GET /relationship/{user_id}`

Get the current relationship level with a user.

**Response:**

```json
{
  "user_id": "user_001",
  "relationship": "friend",
  "nickname": "buddy"
}
```

---

### `POST /relationship/{user_id}/advance`

Advance to the next relationship level.

**Response:**

```json
{
  "user_id": "user_001",
  "relationship": "close_friend",
  "nickname": "dear"
}
```

---

## 🏥 System Endpoints

### `GET /health`

Health check — used for monitoring and load balancer probes.

**Response:**

```json
{
  "status": "healthy",
  "app": "CloudWhisper",
  "version": "1.0.0",
  "available_characters": ["cloudy", "xiaoao", "linyuan"],
  "active_engines": ["cloudy"]
}
```

---

## ❌ Error Responses

All endpoints return errors in this format:

```json
{
  "detail": "Error message describing what went wrong"
}
```

**Common HTTP status codes:**

| Code | Meaning |
|------|---------|
| `200` | Success |
| `400` | Bad request — invalid input |
| `404` | Character not found |
| `500` | Internal server error |
| `503` | LLM API unavailable |

---

## 📝 Python SDK Example

```python
import httpx

class CloudWhisperClient:
    def __init__(self, base_url: str = "http://localhost:8000"):
        self.base_url = base_url

    async def chat(self, user_id: str, message: str, **kwargs) -> str:
        async with httpx.AsyncClient() as client:
            resp = await client.post(
                f"{self.base_url}/chat",
                json={"user_id": user_id, "message": message, **kwargs},
            )
            resp.raise_for_status()
            return resp.json()["response"]

    async def detect_emotion(self, text: str) -> dict:
        async with httpx.AsyncClient() as client:
            resp = await client.post(
                f"{self.base_url}/emotion",
                json={"text": text},
            )
            resp.raise_for_status()
            return resp.json()

    async def list_characters(self) -> list[dict]:
        async with httpx.AsyncClient() as client:
            resp = await client.get(f"{self.base_url}/characters")
            resp.raise_for_status()
            return resp.json()["characters"]


# Usage
client = CloudWhisperClient()
response = await client.chat("user_001", "I'm feeling anxious today...")
emotion = await client.detect_emotion("I'm feeling anxious today...")
characters = await client.list_characters()
```

---

*Last updated: 2024*
