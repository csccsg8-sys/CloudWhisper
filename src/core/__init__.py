"""
src/core/__init__.py — CloudWhisper core modules
"""

from src.core.dialogue_engine import DialogueEngine
from src.core.emotion_recognizer import EmotionRecognizer
from src.core.memory_system import MemorySystem
from src.core.proactive_sender import ProactiveSender

__all__ = [
    "DialogueEngine",
    "EmotionRecognizer",
    "MemorySystem",
    "ProactiveSender",
]
