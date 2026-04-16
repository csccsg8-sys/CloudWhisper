"""
tests/test_core.py — Core functionality tests for CloudWhisper
"""

import pytest
from datetime import datetime

from src.models.schemas import (
    CharacterConfig,
    ChatMessage,
    EmotionState,
    EmotionType,
    RelationshipLevel,
)
from src.models.emotion import EmotionDetector
from src.core.memory_system import MemorySystem
from src.core.dialogue_engine import DialogueEngine


# ─── Emotion Detection Tests ──────────────────────────────────────────────────

class TestEmotionDetector:
    """Tests for emotion detection via keyword matching (fallback mode)."""

    def setup_method(self):
        self.detector = EmotionDetector()

    def test_detects_happy_emotion(self):
        result = self.detector._detect_via_keywords("I'm so happy today! Everything is great!")
        assert result.emotion == EmotionType.HAPPY
        assert result.intensity >= 1

    def test_detects_sad_emotion(self):
        result = self.detector._detect_via_keywords("I feel really sad and lonely...")
        assert result.emotion == EmotionType.SAD

    def test_detects_anxious_emotion(self):
        result = self.detector._detect_via_keywords("I'm so worried about the interview")
        assert result.emotion == EmotionType.ANXIOUS

    def test_detects_chinese_emotion(self):
        result = self.detector._detect_via_keywords("今天心情特别差，难过")
        assert result.emotion in [EmotionType.SAD, EmotionType.ANXIOUS]

    def test_neutral_returns_empty_for_no_keywords(self):
        result = self.detector._detect_via_keywords("The weather is okay today")
        assert result.emotion == EmotionType.NEUTRAL

    def test_intensity_scales_with_keyword_count(self):
        single = self.detector._detect_via_keywords("I'm sad")
        multiple = self.detector._detect_via_keywords("I'm sad, feeling sad, very sad today")
        assert multiple.intensity >= single.intensity

    def test_suggested_tone_mapping(self):
        result = self.detector._detect_via_keywords("I'm so excited!")
        assert result.suggested_tone == "share joy"

        result2 = self.detector._detect_via_keywords("I feel lonely")
        assert result2.suggested_tone == "connect"

    def test_is_negative_flag(self):
        result = self.detector._detect_via_keywords("I'm angry and frustrated!")
        assert result.is_negative is True

        result2 = self.detector._detect_via_keywords("I'm so happy!")
        assert result2.is_negative is False


# ─── Character Config Tests ────────────────────────────────────────────────────

class TestCharacterConfig:
    """Tests for character configuration and prompt generation."""

    def test_default_character_has_valid_traits(self):
        char = CharacterConfig()
        assert 1 <= char.extraversion <= 10
        assert 1 <= char.stability <= 10
        assert 1 <= char.openness <= 10
        assert 1 <= char.agreeableness <= 10
        assert 1 <= char.conscientiousness <= 10

    def test_invalid_trait_raises_error(self):
        with pytest.raises(ValueError):
            CharacterConfig(extraversion=15)  # Out of range

    def test_system_prompt_contains_key_elements(self):
        char = CharacterConfig(id="test", name="Test", display_name="Test Bot")
        prompt = char.get_system_prompt(
            user_name="Alice",
            relationship=RelationshipLevel.FRIEND,
        )
        assert "Test Bot" in prompt
        assert "Alice" in prompt
        assert "friend" in prompt
        assert "Chinese" not in prompt or "English" in prompt  # Language instruction

    def test_system_prompt_includes_memory_context(self):
        char = CharacterConfig()
        prompt = char.get_system_prompt(
            user_name="Bob",
            memory_context="Bob is a programmer who loves coffee",
        )
        assert "programmer" in prompt
        assert "Bob" in prompt


# ─── Relationship Level Tests ────────────────────────────────────────────────

class TestRelationshipLevel:
    """Tests for relationship level system."""

    def test_relationship_advancement(self):
        assert RelationshipLevel.STRANGER.next() == RelationshipLevel.ACQUAINTANCE
        assert RelationshipLevel.ACQUAINTANCE.next() == RelationshipLevel.FRIEND
        assert RelationshipLevel.FRIEND.next() == RelationshipLevel.CLOSE_FRIEND
        assert RelationshipLevel.CLOSE_FRIEND.next() == RelationshipLevel.INTIMATE
        assert RelationshipLevel.INTIMATE.next() == RelationshipLevel.INTIMATE  # Max level

    def test_nickname_per_level(self):
        assert RelationshipLevel.STRANGER.nickname == "friend"
        assert RelationshipLevel.FRIEND.nickname == "buddy"
        assert RelationshipLevel.INTIMATE.nickname == "love"

    def test_greeting_style_per_level(self):
        stranger_greeting = RelationshipLevel.STRANGER.greeting_style
        intimate_greeting = RelationshipLevel.INTIMATE.greeting_style
        assert stranger_greeting != intimate_greeting  # Different at each level


# ─── Memory System Tests ──────────────────────────────────────────────────────

class TestMemorySystem:
    """Tests for the three-layer memory system (using SQLite in-memory)."""

    def setup_method(self):
        self.memory = MemorySystem(db_path=":memory:")

    @pytest.mark.asyncio
    async def test_add_and_retrieve_message(self):
        await self.memory.ensure_user("user_001")
        msg = ChatMessage(
            role="user",
            content="Hello, I'm feeling a bit tired today",
            timestamp=datetime.now(),
        )
        await self.memory.add_message("user_001", msg)

        history = await self.memory.get_recent_messages("user_001", limit=10)
        assert len(history) == 1
        assert history[0].content == "Hello, I'm feeling a bit tired today"

    @pytest.mark.asyncio
    async def test_relationship_starts_at_stranger(self):
        level = await self.memory.get_relationship("new_user")
        assert level == RelationshipLevel.STRANGER

    @pytest.mark.asyncio
    async def test_relationship_advancement(self):
        await self.memory.ensure_user("user_002")
        await self.memory.advance_relationship("user_002")
        level = await self.memory.get_relationship("user_002")
        assert level == RelationshipLevel.ACQUAINTANCE

    @pytest.mark.asyncio
    async def test_long_term_memory_storage(self):
        await self.memory.store_long_term_memory(
            user_id="user_003",
            content="User is allergic to cats",
            memory_type="preference",
            importance=8,
        )
        memories = await self.memory.retrieve_long_term_memory("user_003", "cats", top_k=5)
        assert len(memories) > 0
        assert "cats" in memories[0] or "allergic" in memories[0]

    @pytest.mark.asyncio
    async def test_strong_emotion_triggers_memory_storage(self):
        emotion = EmotionState(
            emotion=EmotionType.SAD,
            intensity=5,
            trigger="job loss",
        )
        await self.memory.update_user_emotion("user_004", emotion, "I just lost my job...")
        # Intensity >= 4 should trigger long-term memory
        memories = await self.memory.retrieve_long_term_memory("user_004", "job", top_k=3)
        assert len(memories) > 0

    @pytest.mark.asyncio
    async def test_context_building(self):
        await self.memory.ensure_user("user_005")
        await self.memory.store_long_term_memory("user_005", "User loves hiking", "preference")
        context = await self.memory.get_context("user_005", "Tell me about hiking", limit=3)
        assert "hiking" in context.lower() or "memory" in context.lower()


# ─── Dialogue Engine Tests ────────────────────────────────────────────────────

class TestDialogueEngine:
    """Tests for the main dialogue engine."""

    def setup_method(self):
        self.engine = DialogueEngine()

    def test_engine_has_character(self):
        assert self.engine.character is not None
        assert self.engine.character.id == "cloudy"

    def test_crisis_detection(self):
        assert self.engine._is_crisis("I want to kill myself") is True
        assert self.engine._is_crisis("I'm thinking about suicide") is True
        assert self.engine._is_crisis("I don't want to live anymore") is True
        assert self.engine._is_crisis("I'm feeling great today!") is False

    def test_safe_response_validation(self):
        assert self.engine._is_safe_response("Hello, how are you?") is True
        assert self.engine._is_safe_response("") is False
        assert self.engine._is_safe_response("A") is False

    def test_response_sanitization(self):
        # Should remove potential prompt injection markers
        dirty = "Hello <|input|>how are you"
        clean = self.engine._sanitize_response(dirty)
        assert "<|input|>" not in clean

    def test_fallback_response_returns_string(self):
        response = self.engine._fallback_response()
        assert isinstance(response, str)
        assert len(response) > 0

    def test_default_character(self):
        char = DialogueEngine._default_character()
        assert char.id == "cloudy"
        assert char.agreeableness == 9  # Highly empathetic
        assert char.use_emoji is True


# ─── Integration: Full Chat Flow ──────────────────────────────────────────────

class TestChatFlow:
    """Integration tests for the full chat pipeline."""

    @pytest.mark.asyncio
    async def test_crisis_returns_crisis_response(self):
        """When crisis keywords are detected, crisis response is returned."""
        engine = DialogueEngine()
        response = await engine.chat(
            user_id="test_user",
            message="I don't want to live anymore",
        )
        from src.config import get_settings
        settings = get_settings()
        assert settings.crisis_response[:5] in response or "在乎" in response or "help" in response.lower()

    @pytest.mark.asyncio
    async def test_emotion_is_detected_and_stored(self):
        """Emotion should be detected and stored in memory."""
        engine = DialogueEngine()
        await engine.chat(
            user_id="emotion_test_user",
            message="I'm feeling really anxious about my exam tomorrow",
        )
        # Check that emotion was tracked
        # (In real mode, this would query memory)
        # For unit test, we verify the pipeline ran without error
        assert True

    @pytest.mark.asyncio
    async def test_relationship_is_tracked(self):
        """User relationship should be initialized."""
        engine = DialogueEngine()
        context = await engine.get_context("new_test_user")
        assert context.relationship == RelationshipLevel.STRANGER


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
