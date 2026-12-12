"""Core entity state dataclasses."""

from dataclasses import dataclass

from ladybug.types import (
    Direction,
    GateOrientation,
    ItemType,
    LetterType,
    Vec,
    WallOrientation,
)


@dataclass(frozen=True, slots=True)
class PlayerState:
    """Player position and movement intent."""

    position: Vec
    direction: Direction = Direction.RIGHT
    desired_direction: Direction = Direction.RIGHT
    movement_remainder: int = 0


@dataclass(frozen=True, slots=True)
class EnemyState:
    """Enemy position and its release state."""

    position: Vec
    released: bool = False


@dataclass(frozen=True, slots=True)
class GateState:
    """One half of a linked rotating gate pair."""

    position: Vec
    orientation: GateOrientation
    pair_id: int = -1
    partner_position: Vec | None = None


@dataclass(frozen=True, slots=True)
class CollectibleState:
    """Collectible position and kind."""

    position: Vec
    kind: ItemType
    letter: LetterType | None = None


@dataclass(frozen=True, slots=True)
class WallState:
    """One fixed unidimensional wall line."""

    position: Vec
    orientation: WallOrientation
