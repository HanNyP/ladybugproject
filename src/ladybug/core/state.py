"""Initial game state construction."""

from dataclasses import dataclass

from ladybug.config import GameConfig, LevelParams
from ladybug.core.entities import (
    CollectibleState,
    EnemyState,
    GateState,
    PlayerState,
)
from ladybug.core.maze import Maze
from ladybug.types import ItemType, Vec


def cell_center(cell: Vec, cell_size: int) -> Vec:
    """Return the sub-unit position of a cell center."""

    half = cell_size // 2
    return Vec(cell.x * cell_size + half, cell.y * cell_size + half)


def home_enemies(maze: Maze, config: GameConfig) -> tuple[EnemyState, ...]:
    """Return every enemy waiting in the box."""

    home = cell_center(maze.enemy_box, config.cell_size)
    return tuple(EnemyState(home) for _ in config.enemy_strategies)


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
    best_score: int = 0
    special_letters: frozenset[str] = frozenset()
    extra_letters: frozenset[str] = frozenset()
    level_tick: int = 0
    death_ticks: int = 0
    freeze_ticks: int = 0
    vegetable_spawned: bool = False
    game_over: bool = False
    params: LevelParams = LevelParams()
    enemy_tick: int = 0
    rng_state: tuple[object, ...] | None = None

    @classmethod
    def from_maze(
        cls,
        maze: Maze,
        config: GameConfig | None = None,
        level: int = 1,
    ) -> "GameState":
        """Build the starting state of one level for a loaded maze."""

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

        cycle = game_config.letter_cycle
        first_letter = (level - 1) * len(maze.letters)
        collectibles.extend(
            CollectibleState(
                position, ItemType.LETTER, cycle[(first_letter + index) % len(cycle)]
            )
            for index, position in enumerate(maze.letters)
        )

        enemies = home_enemies(maze, game_config)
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
                cell_center(maze.player_start, game_config.cell_size)
            ),
            enemies=enemies,
            collectibles=tuple(collectibles),
            gates=gates,
            lives=game_config.initial_lives,
            level=level,
            params=game_config.level_params[
                min(level, len(game_config.level_params)) - 1
            ],
            cell_size=game_config.cell_size,
        )
