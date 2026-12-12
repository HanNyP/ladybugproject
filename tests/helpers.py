"""Build an engine in a precise state, without playing hundreds of ticks."""

from dataclasses import replace
from typing import Any

from ladybug.config import GameConfig
from ladybug.core.engine import GameEngine
from ladybug.core.maze import Maze
from ladybug.core.state import GameState

# Couloir d'une rangée : le joueur est à gauche, la case testée juste à droite.
CORRIDOR = "P...."


def engine_at(
    level: str = CORRIDOR,
    config: GameConfig | None = None,
    **overrides: Any,
) -> GameEngine:
    """Return an engine on an inline level with chosen state fields."""

    engine = GameEngine(config)
    maze = Maze.from_text(level, "test_level.txt")
    state = GameState.from_maze(maze, engine.config, overrides.pop("level_number", 1))
    engine.restore(replace(state, **overrides))
    return engine
