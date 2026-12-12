"""Enemy strategies, timed release and movement."""

import random
from collections import deque
from dataclasses import dataclass, replace
from typing import Protocol

from ladybug.config import GameConfig
from ladybug.core.entities import EnemyState
from ladybug.core.maze import Maze
from ladybug.core.movement import (
    REVERSE,
    at_center,
    cell_of,
    direction_delta,
    gate_blocks,
    step_position,
)
from ladybug.core.state import GameState
from ladybug.types import Direction, GameEvent, Vec

Options = list[tuple[Direction, int]]


@dataclass(frozen=True, slots=True)
class TargetContext:
    """What a strategy may look at to pick its target."""

    maze: Maze
    player_cell: Vec
    player_direction: Direction
    config: GameConfig


class EnemyStrategy(Protocol):
    """Pick a target cell, then a direction among the open ones."""

    def target(self, context: TargetContext) -> Vec:
        """Return the cell the enemy heads for while chasing."""

    def choose(
        self, options: Options, rng: random.Random, config: GameConfig
    ) -> Direction:
        """Choose from (direction, distance to target) options."""


def _closest(options: Options, rng: random.Random) -> Direction:
    best = min(distance for _, distance in options)
    return rng.choice([d for d, distance in options if distance == best])


class ChaseStrategy:
    """Head straight for the player."""

    def target(self, context: TargetContext) -> Vec:
        """Return the player cell."""

        return context.player_cell

    def choose(
        self, options: Options, rng: random.Random, config: GameConfig
    ) -> Direction:
        """Take the shortest way."""

        return _closest(options, rng)


class InterceptStrategy(ChaseStrategy):
    """Aim a few cells ahead of the player."""

    def target(self, context: TargetContext) -> Vec:
        """Return a cell ahead of the player, kept inside the maze."""

        delta = direction_delta(context.player_direction)
        ahead = context.config.intercept_lookahead_cells
        x = context.player_cell.x + delta.x * ahead
        y = context.player_cell.y + delta.y * ahead
        return Vec(
            min(max(x, 0), context.maze.width - 1),
            min(max(y, 0), context.maze.height - 1),
        )


class WeightedRandomStrategy(ChaseStrategy):
    """Wander, favouring the directions that get closer to the player."""

    def choose(
        self, options: Options, rng: random.Random, config: GameConfig
    ) -> Direction:
        """Draw a direction with integer weights."""

        best = min(distance for _, distance in options)
        weighted = [
            direction
            for direction, distance in options
            for _ in range(config.random_best_weight if distance == best else 1)
        ]
        return rng.choice(weighted)


STRATEGIES: dict[str, EnemyStrategy] = {
    "chase": ChaseStrategy(),
    "intercept": InterceptStrategy(),
    "random": WeightedRandomStrategy(),
}


def is_patrolling(tick: int, state: GameState) -> bool:
    """Return whether a tick falls in a patrol phase (each cycle starts with one)."""

    cycle = state.params.patrol_ticks + state.params.chase_ticks
    return tick % cycle < state.params.patrol_ticks


def enemy_speed(state: GameState, config: GameConfig) -> int:
    """Return the current enemy speed, raised over time and capped."""

    bonus = (
        state.enemy_tick
        // config.enemy_time_speed_interval_ticks
        * config.enemy_time_speed_bonus
    )
    cap = config.player_speed_subunits_per_tick + config.enemy_player_speed_margin
    return min(cap, state.params.enemy_base_speed + bonus)


def _corner(maze: Maze, index: int) -> Vec:
    """Return the patrol corner of one enemy."""

    return Vec((maze.width - 1) * (index % 2), (maze.height - 1) * (index // 2 % 2))


def open_directions(state: GameState, cell: Vec) -> list[Direction]:
    """Return the directions an enemy may take; gates are never pushed."""

    return [
        direction
        for direction in Direction
        if state.maze.can_move(cell, direction)
        and not gate_blocks(state.gates, cell, direction)
    ]


def _distances(state: GameState, target: Vec) -> dict[Vec, int]:
    """Breadth-first distances to the target through open ways."""

    distances = {target: 0}
    pending = deque((target,))
    while pending:
        current = pending.popleft()
        for direction in open_directions(state, current):
            neighbor = state.maze.neighbor(current, direction)
            if neighbor not in distances:
                distances[neighbor] = distances[current] + 1
                pending.append(neighbor)
    return distances


def _decide(
    state: GameState,
    enemy: EnemyState,
    index: int,
    config: GameConfig,
    rng: random.Random,
) -> EnemyState | None:
    """Choose the way out of a cell center; None when every way is closed."""

    cell = cell_of(enemy.position, config.cell_size)
    strategy = STRATEGIES[config.enemy_strategies[index]]
    if is_patrolling(state.enemy_tick, state):
        target = _corner(state.maze, index)
    else:
        target = strategy.target(
            TargetContext(
                state.maze,
                cell_of(state.player.position, config.cell_size),
                state.player.direction,
                config,
            )
        )

    ways = open_directions(state, cell)
    if not ways:
        return None
    if not enemy.may_reverse:
        # Demi-tour seulement si aucune autre issue n'existe.
        ways = [d for d in ways if d is not REVERSE[enemy.direction]] or ways

    distances = _distances(state, target)
    # Cible hors d'atteinte : distance à vol d'oiseau, pénalisée.
    unreachable = state.maze.width * state.maze.height
    options: Options = []
    for direction in ways:
        neighbor = state.maze.neighbor(cell, direction)
        fallback = (
            unreachable + abs(neighbor.x - target.x) + abs(neighbor.y - target.y)
        )
        options.append((direction, distances.get(neighbor, fallback)))

    return replace(
        enemy,
        direction=strategy.choose(options, rng, config),
        target=target,
        may_reverse=False,
    )


def _advance(
    state: GameState,
    enemy: EnemyState,
    index: int,
    speed: int,
    config: GameConfig,
    rng: random.Random,
) -> EnemyState:
    remainder = enemy.movement_remainder + speed
    while remainder >= config.speed_divisor:
        if at_center(enemy.position, config.cell_size):
            decided = _decide(state, enemy, index, config, rng)
            if decided is None:
                remainder = 0
                break
            enemy = decided
        enemy = replace(enemy, position=step_position(enemy.position, enemy.direction))
        remainder -= config.speed_divisor
    return replace(enemy, movement_remainder=remainder)


def update_enemies(
    state: GameState,
    config: GameConfig,
    rng: random.Random,
) -> tuple[GameState, tuple[GameEvent, ...]]:
    """Release and move the enemies for one tick; frozen timers do not run."""

    if state.freeze_ticks > 0 or not state.maze.in_bounds(state.maze.enemy_box):
        return state, ()

    tick = state.enemy_tick + 1
    state = replace(state, enemy_tick=tick)
    enemies = list(state.enemies)
    events: tuple[GameEvent, ...] = ()

    if tick % state.params.enemy_release_interval_ticks == 0:
        waiting = next((i for i, e in enumerate(enemies) if not e.released), None)
        if waiting is not None:
            enemies[waiting] = replace(enemies[waiting], released=True)
            events = (GameEvent.ENEMY_RELEASED,)

    phase_changed = is_patrolling(tick, state) != is_patrolling(tick - 1, state)
    speed = enemy_speed(state, config)
    for index, enemy in enumerate(enemies):
        if not enemy.released:
            continue
        if phase_changed:
            enemy = replace(enemy, may_reverse=True)
        enemies[index] = _advance(state, enemy, index, speed, config, rng)

    return replace(state, enemies=tuple(enemies)), events
