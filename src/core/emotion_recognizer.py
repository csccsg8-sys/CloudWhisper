"""
src/core/emotion_recognizer.py — EmotionRecognizer (alias/wrapper)
Keeps the old name for backwards compatibility while delegating to EmotionDetector.
"""

from src.models.emotion import EmotionDetector

# Alias for backwards compatibility — EmotionRecognizer = EmotionDetector
EmotionRecognizer = EmotionDetector

__all__ = ["EmotionRecognizer"]
