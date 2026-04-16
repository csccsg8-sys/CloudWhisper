"""
src/characters/base.py — Base character and registry for CloudWhisper
Provides a registry to load/manage multiple character personas.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Literal

from src.models.schemas import CharacterConfig

if TYPE_CHECKING:
    from src.core.dialogue_engine import DialogueEngine


@dataclass
class CharacterRegistry:
    """
    Registry for managing multiple character personas.
    Call `.get(id)` to load a character, or `.list()` to see all available.
    """

    characters: dict[str, CharacterConfig] = field(default_factory=dict)

    def __post_init__(self) -> None:
        # Register built-in characters
        from src.characters.warm_friend import WarmFriendCharacter
        from src.characters.tsundere import TsundereCharacter
        from src.characters.mentor import MentorCharacter

        self.register(WarmFriendCharacter())
        self.register(TsundereCharacter())
        self.register(MentorCharacter())

    def register(self, config: CharacterConfig) -> None:
        """Register a new character."""
        self.characters[config.id] = config

    def get(self, character_id: str) -> CharacterConfig:
        """Get a character by ID. Raises KeyError if not found."""
        if character_id not in self.characters:
            available = ", ".join(self.characters.keys())
            raise KeyError(
                f"Character '{character_id}' not found. Available: {available}"
            )
        return self.characters[character_id]

    def list(self) -> list[CharacterConfig]:
        """List all available characters."""
        return list(self.characters.values())

    def create_engine(
        self, character_id: str = "cloudy"
    ) -> "DialogueEngine":
        """Factory: create a DialogueEngine with the specified character."""
        from src.core.dialogue_engine import DialogueEngine

        config = self.get(character_id)
        return DialogueEngine(character=config)
