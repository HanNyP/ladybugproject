"""Build an engine in a precise state, without playing hundreds of ticks."""

from dataclasses import replace
from typing import Any

from ladybug.config import GameConfig
from ladybug.core.engine import GameEngine, StepResult
from ladybug.core.entities import EnemyState
from ladybug.core.maze import Maze
from ladybug.core.state import GameState, cell_center
from ladybug.types import Action, Direction, GameEvent, Vec

# Couloir d'une rangée : le joueur est à gauche, la case testée juste à droite.
CORRIDOR = "P...."


def engine_at(
    level: str = CORRIDOR,
    config: GameConfig | None = None,
    seed: int = 0,
    **overrides: Any,
) -> GameEngine:
    """Return an engine on an inline level with chosen state fields."""

    engine = GameEngine(config, seed=seed)
    maze = Maze.from_text(level, "test_level.txt")
    state = GameState.from_maze(maze, engine.config, overrides.pop("level_number", 1))
    engine.restore(replace(state, **overrides))
    return engine


def released(
    x: int,
    y: int,
    direction: Direction = Direction.RIGHT,
) -> EnemyState:
    """Return a released enemy standing on a cell center."""

    return EnemyState(cell_center(Vec(x, y), 16), True, direction)


def walk(engine: GameEngine, action: Action) -> tuple[StepResult, ...]:
    """Play the ticks needed to travel one cell, stopping on death or new level."""

    results = []
    for _ in range(engine.config.cell_size):
        results.append(engine.step(action))
        stop = (GameEvent.PLAYER_DIED, GameEvent.LEVEL_CLEARED)
        if any(event in results[-1].events for event in stop):
            break
    return tuple(results)
