"""Initial game state construction."""

from dataclasses import dataclass

from ladybug.config import GameConfig
from ladybug.core.entities import (
    CollectibleState,
    EnemyState,
    GateState,
    PlayerState,
)
from ladybug.core.maze import Maze
from ladybug.types import ItemType, LetterType, Vec


@dataclass(frozen=True, slots=True)
class GameState:
    """Complete immutable snapshot of a game state."""

    maze: Maze
    player: PlayerState
    enemies: tuple[EnemyState, ...]
    collectibles: tuple[CollectibleState, ...]
    gates: tuple[GateState, ...]
    score: int = 0
    lives: int = 3
    level: int = 1
    multiplier_index: int = 0
    tick: int = 0
    cell_size: int = 16

    @classmethod
    def from_maze(cls, maze: Maze, config: GameConfig | None = None) -> "GameState":
        """Build the initial state for a loaded maze."""

        game_config = config if config is not None else GameConfig()
        collectibles: list[CollectibleState] = []

        collectibles.extend(
            CollectibleState(position, ItemType.DOT) for position in maze.dots
        )
        collectibles.extend(
            CollectibleState(position, ItemType.HEART) for position in maze.hearts
        )
        collectibles.extend(
            CollectibleState(position, ItemType.SKULL) for position in maze.skulls
        )

        letters = (
            LetterType.SPECIAL,
            LetterType.EXTRA,
        )
        collectibles.extend(
            CollectibleState(position, ItemType.LETTER, letters[index % 2])
            for index, position in enumerate(maze.letters)
        )

        # Un niveau sans « V » n'a pas de légume (pas de position hors grille).
        if maze.in_bounds(maze.vegetable_position):
            collectibles.append(
                CollectibleState(maze.vegetable_position, ItemType.VEGETABLE)
            )

        enemies = tuple(
            EnemyState(maze.enemy_box)
            for _ in range(4)
        )
        gate_states: list[GateState] = []
        gate_pair_by_position: dict[Vec, tuple[int, Vec]] = {}
        for pair_id, pair in enumerate(maze.gate_pairs):
            gate_pair_by_position[pair.first] = (pair_id, pair.second)
            gate_pair_by_position[pair.second] = (pair_id, pair.first)

        for position, orientation in maze.gates:
            lookup = gate_pair_by_position.get(position)
            if lookup is None:
                gate_states.append(GateState(position, orientation))
            else:
                pair_id, partner = lookup
                gate_states.append(
                    GateState(position, orientation, pair_id, partner)
                )
        gate_states.extend(
            GateState(position, orientation, on_post=True)
            for position, orientation in maze.post_gates
        )
        gates = tuple(gate_states)

        return cls(
            maze=maze,
            player=PlayerState(
                Vec(
                    maze.player_start.x * game_config.cell_size
                    + game_config.cell_size // 2,
                    maze.player_start.y * game_config.cell_size
                    + game_config.cell_size // 2,
                )
            ),
            enemies=enemies,
            collectibles=tuple(collectibles),
            gates=gates,
            lives=game_config.initial_lives,
            cell_size=game_config.cell_size,
        )
