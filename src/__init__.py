"""
CloudWhisper · 云心私语
An emotional companion AI framework that provides warm, empathetic conversations.

☁️ A whisper in the clouds — understanding emotions, one conversation at a time.
"""

__version__ = "1.0.0"
__author__ = "CloudWhisper Team"
__description__ = "Emotional Companion AI Framework · 情绪陪伴AI框架"

from src.core.dialogue_engine import DialogueEngine
from src.core.emotion_recognizer import EmotionRecognizer
from src.core.memory_system import MemorySystem
from src.core.proactive_sender import ProactiveSender
from src.models.schemas import ChatMessage, EmotionState, CharacterConfig

__all__ = [
    "DialogueEngine",
    "EmotionRecognizer",
    "MemorySystem",
    "ProactiveSender",
    "ChatMessage",
    "EmotionState",
    "CharacterConfig",
]
