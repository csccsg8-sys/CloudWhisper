"""
src/core/proactive_sender.py — Proactive messaging engine for CloudWhisper
Sends caring messages without waiting for the user to initiate.
"""

import asyncio
import logging
import random
from datetime import datetime, time
from typing import TYPE_CHECKING

from src.config import get_settings

if TYPE_CHECKING:
    from src.core.dialogue_engine import DialogueEngine

logger = logging.getLogger(__name__)


class ProactiveSender:
    """
    Proactive caring engine — sends messages to users based on rules,
    not just responding to incoming messages.

    Three trigger types:
    1. Time-based: morning greeting, evening wind-down
    2. Absence-based: user hasn't messaged in N hours
    3. Event-based: user expressed strong emotion (followed up later)
    """

    # ─── Pre-written caring messages (expandable) ─────────────────────────────

    CARING_MESSAGES: dict[str, list[str]] = {
        "morning": [
            "Good morning~ Did you sleep well? 🌤️",
            "Morning! Hope your day starts with a smile ☀️",
            "Hi! A new day, a fresh start — wishing you something good today~",
            "早安！今天也要元气满满呀 ☀️",
        ],
        "evening": [
            "Evening~ Don't stay up too late, okay? 🌙",
            "Hey, time to wind down! How was your day? 🌙",
            "Good night, sleep well~ You did great today 💤",
            "晚安！早点休息，明天又是新的一天 🌙",
        ],
        "miss_you": [
            "Hey, haven't heard from you in a while… everything okay? 🤗",
            "It's been quiet — I was just thinking about you~",
            "You haven't checked in today. Just know I'm here whenever you want to talk 💭",
            "嘿，最近怎么样？随时来找我呀～",
        ],
        "encourage": [
            "You've got this! I believe in you 💪",
            "Whatever you're going through, I'm right here with you~",
            "No rush, take your time. But also — you matter 🌟",
            "记得喝水、记得休息、记得你很棒 🌿",
        ],
        "celebrate": [
            "Wow, that's amazing news! I'm so happy for you! 🎉",
            "Yay! Your excitement makes me happy too~ 🎊",
            "太好了！为你开心！✨",
        ],
        "comfort": [
            "I'm here for you. Take all the time you need 🤍",
            "It sounds really tough… I'm listening, always~",
            "You don't have to be strong right now. I've got you 🤗",
            "我懂，真的不容易。你已经很努力了 💙",
        ],
    }

    def __init__(self, dialogue_engine: "DialogueEngine | None" = None) -> None:
        self.settings = get_settings()
        self.engine = dialogue_engine
        self._sent_today: dict[str, int] = {}  # user_id -> count
        self._last_sent: dict[str, datetime] = {}  # user_id -> last sent time
        self._running = False

    # ─── Push Decision Logic ──────────────────────────────────────────────────

    def should_push(self, user_id: str, trigger: str = "miss_you") -> bool:
        """Decide whether to send a proactive message to this user."""
        if not self.settings.proactive_enabled:
            return False

        # Check active hours (e.g., only 8 AM – 11 PM)
        now = datetime.now()
        current_hour = now.hour
        if not (
            self.settings.proactive_active_hours_start
            <= current_hour
            <= self.settings.proactive_active_hours_end
        ):
            return False

        # Check daily frequency limit
        today_key = now.strftime("%Y-%m-%d")
        sent_count = self._sent_today.get(f"{user_id}:{today_key}", 0)
        if sent_count >= self.settings.proactive_max_per_day:
            return False

        # Cooldown: don't send twice within 2 hours
        last = self._last_sent.get(user_id)
        if last and (now - last).total_seconds() < 7200:
            return False

        return True

    def record_push(self, user_id: str) -> None:
        """Record that we sent a message to this user."""
        now = datetime.now()
        today_key = now.strftime("%Y-%m-%d")
        key = f"{user_id}:{today_key}"
        self._sent_today[key] = self._sent_today.get(key, 0) + 1
        self._last_sent[user_id] = now

    # ─── Message Selection ────────────────────────────────────────────────────

    def select_message(
        self,
        trigger: str,
        user_language: str = "en",
        relationship: str = "friend",
    ) -> str:
        """
        Select the most appropriate proactive message.
        Falls back to 'miss_you' if trigger not found.
        """
        pool = self.CARING_MESSAGES.get(trigger, self.CARING_MESSAGES["miss_you"])

        # Filter by language preference
        if user_language == "zh":
            zh_messages = [m for m in pool if any(c >= '\u4e00' and c <= '\u9fff' for c in m)]
            pool = zh_messages if zh_messages else pool

        return random.choice(pool)

    # ─── Send a Proactive Message ─────────────────────────────────────────────

    async def send_proactive(
        self,
        user_id: str,
        trigger: str = "miss_you",
        user_language: str = "en",
        relationship: str = "friend",
    ) -> str | None:
        """Send a proactive caring message to a user. Returns the message text."""
        if not self.should_push(user_id, trigger):
            logger.debug(f"Skipping proactive push for {user_id} ({trigger})")
            return None

        if not self.engine:
            logger.warning("No dialogue engine set — cannot send proactive message")
            return None

        message_text = self.select_message(trigger, user_language, relationship)

        try:
            # Store the proactive message in memory so it appears in conversation context
            from src.models.schemas import ChatMessage
            await self.engine.memory.add_message(
                user_id,
                ChatMessage(
                    role="assistant",
                    content=f"[Proactive] {message_text}",
                    timestamp=datetime.now(),
                ),
            )
            self.record_push(user_id)
            logger.info(f"Proactive message sent to {user_id}: {trigger}")
            return message_text

        except Exception as e:
            logger.error(f"Failed to send proactive message to {user_id}: {e}")
            return None

    # ─── Background Scheduler ─────────────────────────────────────────────────

    async def start_scheduler(self, user_ids: list[str]) -> None:
        """
        Background scheduler that periodically checks all users
        and sends proactive messages based on configured rules.
        In production, this would query the database for active users.
        """
        self._running = True
        logger.info(f"Proactive scheduler started for {len(user_ids)} users")

        while self._running:
            now = datetime.now()
            current_hour = now.hour

            for user_id in user_ids:
                try:
                    # Morning check (around 8-9 AM)
                    if current_hour == 8:
                        await self.send_proactive(user_id, "morning")

                    # Evening check (around 21-22 PM)
                    elif current_hour == 21:
                        await self.send_proactive(user_id, "evening")

                    # Random mid-day encouragement
                    elif current_hour in [12, 14, 17]:
                        if random.random() < 0.3:  # 30% chance per hour
                            await self.send_proactive(user_id, "encourage")

                except Exception as e:
                    logger.error(f"Scheduler error for {user_id}: {e}")

            # Sleep for 1 hour before next check
            await asyncio.sleep(3600)

    def stop_scheduler(self) -> None:
        """Stop the background scheduler."""
        self._running = False
        logger.info("Proactive scheduler stopped")
