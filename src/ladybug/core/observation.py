"""Numpy observations derived from immutable game state."""

from dataclasses import dataclass

import numpy as np
from numpy.typing import NDArray

from ladybug.core.state import GameState
from ladybug.types import GateOrientation, ItemType

FloatVector = NDArray[np.float32]
BoolVector = NDArray[np.bool_]
UintGrid = NDArray[np.uint8]


@dataclass(frozen=True, slots=True)
class Observation:
    """Headless observation exposed to scripts and agents."""

    grid: UintGrid
    features: FloatVector
    legal_mask: BoolVector
    tick: int


def make_observation(  # noqa: C901
    state: GameState,
    legal_mask: BoolVector,
) -> Observation:
    """Convert a game state into a numpy observation."""

    height = state.maze.height
    width = state.maze.width
    grid = np.zeros((10, height, width), dtype=np.uint8)

    for y, row in enumerate(state.maze.grid):
        for x, character in enumerate(row):
            if character == "#":
                grid[0, y, x] = 1

    for collectible in state.collectibles:
        x = collectible.position.x
        y = collectible.position.y
        if collectible.kind is ItemType.DOT:
            grid[1, y, x] = 1
        elif collectible.kind is ItemType.HEART:
            grid[2, y, x] = 1
        elif collectible.kind is ItemType.LETTER:
            grid[3, y, x] = 1
        elif collectible.kind is ItemType.SKULL:
            grid[4, y, x] = 1
        elif collectible.kind is ItemType.VEGETABLE:
            grid[9, y, x] = 1

    for gate in state.gates:
        channel = 5 if gate.orientation is GateOrientation.HORIZONTAL else 6
        grid[channel, gate.position.y, gate.position.x] = 1

    player_x = state.player.position.x // state.cell_size
    player_y = state.player.position.y // state.cell_size
    grid[7, player_y, player_x] = 1

    for enemy in state.enemies:
        enemy_x = enemy.position.x
        enemy_y = enemy.position.y
        if enemy_x >= width or enemy_y >= height:
            enemy_x = enemy_x // state.cell_size
            enemy_y = enemy_y // state.cell_size
        grid[8, enemy_y, enemy_x] = 1

    features = np.asarray(
        (
            state.score,
            state.lives,
            state.level,
            state.multiplier_index,
            state.player.direction,
            state.tick,
            0.0,
            0.0,
            0.0,
            0.0,
        ),
        dtype=np.float32,
    )
    return Observation(grid, features, legal_mask, state.tick)
