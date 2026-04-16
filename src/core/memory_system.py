"""
src/core/memory_system.py — Three-layer memory architecture for CloudWhisper
Short-term (Redis/session) → Episodic (DB) → Long-term (Vector store)
"""

import json
import logging
import sqlite3
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

from src.config import get_settings
from src.models.schemas import (
    ChatMessage,
    RelationshipLevel,
    EmotionState,
    MemoryEntry,
)

logger = logging.getLogger(__name__)


class MemorySystem:
    """
    Three-layer memory architecture:

    Layer 1 — Short-term (working memory, session-level)
        Stores the last N messages per user in memory / Redis.
        Updated in real time, cleared when session ends.

    Layer 2 — Episodic memory (medium-term, days)
        Daily/weekly conversation summaries stored in SQLite.
        Retained for N days (configurable).

    Layer 3 — Long-term memory (permanent, semantic)
        Embedding-based retrieval from vector store (Qdrant/Milvus).
        Stores important facts, preferences, relationship milestones.

    When context is needed, all three layers are queried and merged.
    """

    def __init__(self, db_path: str | None = None) -> None:
        self.settings = get_settings()
        self.db_path = db_path or "./cloudwhisper.db"
        self._persist_conn: sqlite3.Connection | None = None
        # DB initialized lazily on first _conn() call

    # ─── Database Init ──────────────────────────────────────────────────────────

    def _conn(self) -> sqlite3.Connection:
        """Get a connection. In-memory DBs need a single persistent connection."""
        if not hasattr(self, "_persist_conn") or self._persist_conn is None:
            if self.db_path == ':memory:':
                # Use a persistent in-memory connection via temp file
                self._persist_conn = sqlite3.connect(
                    'file::memory:?cache=shared', uri=True, check_same_thread=False
                )
                # Initialize the DB immediately so it's ready for all subsequent uses
                self._init_db_conn(self._persist_conn)
            else:
                self._persist_conn = sqlite3.connect(self.db_path, check_same_thread=False)
        return self._persist_conn

    def _init_db_conn(self, conn: sqlite3.Connection) -> None:
        """Initialize DB tables on an existing connection."""
        conn.execute("""
            CREATE TABLE IF NOT EXISTS chat_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id TEXT NOT NULL,
                role TEXT NOT NULL,
                content TEXT NOT NULL,
                emotion TEXT,
                timestamp TEXT NOT NULL,
                day_key TEXT NOT NULL
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS user_profiles (
                user_id TEXT PRIMARY KEY,
                user_name TEXT,
                relationship TEXT DEFAULT 'stranger',
                relationship_updated_at TEXT,
                created_at TEXT,
                total_messages INTEGER DEFAULT 0,
                last_seen TEXT
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS episodic_summaries (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id TEXT NOT NULL,
                day_key TEXT NOT NULL,
                summary TEXT NOT NULL,
                top_emotions TEXT,
                created_at TEXT NOT NULL,
                UNIQUE(user_id, day_key)
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS long_term_memories (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id TEXT NOT NULL,
                content TEXT NOT NULL,
                memory_type TEXT DEFAULT 'fact',
                importance INTEGER DEFAULT 5,
                created_at TEXT NOT NULL
            )
        """)
        conn.execute("CREATE INDEX IF NOT EXISTS idx_history_user ON chat_history(user_id)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_history_day ON chat_history(day_key)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_memories_user ON long_term_memories(user_id)")
        conn.commit()

    def _init_db(self) -> None:
        """Initialize SQLite tables for episodic memory and user profiles."""
        conn = self._conn()
        conn.execute("""
            CREATE TABLE IF NOT EXISTS chat_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id TEXT NOT NULL,
                role TEXT NOT NULL,
                content TEXT NOT NULL,
                emotion TEXT,
                timestamp TEXT NOT NULL,
                day_key TEXT NOT NULL  -- YYYY-MM-DD for daily grouping
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS user_profiles (
                user_id TEXT PRIMARY KEY,
                user_name TEXT,
                relationship TEXT DEFAULT 'stranger',
                relationship_updated_at TEXT,
                created_at TEXT,
                total_messages INTEGER DEFAULT 0,
                last_seen TEXT
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS episodic_summaries (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id TEXT NOT NULL,
                day_key TEXT NOT NULL,
                summary TEXT NOT NULL,
                top_emotions TEXT,
                created_at TEXT NOT NULL,
                UNIQUE(user_id, day_key)
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS long_term_memories (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id TEXT NOT NULL,
                content TEXT NOT NULL,
                memory_type TEXT DEFAULT 'fact',
                importance INTEGER DEFAULT 5,
                created_at TEXT NOT NULL
            )
        """)
        conn.execute("CREATE INDEX IF NOT EXISTS idx_history_user ON chat_history(user_id)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_history_day ON chat_history(day_key)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_memories_user ON long_term_memories(user_id)")
        conn.commit()

    # ─── Short-term Memory ────────────────────────────────────────────────────

    async def add_message(self, user_id: str, message: ChatMessage) -> None:
        """Store a message in short-term and persist to DB."""
        conn = self._conn()
        emotion_json = message.emotion.model_dump_json() if message.emotion else None
        day_key = message.timestamp.strftime("%Y-%m-%d")

        conn.execute(
            "INSERT INTO chat_history (user_id, role, content, emotion, timestamp, day_key) VALUES (?, ?, ?, ?, ?, ?)",
            (user_id, message.role, message.content, emotion_json,
             message.timestamp.isoformat(), day_key),
        )
        conn.execute(
            "UPDATE user_profiles SET total_messages = total_messages + 1, last_seen = ? WHERE user_id = ?",
            (datetime.now().isoformat(), user_id),
        )
        conn.commit()

        # Auto-generate episodic summary at end of day (simplified: every 10 messages)
        count_row = conn.execute(
            "SELECT COUNT(*) FROM chat_history WHERE user_id = ?", (user_id,)
        ).fetchone()
        if count_row and count_row[0] % 10 == 0:
            await self._generate_episodic_summary(user_id)

    async def get_recent_messages(
        self, user_id: str, limit: int = 20
    ) -> list[ChatMessage]:
        """Get recent messages from short-term memory (DB)."""
        conn = self._conn()
        rows = conn.execute(
            "SELECT role, content, emotion, timestamp FROM chat_history WHERE user_id = ? ORDER BY id DESC LIMIT ?",
            (user_id, limit),
        ).fetchall()

        messages: list[ChatMessage] = []
        for role, content, emotion_json, timestamp in reversed(rows):
            emotion: EmotionState | None = None
            if emotion_json:
                try:
                    emotion = EmotionState.model_validate_json(emotion_json)
                except Exception:
                    pass

            messages.append(ChatMessage(
                role=role,  # type: ignore
                content=content,
                emotion=emotion,
                timestamp=datetime.fromisoformat(timestamp),
            ))
        return messages

    # ─── Episodic Memory ──────────────────────────────────────────────────────

    async def _generate_episodic_summary(self, user_id: str, days: int = 1) -> None:
        """Generate a daily episodic summary for a user."""
        cutoff = (datetime.now() - timedelta(days=days)).strftime("%Y-%m-%d")
        conn = self._conn()
        rows = conn.execute(
            "SELECT content, emotion FROM chat_history WHERE user_id = ? AND day_key >= ? ORDER BY id ASC",
            (user_id, cutoff),
        ).fetchall()

        if not rows:
            return

        # Simple extractive-ish summary: first + last + emotion summary
        user_msgs = [r[0] for r in rows if r[1] is None or '"user"' in r[1] or 'role":"user' in (r[1] or "")]
        emotions = [r[0] for r in rows if r[1]]
        day_key = datetime.now().strftime("%Y-%m-%d")

        summary_text = (
            f"Day summary ({day_key}): {len(rows)} messages exchanged. "
            f"User shared about: {'; '.join(user_msgs[:3]) if user_msgs else 'general conversation'}"
        )

        conn2 = self._conn()
        conn2.execute(
            "INSERT OR REPLACE INTO episodic_summaries (user_id, day_key, summary, created_at) VALUES (?, ?, ?, ?)",
            (user_id, day_key, summary_text, datetime.now().isoformat()),
        )
        conn2.commit()
        conn2.close()
        logger.info(f"Generated episodic summary for {user_id} on {day_key}")

    async def get_episodic_context(self, user_id: str, days: int = 7) -> str:
        """Get episodic summaries for the past N days."""
        cutoff = (datetime.now() - timedelta(days=days)).strftime("%Y-%m-%d")
        conn = self._conn()
        rows = conn.execute(
            "SELECT day_key, summary FROM episodic_summaries WHERE user_id = ? AND day_key >= ? ORDER BY day_key DESC",
            (user_id, cutoff),
        ).fetchall()

        if not rows:
            return ""
        lines = [f"[{day}] {summary}" for day, summary in rows]
        return "\n".join(lines[-5:])  # Last 5 summaries

    # ─── Long-term Memory ─────────────────────────────────────────────────────

    async def store_long_term_memory(
        self,
        user_id: str,
        content: str,
        memory_type: str = "fact",
        importance: int = 5,
    ) -> None:
        """Store an important fact or preference in long-term memory."""
        conn = self._conn()
        conn.execute(
            "INSERT INTO long_term_memories (user_id, content, memory_type, importance, created_at) VALUES (?, ?, ?, ?, ?)",
            (user_id, content, memory_type, importance, datetime.now().isoformat()),
        )
        conn.commit()

    async def retrieve_long_term_memory(
        self, user_id: str, query: str, top_k: int = 5
    ) -> list[str]:
        """
        Retrieve relevant long-term memories for a user.
        In production, this would use embedding similarity search.
        Currently uses keyword matching as a fallback.
        """
        conn = self._conn()
        rows = conn.execute(
            "SELECT content FROM long_term_memories WHERE user_id = ? ORDER BY importance DESC, created_at DESC LIMIT ?",
            (user_id, top_k),
        ).fetchall()

        memories = [r[0] for r in rows]
        # Simple keyword filter: only keep if query shares words with memory
        query_words = set(query.lower().split())
        filtered = [m for m in memories if any(w in m.lower() for w in query_words if len(w) > 2)]
        return filtered or memories[:3]

    # ─── Context Building ────────────────────────────────────────────────────

    async def get_context(self, user_id: str, current_message: str, limit: int = 5) -> str:
        """
        Merge short-term + episodic + long-term into a single context string.
        This is injected into the system prompt for each conversation turn.
        """
        parts: list[str] = []

        # Long-term: important facts about the user
        long_term = await self.retrieve_long_term_memory(user_id, current_message, top_k=3)
        if long_term:
            parts.append(f"Important facts about you: {'; '.join(long_term)}")

        # Episodic: recent conversation themes
        episodic = await self.get_episodic_context(user_id, days=7)
        if episodic:
            parts.append(f"Recent conversation history:\n{episodic}")

        return "\n".join(parts) if parts else "No specific memories yet — let's get to know each other~"

    # ─── User Profile & Relationship ──────────────────────────────────────────

    async def get_relationship(self, user_id: str) -> RelationshipLevel:
        """Get the current relationship level for a user."""
        conn = self._conn()
        row = conn.execute(
            "SELECT relationship FROM user_profiles WHERE user_id = ?", (user_id,)
        ).fetchone()
        if row:
            return RelationshipLevel(row[0])
        return RelationshipLevel.STRANGER

    async def advance_relationship(self, user_id: str) -> RelationshipLevel:
        """Advance a user's relationship level by one stage."""
        conn = self._conn()
        row = conn.execute(
            "SELECT relationship FROM user_profiles WHERE user_id = ?", (user_id,)
        ).fetchone()

        if row:
            current = RelationshipLevel(row[0])
            next_level = current.next()
            conn.execute(
                "UPDATE user_profiles SET relationship = ?, relationship_updated_at = ? WHERE user_id = ?",
                (next_level.value, datetime.now().isoformat(), user_id),
            )
        else:
            next_level = RelationshipLevel.ACQUAINTANCE
            conn.execute(
                "INSERT INTO user_profiles (user_id, relationship, relationship_updated_at, created_at) VALUES (?, ?, ?, ?)",
                (user_id, next_level.value, datetime.now().isoformat(), datetime.now().isoformat()),
            )
        conn.commit()
        logger.info(f"User {user_id} advanced to {next_level.value}")
        return next_level

    async def ensure_user(self, user_id: str, user_name: str | None = None) -> None:
        """Ensure a user profile exists in the database."""
        conn = self._conn()
        conn.execute(
            "INSERT OR IGNORE INTO user_profiles (user_id, user_name, created_at) VALUES (?, ?, ?)",
            (user_id, user_name, datetime.now().isoformat()),
        )
        conn.commit()

    async def update_user_emotion(
        self, user_id: str, emotion: EmotionState, message: str
    ) -> None:
        """
        Track emotional patterns. When strong emotions are detected,
        store them as important long-term memories.
        """
        if emotion.intensity >= 4:
            await self.store_long_term_memory(
                user_id,
                f"User expressed {emotion.emotion.value} emotion (intensity {emotion.intensity}/5): {message[:100]}",
                memory_type="emotional_event",
                importance=emotion.intensity,
            )

    # ─── Persistence ─────────────────────────────────────────────────────────

    def export_memories(self, user_id: str) -> dict[str, Any]:
        """Export all memories for a user (for data portability)."""
        conn = self._conn()
        profile = conn.execute(
            "SELECT * FROM user_profiles WHERE user_id = ?", (user_id,)
        ).fetchone()
        history = conn.execute(
            "SELECT * FROM chat_history WHERE user_id = ? ORDER BY id DESC LIMIT 1000", (user_id,)
        ).fetchall()
        summaries = conn.execute(
            "SELECT * FROM episodic_summaries WHERE user_id = ? ORDER BY day_key DESC", (user_id,)
        ).fetchall()
        long_term = conn.execute(
            "SELECT * FROM long_term_memories WHERE user_id = ?", (user_id,)
        ).fetchall()
        return {"profile": profile, "history": history, "summaries": summaries, "long_term": long_term}
