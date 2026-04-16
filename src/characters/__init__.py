"""
src/characters/__init__.py — CloudWhisper character library
Each character is a configurable CharacterConfig with distinct personality.
"""

from src.characters.warm_friend import WarmFriendCharacter
from src.characters.tsundere import TsundereCharacter
from src.characters.mentor import MentorCharacter
from src.characters.base import CharacterRegistry

__all__ = [
    "WarmFriendCharacter",
    "TsundereCharacter",
    "MentorCharacter",
    "CharacterRegistry",
]
