"""Public core types for the Ladybug game."""

from dataclasses import dataclass
from enum import IntEnum


class Direction(IntEnum):
    """Cardinal movement direction."""

    UP = 1
    DOWN = 2
    LEFT = 3
    RIGHT = 4


class Action(IntEnum):
    """Action accepted by the game engine."""

    NOOP = 0
    UP = 1
    DOWN = 2
    LEFT = 3
    RIGHT = 4


@dataclass(frozen=True, slots=True)
class Vec:
    """Integer two-dimensional position or displacement."""

    x: int
    y: int


class ItemType(IntEnum):
    """Collectible item types."""

    DOT = 1
    HEART = 2
    LETTER = 3
    SKULL = 4
    VEGETABLE = 5


class LetterType(IntEnum):
    """Bonus word categories."""

    SPECIAL = 1
    EXTRA = 2


class GateOrientation(IntEnum):
    """Rotating gate bar orientation."""

    HORIZONTAL = 1
    VERTICAL = 2


class GameEvent(IntEnum):
    """Events emitted by the game engine."""

    DOT_EATEN = 1
    HEART_EATEN = 2
    LETTER_EATEN = 3
    GATE_PUSHED = 4
    VEGETABLE_EATEN = 5
    ENEMY_RELEASED = 6
    ENEMIES_FROZEN = 7
    PLAYER_DIED = 8
    EXTRA_LIFE = 9
    LEVEL_CLEARED = 10
    GAME_OVER = 11


class WallOrientation(IntEnum):
    """Fixed wall line orientation."""

    HORIZONTAL = 1
    VERTICAL = 2
