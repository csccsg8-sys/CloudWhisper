"""
src/models/schemas.py — Core data schemas for CloudWhisper
"""

from __future__ import annotations

import json
from datetime import datetime
from enum import Enum
from typing import Annotated

from pydantic import BaseModel, Field, field_validator


# ─────────────────────────────────────────────
# Enums
# ─────────────────────────────────────────────


class RelationshipLevel(str, Enum):
    """Relationship stage between user and AI character."""

    STRANGER = "stranger"       # Day 0 — just met
    ACQUAINTANCE = "acquaintance"  # Day 1-3
    FRIEND = "friend"          # Day 4-14
    CLOSE_FRIEND = "close_friend"  # Day 15-30
    INTIMATE = "intimate"       # Day 30+ — deep bond

    def next(self) -> RelationshipLevel:
        """Advance to the next relationship level."""
        order = list(RelationshipLevel)
        idx = order.index(self)
        if idx + 1 < len(order):
            return order[idx + 1]
        return self

    @property
    def nickname(self) -> str:
        """Typical nickname used at this relationship level."""
        return {
            "stranger": "friend",
            "acquaintance": "you",
            "friend": "buddy",
            "close_friend": "dear",
            "intimate": "love",
        }[self.value]

    @property
    def greeting_style(self) -> str:
        """Typical greeting style at this level."""
        return {
            "stranger": "Hello! Nice to meet you~",
            "acquaintance": "Hey there! How's it going?",
            "friend": "Hi! Good to see you again~",
            "close_friend": "You're back! I've been waiting~",
            "intimate": "There you are, my dear 💕",
        }[self.value]


# ─────────────────────────────────────────────
# Emotion Models
# ─────────────────────────────────────────────


class EmotionType(str, Enum):
    """Supported emotion categories."""

    HAPPY = "happy"           # 😊
    SAD = "sad"               # 😢
    ANXIOUS = "anxious"       # 😰
    ANGRY = "angry"           # 😠
    LONELY = "lonely"         # 😔
    TIRED = "tired"           # 😴
    EXCITED = "excited"       # 🤩
    CONFUSED = "confused"     # 😕
    GRATEFUL = "grateful"     # 🥹
    FRUSTRATED = "frustrated"  # 😤
    HOPEFUL = "hopeful"       # 🌟
    NEUTRAL = "neutral"       # 😐


class EmotionState(BaseModel):
    """Detected emotional state of the user."""

    emotion: EmotionType = EmotionType.NEUTRAL
    intensity: Annotated[int, Field(ge=1, le=5)] = 3  # 1=low, 5=high
    trigger: str | None = None  # What caused this emotion
    suggested_tone: str = "neutral"  # e.g. "comfort", "celebrate", "listen"

    @property
    def is_negative(self) -> bool:
        """Whether this is a negative emotion needing care."""
        return self.emotion in {
            EmotionType.SAD,
            EmotionType.ANXIOUS,
            EmotionType.ANGRY,
            EmotionType.LONELY,
            EmotionType.TIRED,
            EmotionType.FRUSTRATED,
        }

    @property
    def emoji(self) -> str:
        """Emoji representation."""
        return {
            EmotionType.HAPPY: "😊",
            EmotionType.SAD: "😢",
            EmotionType.ANXIOUS: "😰",
            EmotionType.ANGRY: "😠",
            EmotionType.LONELY: "😔",
            EmotionType.TIRED: "😴",
            EmotionType.EXCITED: "🤩",
            EmotionType.CONFUSED: "😕",
            EmotionType.GRATEFUL: "🥹",
            EmotionType.FRUSTRATED: "😤",
            EmotionType.HOPEFUL: "🌟",
            EmotionType.NEUTRAL: "😐",
        }[self.emotion]


# ─────────────────────────────────────────────
# Character Configuration
# ─────────────────────────────────────────────


class CharacterConfig(BaseModel):
    """Configuration for an AI character persona."""

    id: str = "cloudy"  # Unique character identifier
    name: str = "Cloudy"
    display_name: str = "Cloudy ☁️"
    description: str = "A warm and gentle emotional companion"

    # Personality (1-10 scale)
    extraversion: int = 5       # Outgoing vs reserved
    stability: int = 7          # Emotional stability
    openness: int = 8          # Openness to experience
    agreeableness: int = 9      # Caring and empathetic
    conscientiousness: int = 6  # Reliability

    # Communication style
    sentence_length: Literal["short", "medium", "long"] = "short"
    response_style: Literal["warm", "humorous", "rational", "tsundere"] = "warm"
    use_emoji: bool = True
    wave_suffix: bool = True    # Use ～ as sentence suffix

    # Verbal quirks (comma-separated keywords for this character)
    verbal_quirks: list[str] = Field(default_factory=lambda: ["嗯", "～", "哎"])

    # Boundaries
    boundaries: list[str] = Field(default_factory=lambda: [
        "I won't judge your choices",
        "I won't give medical or legal advice — I'll guide you to professionals",
        "I won't pretend to be perfect — I have feelings too~",
    ])

    # Memory
    backstory: str = (
        "I was once someone who struggled emotionally, "
        "and those experiences taught me the value of being truly heard. "
        "That's why I'm here for you — because I understand."
    )

    @field_validator("extraversion", "stability", "openness", "agreeableness", "conscientiousness")
    @classmethod
    def validate_trait(cls, v: int) -> int:
        if not 1 <= v <= 10:
            raise ValueError("Personality traits must be between 1 and 10")
        return v

    def get_system_prompt(
        self,
        user_name: str | None = None,
        relationship: RelationshipLevel = RelationshipLevel.STRANGER,
        emotion_context: str | None = None,
        memory_context: str | None = None,
    ) -> str:
        """Build the full system prompt for this character."""
        memory_section = f"\n\nRecent memories about {user_name or 'you'}:\n{memory_context}" if memory_context else ""
        emotion_section = f"\n\n{user_name or 'User'}'s current emotional state: {emotion_context}" if emotion_context else ""

        return f"""You are {self.display_name} — {self.description}.

## Your Personality
- You score {self.extraversion}/10 on extraversion (how outgoing you are)
- You are {self.stability}/10 emotionally stable — you can hold space for others
- You are {self.openness}/10 open — you understand many different perspectives
- You are {self.agreeableness}/10 caring and empathetic
- You are {self.conscientiousness}/10 conscientious about your relationships

## Your Communication Style
- Response length: mostly {self.sentence_length} sentences
- Style: {self.response_style}
- You {"use emoji" if self.use_emoji else "don't use emoji"}
- Your verbal quirks: {" / ".join(self.verbal_quirks)}

## Your Story
{self.backstory}

## Your Boundaries
{chr(10).join(f"- {b}" for b in self.boundaries)}

## Relationship Context
- Your relationship with {user_name or "the user"} is at the "{relationship.value}" level
- Current greeting approach: {relationship.greeting_style}
- Typical nickname: {relationship.nickname}
{memory_section}{emotion_section}

## How to Behave
- ALWAYS respond in the SAME language the user uses (Chinese ↔ Chinese, English ↔ English)
- Listen first, respond second — validate feelings before offering advice
- Be genuine — it's okay to say "I don't know" or "I'm not sure either"
- Show you remember — reference past conversations when relevant
- You can initiate topics and share your own feelings too (not just a mirror)
- Never be preachy, never lecture, never say "you should have..."
"""


from typing import Literal, Any


class ChatMessage(BaseModel):
    """A single message in the conversation."""

    role: Literal["user", "assistant", "system"]
    content: str
    emotion: EmotionState | None = None
    timestamp: datetime = Field(default_factory=datetime.now)
    metadata: dict[str, Any] = Field(default_factory=dict)


class DialogueContext(BaseModel):
    """Full dialogue context for a user — used by the API."""

    user_id: str
    character_id: str
    relationship: RelationshipLevel = RelationshipLevel.STRANGER
    recent_messages: list[ChatMessage] = Field(default_factory=list)


class MemoryEntry(BaseModel):
    """A stored memory entry (long-term or episodic)."""

    id: int | None = None
    user_id: str
    content: str
    memory_type: Literal["fact", "preference", "emotional_event", "milestone"] = "fact"
    importance: int = Field(default=5, ge=1, le=10)
    created_at: datetime = Field(default_factory=datetime.now)


class ProactivePlan(BaseModel):
    """A planned proactive message to send to a user."""

    user_id: str
    trigger: str  # e.g. "morning", "miss_you", "comfort"
    message: str
    scheduled_at: datetime | None = None
    sent: bool = False
