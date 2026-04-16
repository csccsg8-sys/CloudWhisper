"""
src/models/emotion.py — Emotion detection and classification for CloudWhisper
"""

import re
from typing import Any

import httpx

from src.config import get_settings
from src.models.schemas import EmotionState, EmotionType


class EmotionDetector:
    """
    Detects emotional state from user text.
    Supports LLM-based (recommended) and keyword-based (fallback) detection.
    """

    # ─── Keyword-to-Emotion mapping (fallback) ───────────────────────────────

    KEYWORD_MAP: dict[EmotionType, list[str]] = {
        EmotionType.HAPPY: ["开心", "高兴", "快乐", "happy", "great", "wonderful", "太好了", "真棒", "耶", "哈哈"],
        EmotionType.SAD: ["难过", "伤心", "sad", "crying", "郁闷", "失落", "depressed", "心情不好", "想哭", "哭"],
        EmotionType.ANXIOUS: ["焦虑", "紧张", "anxious", "worried", "害怕", "担心", "不安", "慌", "怕"],
        EmotionType.ANGRY: ["生气", "愤怒", "angry", "furious", "恼火", "烦死了", "气死了", "讨厌"],
        EmotionType.LONELY: ["孤独", "寂寞", "lonely", "没人", "一个人", "孤单", "空落落"],
        EmotionType.TIRED: ["累", "困", "疲惫", "tired", "exhausted", "想睡觉", "没精神", "疲惫"],
        EmotionType.EXCITED: ["兴奋", "激动", "excited", "太棒了", "开心到飞起", "期待", "冲"],
        EmotionType.CONFUSED: ["迷茫", "困惑", "confused", "不懂", "怎么办", "不知道怎么办", "晕"],
        EmotionType.GRATEFUL: ["谢谢", "感谢", "thank", "感激", "感恩", "幸亏有", "有你在真好"],
        EmotionType.FRUSTRATED: ["挫败", "受挫", "frustrated", "失败", "搞不定", "无语", "算了"],
        EmotionType.HOPEFUL: ["希望", "hope", "相信", "会好起来的", "加油", "努力", "一定会"],
    }

    def __init__(self) -> None:
        self.settings = get_settings()
        self._client: httpx.AsyncClient | None = None

    async def detect(self, text: str, user_id: str = "default") -> EmotionState:
        """
        Detect emotional state from text.
        Tries LLM-based detection first, falls back to keyword matching.
        """
        if not text or not text.strip():
            return EmotionState()

        # Try LLM-based detection first
        llm_result = await self._detect_via_llm(text)
        if llm_result:
            return llm_result

        # Fallback: keyword-based detection
        return self._detect_via_keywords(text)

    async def _detect_via_llm(self, text: str) -> EmotionState | None:
        """Use LLM API for nuanced emotion detection."""
        if not self.settings.anthropic_api_key and not self.settings.openai_api_key:
            return None

        prompt = f"""Analyze the emotional state of this message. Respond ONLY with valid JSON:

Message: "{text}"

Respond with this exact JSON format (no other text):
{{"emotion": "happy|sad|anxious|angry|lonely|tired|excited|confused|grateful|frustrated|hopeful|neutral", "intensity": 1-5, "trigger": "brief cause of emotion or null", "suggested_tone": "how to respond"}}"""

        try:
            result = await self._call_llm(prompt)
            data = self._parse_json(result)
            if data and "emotion" in data:
                return EmotionState(
                    emotion=EmotionType(data["emotion"]),
                    intensity=int(data.get("intensity", 3)),
                    trigger=data.get("trigger"),
                    suggested_tone=data.get("suggested_tone", "neutral"),
                )
        except Exception:
            pass
        return None

    async def _call_llm(self, prompt: str) -> str:
        """Call LLM API for emotion detection."""
        settings = self.settings

        if settings.anthropic_api_key:
            async with httpx.AsyncClient(timeout=10.0) as client:
                resp = await client.post(
                    f"{settings.anthropic_base_url}/messages",
                    headers={
                        "x-api-key": settings.anthropic_api_key,
                        "anthropic-version": "2023-06-01",
                        "content-type": "application/json",
                    },
                    json={
                        "model": settings.anthropic_model,
                        "max_tokens": 200,
                        "messages": [{"role": "user", "content": prompt}],
                    },
                )
                resp.raise_for_status()
                data = resp.json()
                return data["content"][0]["text"]

        elif settings.openai_api_key:
            async with httpx.AsyncClient(timeout=10.0) as client:
                resp = await client.post(
                    f"{settings.openai_base_url}/chat/completions",
                    headers={
                        "Authorization": f"Bearer {settings.openai_api_key}",
                        "content-type": "application/json",
                    },
                    json={
                        "model": settings.openai_model,
                        "messages": [{"role": "user", "content": prompt}],
                        "max_tokens": 200,
                        "temperature": 0.3,
                    },
                )
                resp.raise_for_status()
                data = resp.json()
                return data["choices"][0]["message"]["content"]

        return ""

    def _parse_json(self, text: str) -> dict[str, Any] | None:
        """Extract JSON from LLM response."""
        try:
            import json as _json
            return _json.loads(text.strip())
        except Exception:
            match = re.search(r"\{[^{}]*\}", text.strip())
            if match:
                try:
                    return _json.loads(match.group())
                except Exception:
                    pass
        return None

    def _detect_via_keywords(self, text: str) -> EmotionState:
        """Fallback: keyword-based emotion detection."""
        text_lower = text.lower()
        scores: dict[EmotionType, float] = {}

        for emotion, keywords in self.KEYWORD_MAP.items():
            score = sum(1 for kw in keywords if kw in text_lower)
            if score > 0:
                scores[emotion] = score

        if not scores:
            return EmotionState()

        top_emotion = max(scores, key=scores.get)  # type: ignore
        raw_score = scores[top_emotion]
        intensity = min(5, max(1, int(raw_score * 1.5)))

        # Find trigger (the keyword that matched)
        trigger = None
        for kw in self.KEYWORD_MAP[top_emotion]:
            if kw in text_lower:
                trigger = f"mentioned {kw}"
                break

        tone_map: dict[EmotionType, str] = {
            EmotionType.HAPPY: "celebrate",
            EmotionType.SAD: "comfort",
            EmotionType.ANXIOUS: "reassure",
            EmotionType.ANGRY: "validate",
            EmotionType.LONELY: "connect",
            EmotionType.TIRED: "support",
            EmotionType.EXCITED: "share joy",
            EmotionType.CONFUSED: "clarify",
            EmotionType.GRATEFUL: "acknowledge",
            EmotionType.FRUSTRATED: "encourage",
            EmotionType.HOPEFUL: "affirm",
            EmotionType.NEUTRAL: "neutral",
        }

        return EmotionState(
            emotion=top_emotion,
            intensity=intensity,
            trigger=trigger,
            suggested_tone=tone_map.get(top_emotion, "neutral"),
        )
