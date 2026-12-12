"""Tests for enemies, death, freeze and game over."""

import random
from dataclasses import replace
from pathlib import Path

import pytest

from helpers import engine_at, released, walk
from ladybug.agents.random_agent import RandomAgent
from ladybug.config import GameConfig, LevelParams
from ladybug.core.enemy_ai import (
    InterceptStrategy,
    TargetContext,
    enemy_speed,
)
from ladybug.core.engine import GameEngine
from ladybug.core.maze import Maze
from ladybug.types import Action, Direction, GameEvent, Vec

LEVELS = Path(__file__).resolve().parents[1] / "data" / "levels"
ROW = "P...E....."
# Ennemi enfermé par un mur en bas et une porte verticale à droite.
CAGE = "E..\n.P.\n---\n_..\n...\n---\n|..\n..."


def fast_release(interval: int = 10) -> GameConfig:
    """Return a configuration with a short release interval."""

    return GameConfig(
        level_params=(LevelParams(enemy_release_interval_ticks=interval),)
    )


def release_ticks(engine: GameEngine, ticks: int) -> list[int]:
    """Return the ticks on which an enemy was released."""

    return [
        engine.state.tick
        for _ in range(ticks)
        if GameEvent.ENEMY_RELEASED in engine.step(Action.NOOP).events
    ]


def test_enemies_are_released_at_exact_intervals() -> None:
    """One enemy leaves the box every interval until none is left."""

    engine = engine_at("E..\n...\n..P\n---\n_|.\n...\n...", fast_release())

    assert release_ticks(engine, 60) == [10, 20, 30, 40]


def test_release_interval_is_shorter_at_higher_levels() -> None:
    """Level 2 releases every 288 ticks."""

    engine = engine_at("P.E")
    assert engine.state.params.enemy_release_interval_ticks == 300
    walk(engine, Action.RIGHT)

    assert engine.state.level == 2
    assert engine.state.params.enemy_release_interval_ticks == 288


def test_speed_grows_with_time_and_is_capped() -> None:
    """Enemies speed up every 30 seconds, up to the player speed plus one."""

    config = GameConfig()
    speeds = [
        enemy_speed(engine_at(ROW, enemy_tick=tick).state, config)
        for tick in (0, 1800, 3600, 90000)
    ]

    assert speeds == [3, 4, 5, 5]


def test_closed_gate_holds_an_enemy_until_the_player_pushes_it() -> None:
    """Enemies never push gates, but use the way once it opens."""

    engine = engine_at(CAGE, fast_release(1))
    for _ in range(100):
        engine.step(Action.NOOP)
    assert engine.state.enemies[0].position == Vec(8, 8)

    result = engine.step(Action.LEFT)
    for _ in range(10):
        engine.step(Action.NOOP)

    assert GameEvent.GATE_PUSHED in result.events
    assert engine.state.enemies[0].position.x > 8


def test_gate_cannot_turn_through_a_crossing_enemy() -> None:
    """An enemy halfway between two cells of a post keeps the gate still."""

    crossing = replace(released(0, 0), position=Vec(16, 8))
    engine = engine_at(
        "...\n.P.\n---\n...\n...\n---\n|..\n...",
        enemies=(crossing,),
        freeze_ticks=1000,
    )
    gates = engine.state.gates

    result = engine.step(Action.LEFT)

    assert GameEvent.GATE_PUSHED not in result.events
    assert engine.state.gates == gates
    assert engine.state.player.position == Vec(24, 24)


def test_no_u_turn_until_blocked() -> None:
    """A chasing enemy keeps going away from the player up to the dead end."""

    engine = engine_at(
        ROW, enemies=(released(5, 0, Direction.RIGHT),), enemy_tick=300
    )
    directions = []
    for _ in range(120):
        engine.step(Action.NOOP)
        enemy = engine.state.enemies[0]
        directions.append((enemy.position.x, enemy.direction))

    turned = [x for x, direction in directions if direction is Direction.LEFT]
    assert directions[0][1] is Direction.RIGHT
    # Le demi-tour n'arrive qu'au bout du couloir (centre de la case 9).
    assert max(x for x, _ in directions) == 9 * 16 + 8
    assert turned and turned[0] == 9 * 16 + 8 - 1


def test_phase_change_allows_a_u_turn() -> None:
    """The first chase tick lets the enemy turn back to the player."""

    engine = engine_at(
        ROW, enemies=(released(5, 0, Direction.RIGHT),), enemy_tick=299
    )

    for _ in range(2):
        engine.step(Action.NOOP)

    assert engine.state.enemies[0].direction is Direction.LEFT


def test_intercept_aims_ahead_of_the_player() -> None:
    """The target is four cells ahead, kept inside the maze."""

    maze = Maze.from_text(ROW)
    config = GameConfig()
    context = TargetContext(maze, Vec(2, 0), Direction.RIGHT, config)
    edge = TargetContext(maze, Vec(8, 0), Direction.RIGHT, config)

    assert InterceptStrategy().target(context) == Vec(6, 0)
    assert InterceptStrategy().target(edge) == Vec(9, 0)


def test_freeze_stops_enemies_then_they_resume() -> None:
    """Frozen enemies and their timer stay still, then move again."""

    engine = engine_at(ROW, enemies=(released(5, 0),), freeze_ticks=300)
    start = engine.state.enemies[0].position

    for _ in range(299):
        engine.step(Action.NOOP)
    assert engine.state.enemies[0].position == start
    assert engine.state.enemy_tick == 0

    for _ in range(3):
        engine.step(Action.NOOP)
    assert engine.state.enemies[0].position != start


def test_frozen_enemy_is_still_deadly() -> None:
    """Touching a frozen enemy costs a life."""

    engine = engine_at(ROW, enemies=(released(1, 0),), freeze_ticks=300)

    events = [e for result in walk(engine, Action.RIGHT) for e in result.events]

    assert GameEvent.PLAYER_DIED in events


def test_death_then_respawn() -> None:
    """Positions and timers reset; collected items stay collected."""

    engine = engine_at(ROW, enemies=(released(2, 0, Direction.LEFT),), enemy_tick=50)
    results = walk(engine, Action.RIGHT) + walk(engine, Action.RIGHT)
    items = engine.state.collectibles

    assert any(GameEvent.PLAYER_DIED in r.events for r in results)
    assert engine.state.lives == 2
    for _ in range(engine.state.death_ticks):
        engine.step(Action.NOOP)

    state = engine.state
    assert state.player.position == Vec(8, 8)
    assert not state.player.moving
    assert not any(enemy.released for enemy in state.enemies)
    assert state.enemy_tick == 0
    assert state.collectibles == items


def test_game_over_after_last_life() -> None:
    """An enemy taking the last life ends the game."""

    engine = engine_at(ROW, enemies=(released(1, 0),), lives=1, freeze_ticks=300)

    results = walk(engine, Action.RIGHT)

    assert results[-1].terminated
    assert GameEvent.GAME_OVER in results[-1].events


def test_player_keeps_moving_and_buffers_a_turn() -> None:
    """NOOP keeps going; an early turn request is applied at the opening."""

    engine = engine_at("P...\n##.#")

    engine.step(Action.RIGHT)
    engine.step(Action.DOWN)
    for _ in range(46):
        engine.step(Action.NOOP)

    assert engine.state.player.position == Vec(40, 24)


def play(seed: int, ticks: int, level: str) -> tuple[GameEngine, list[object]]:
    """Play with a random agent, restarting after each game over."""

    engine = GameEngine(seed=seed, level_path=LEVELS / level)
    agent = RandomAgent(seed)
    observation = engine.reset()
    trace: list[object] = []
    for _ in range(ticks):
        result = engine.step(agent.act(observation))
        # La grille d'observation évite de copier tout l'état à chaque tick.
        trace.append((result.observation.grid.tobytes(), result.events))
        observation = engine.reset() if result.terminated else result.observation
    return engine, trace


def test_determinism_over_5000_ticks() -> None:
    """The same seed and actions give the same game."""

    first, first_trace = play(7, 5000, "level_02.txt")
    second, second_trace = play(7, 5000, "level_02.txt")

    assert first_trace == second_trace
    assert first.snapshot() == second.snapshot()


def test_restore_replays_the_same_random_choices() -> None:
    """A snapshot brings the random generator back too."""

    engine = engine_at(
        "P....\n.....\n....E", fast_release(1), seed=3
    )
    saved = engine.snapshot()
    actions = [random.Random(1).choice(list(Action)) for _ in range(200)]

    def run() -> list[object]:
        engine.restore(saved)
        return [(engine.step(a).events, engine.state.enemies) for a in actions]

    assert run() == run()


@pytest.mark.parametrize("level", ["level_01.txt", "level_02.txt"])
def test_smoke_10000_ticks_with_random_agent(level: str) -> None:
    """Long random play raises nothing and exercises enemies and deaths."""

    _, trace = play(11, 10000, level)

    events = {event for entry in trace for event in entry[1]}  # type: ignore[index]
    assert GameEvent.ENEMY_RELEASED in events
    assert GameEvent.PLAYER_DIED in events
