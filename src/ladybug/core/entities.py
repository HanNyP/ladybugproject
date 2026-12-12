"""Core entity state dataclasses."""

from dataclasses import dataclass

from ladybug.types import (
    Direction,
    GateOrientation,
    ItemType,
    Vec,
)


@dataclass(frozen=True, slots=True)
class PlayerState:
    """Player position and movement intent."""

    position: Vec
    direction: Direction = Direction.RIGHT
    desired_direction: Direction = Direction.RIGHT
    movement_remainder: int = 0
    moving: bool = False


@dataclass(frozen=True, slots=True)
class EnemyState:
    """Enemy position and its release state."""

    position: Vec
    released: bool = False
    direction: Direction = Direction.UP
    movement_remainder: int = 0
    target: Vec | None = None
    may_reverse: bool = False


@dataclass(frozen=True, slots=True)
class GateState:
    """One half of a linked rotating gate pair."""

    position: Vec
    orientation: GateOrientation
    pair_id: int = -1
    partner_position: Vec | None = None
    on_post: bool = False


@dataclass(frozen=True, slots=True)
class CollectibleState:
    """Collectible position and kind."""

    position: Vec
    kind: ItemType
    letter: str | None = None
