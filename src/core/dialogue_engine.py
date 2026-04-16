"""
src/core/dialogue_engine.py — The heart of CloudWhisper
Manages the full conversation lifecycle: emotion → memory → prompt → LLM → response
"""

import json
import logging
import re
import time
from datetime import datetime
from typing import Any

import httpx

from src.config import get_settings
from src.models.schemas import (
    ChatMessage,
    CharacterConfig,
    RelationshipLevel,
    DialogueContext,
    EmotionState,
)
from src.core.emotion_recognizer import EmotionRecognizer
from src.core.memory_system import MemorySystem

logger = logging.getLogger(__name__)


class DialogueEngine:
    """
    Core conversation engine for emotional companion AI.
    Orchestrates: emotion detection → memory retrieval → prompt building → LLM call → safety check → response
    """

    def __init__(
        self,
        character: CharacterConfig | None = None,
        memory_system: MemorySystem | None = None,
    ) -> None:
        self.settings = get_settings()
        self.character = character or self._default_character()
        self.memory = memory_system or MemorySystem()
        self.emotion_detector = EmotionRecognizer()
        self._http_client: httpx.AsyncClient | None = None

    # ─── Public API ───────────────────────────────────────────────────────────

    async def chat(
        self,
        user_id: str,
        message: str,
        user_name: str | None = None,
        stream: bool = False,
    ) -> str:
        """
        Process a user message and return the character's response.
        This is the main entry point for conversations.
        """
        start_time = time.time()
        user_id = str(user_id)

        try:
            # 1. Safety check — crisis detection
            if self._is_crisis(message):
                logger.warning(f"Crisis signal detected for user {user_id}")
                return self.settings.crisis_response

            # 2. Detect emotion
            emotion: EmotionState = await self.emotion_detector.detect(message, user_id)

            # 3. Update user profile (track emotion history)
            await self.memory.update_user_emotion(user_id, emotion, message)

            # 4. Load relationship level
            relationship = await self.memory.get_relationship(user_id)

            # 5. Build memory context
            memory_context = await self.memory.get_context(user_id, message, limit=5)

            # 6. Build system prompt
            system_prompt = self.character.get_system_prompt(
                user_name=user_name,
                relationship=relationship,
                emotion_context=f"{emotion.emotion.value} (intensity: {emotion.intensity}/5)",
                memory_context=memory_context,
            )

            # 7. Build conversation messages
            history = await self.memory.get_recent_messages(user_id, limit=20)
            messages = self._build_messages(system_prompt, history, message, user_name)

            # 8. Call LLM
            response_text = await self._call_llm(messages)

            # 9. Safety check on response
            if self._is_crisis(response_text) or self._is_safe_response(response_text):
                response_text = self._sanitize_response(response_text)

            # 10. Store this exchange
            await self.memory.add_message(
                user_id,
                ChatMessage(
                    role="user",
                    content=message,
                    emotion=emotion,
                    timestamp=datetime.now(),
                ),
            )
            await self.memory.add_message(
                user_id,
                ChatMessage(
                    role="assistant",
                    content=response_text,
                    timestamp=datetime.now(),
                ),
            )

            elapsed = time.time() - start_time
            logger.info(
                f"Chat completed for {user_id} in {elapsed:.2f}s | "
                f"Emotion: {emotion.emotion.value} | Response length: {len(response_text)}"
            )

            return response_text

        except Exception as e:
            logger.error(f"Error in chat for user {user_id}: {e}", exc_info=True)
            return self._fallback_response()

    async def get_context(self, user_id: str) -> DialogueContext:
        """Get full dialogue context for a user."""
        relationship = await self.memory.get_relationship(user_id)
        recent = await self.memory.get_recent_messages(user_id, limit=10)
        return DialogueContext(
            user_id=user_id,
            character_id=self.character.id,
            relationship=relationship,
            recent_messages=recent,
        )

    async def advance_relationship(self, user_id: str) -> RelationshipLevel:
        """Advance the relationship level for a user."""
        return await self.memory.advance_relationship(user_id)

    # ─── LLM Integration ──────────────────────────────────────────────────────

    async def _call_llm(self, messages: list[dict[str, str]]) -> str:
        """Call the configured LLM provider (supports OpenAI / Anthropic / DeepSeek)."""
        settings = self.settings

        if settings.anthropic_api_key:
            return await self._call_anthropic(messages)
        elif settings.openai_api_key:
            return await self._call_openai(messages)
        elif settings.deepseek_api_key:
            return await self._call_deepseek(messages)
        else:
            return self._demo_response()

    async def _call_openai(self, messages: list[dict[str, str]]) -> str:
        """Call OpenAI API (GPT-4o / GPT-4o-mini)."""
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.post(
                f"{self.settings.openai_base_url}/chat/completions",
                headers={
                    "Authorization": f"Bearer {self.settings.openai_api_key}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": self.settings.openai_model,
                    "messages": messages,
                    "max_tokens": 800,
                    "temperature": 0.8,
                },
            )
            resp.raise_for_status()
            data = resp.json()
            return data["choices"][0]["message"]["content"].strip()

    async def _call_anthropic(self, messages: list[dict[str, str]]) -> str:
        """Call Anthropic API (Claude 3.5 Haiku / Sonnet)."""
        system = messages[0]["content"] if messages else ""
        user_msgs = [m for m in messages if m["role"] != "system"]
        all_content = system + "\n\n" + "\n".join(m["content"] for m in user_msgs)

        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.post(
                f"{self.settings.anthropic_base_url}/messages",
                headers={
                    "x-api-key": self.settings.anthropic_api_key,
                    "anthropic-version": "2023-06-01",
                    "Content-Type": "application/json",
                },
                json={
                    "model": self.settings.anthropic_model,
                    "max_tokens": 800,
                    "messages": [{"role": "user", "content": all_content}],
                },
            )
            resp.raise_for_status()
            data = resp.json()
            return data["content"][0]["text"].strip()

    async def _call_deepseek(self, messages: list[dict[str, str]]) -> str:
        """Call DeepSeek API."""
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.post(
                f"{self.settings.deepseek_base_url}/chat/completions",
                headers={
                    "Authorization": f"Bearer {self.settings.deepseek_api_key}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": self.settings.deepseek_model,
                    "messages": messages,
                    "max_tokens": 800,
                    "temperature": 0.8,
                },
            )
            resp.raise_for_status()
            data = resp.json()
            return data["choices"][0]["message"]["content"].strip()

    # ─── Prompt Building ──────────────────────────────────────────────────────

    def _build_messages(
        self,
        system_prompt: str,
        history: list[ChatMessage],
        current_message: str,
        user_name: str | None = None,
    ) -> list[dict[str, str]]:
        """Build the full message list for the LLM."""
        messages = [{"role": "system", "content": system_prompt}]

        for msg in history[-self.settings.memory_short_term_max:]:
            messages.append({
                "role": "user" if msg.role == "user" else "assistant",
                "content": msg.content,
            })

        user_prefix = f"{user_name or 'User'}: " if user_name else ""
        messages.append({"role": "user", "content": f"{user_prefix}{current_message}"})

        return messages

    # ─── Safety ──────────────────────────────────────────────────────────────

    def _is_crisis(self, text: str) -> bool:
        """Detect crisis keywords in text."""
        text_lower = text.lower()
        return any(kw.lower() in text_lower for kw in self.settings.crisis_keywords)

    def _is_safe_response(self, text: str) -> bool:
        """Check if response passes basic safety heuristics."""
        if not text or len(text) < 2:
            return False
        return True

    def _sanitize_response(self, text: str) -> str:
        """Sanitize response content."""
        # Remove any potential harmful instructions that might be injected
        text = re.sub(r"<\|.*?\|>", "", text)
        return text.strip()

    # ─── Fallback ─────────────────────────────────────────────────────────────

    def _fallback_response(self) -> str:
        """Friendly fallback when LLM call fails."""
        import random
        fallbacks = [
            "Hmm, I'm having a little trouble thinking right now… but I'm still here for you 💭",
            "Something came up just now, but let's keep talking — I want to hear more~",
            "My mind went blank for a second! Can you tell me again?",
        ]
        return random.choice(fallbacks)

    def _demo_response(self) -> str:
        """Demo mode: works without API keys using keyword matching."""
        import random
        demos = [
            "I hear you~ This is a demo response. Set up your API key in .env to unlock full AI power! 🌟",
            "In full AI mode, I'd give you a thoughtful response right now. But first, configure your LLM provider! ✨",
        ]
        return random.choice(demos)

    # ─── Helpers ─────────────────────────────────────────────────────────────

    @staticmethod
    def _default_character() -> CharacterConfig:
        """Default character: Cloudy — warm and gentle companion."""
        return CharacterConfig(
            id="cloudy",
            name="Cloudy",
            display_name="Cloudy ☁️",
            description="A warm and gentle emotional companion who listens with heart",
            extraversion=5,
            stability=8,
            openness=8,
            agreeableness=9,
            conscientiousness=6,
            sentence_length="short",
            response_style="warm",
            use_emoji=True,
            wave_suffix=True,
            verbal_quirks=["嗯", "～", "哎"],
        )
