"""Tests for fixed-tick player movement and rotating gates."""

from dataclasses import replace

import pygame
import pytest

from ladybug.config import GameConfig
from ladybug.core.engine import GameEngine, StepResult
from ladybug.core.entities import EnemyState
from ladybug.core.maze import Maze
from ladybug.core.movement import move_player
from ladybug.core.state import GameState
from ladybug.types import Action, Direction, GateOrientation, Vec
from ladybug.ui.input import action_from_key


def make_engine(text: str) -> GameEngine:
    """Create an engine with a small inline level."""

    maze = Maze.from_text(text, "inline_test.txt")
    engine = object.__new__(GameEngine)
    engine.config = GameConfig()
    import random

    engine._rng = random.Random(123)
    engine._level_path = "inline_test.txt"
    engine._state = GameState.from_maze(maze, engine.config)
    return engine


def test_straight_movement_and_wall_stop() -> None:
    """The player advances along a corridor and stops at a wall."""

    engine = make_engine("#######\n#P    #\n#######")

    for _ in range(90):
        engine.step(Action.RIGHT)

    assert 84 <= engine.state.player.position.x <= 95


def test_turn_assist_anticipates_and_snaps() -> None:
    """A turn requested near a center is accepted by the assist."""

    config = GameConfig()
    maze = Maze.from_text("#####\n#P..#\n#...#\n#####", "turn.txt")
    state = GameState.from_maze(maze, config)
    player = replace(state.player, position=Vec(24, 24))

    player, _ = move_player(
        player,
        maze,
        state.gates,
        state.enemies,
        Action.RIGHT,
        config,
    )
    player, _ = move_player(
        player,
        maze,
        state.gates,
        state.enemies,
        Action.DOWN,
        config,
    )

    assert player.direction.value in (2, 3, 4)


def test_free_u_turn() -> None:
    """The player can reverse direction without reaching a center."""

    engine = make_engine("#######\n#P....#\n#######")
    engine.step(Action.RIGHT)
    engine.step(Action.LEFT)

    assert engine.state.player.direction.value == 3


def test_horizontal_gate_pushed_by_vertical_player() -> None:
    """A blocked horizontal gate rotates when approached vertically."""

    maze = Maze.from_text("#####\n#P..#\n#-..#\n#...#\n#####", "gate_h.txt")
    config = GameConfig()
    state = GameState.from_maze(maze, config)
    player = state.player
    updated_gates = state.gates

    for _ in range(2):
        player, updated_gates = move_player(
            player,
            maze,
            updated_gates,
            state.enemies,
            Action.DOWN,
            config,
        )

    gate = next(gate for gate in updated_gates if gate.position == Vec(1, 2))
    assert gate.orientation is GateOrientation.VERTICAL
    assert player.position.y >= state.player.position.y


def test_vertical_gate_pushed_by_horizontal_player() -> None:
    """A blocked vertical gate rotates when approached horizontally."""

    maze = Maze.from_text("#####\n#P|.#\n#...#\n#####", "gate_v.txt")
    config = GameConfig()
    state = GameState.from_maze(maze, config)
    player = state.player
    updated_gates = state.gates

    for _ in range(2):
        player, updated_gates = move_player(
            player,
            maze,
            updated_gates,
            state.enemies,
            Action.RIGHT,
            config,
        )

    gate = next(gate for gate in updated_gates if gate.position == Vec(2, 1))
    assert gate.orientation is GateOrientation.HORIZONTAL
    assert player.position.x >= state.player.position.x


def test_free_gate_axis_does_not_rotate() -> None:
    """Approaching a gate along its open bar leaves it unchanged."""

    maze = Maze.from_text("#####\n#P-.#\n#####", "gate_free.txt")
    config = GameConfig()
    state = GameState.from_maze(maze, config)

    _, updated_gates = move_player(
        state.player,
        maze,
        state.gates,
        state.enemies,
        Action.RIGHT,
        config,
    )

    assert updated_gates == state.gates


def test_gate_occupied_by_enemy_is_blocked() -> None:
    """An enemy position in a gate prevents rotation and crossing."""

    maze = Maze.from_text("#####\n#P|.#\n#####", "occupied.txt")
    config = GameConfig()
    state = GameState.from_maze(maze, config)
    gate = next(gate for gate in state.gates if gate.position == Vec(2, 1))
    enemies = (
        EnemyState(
            released=True,
            position=Vec(
                gate.position.x * config.cell_size + config.cell_size // 2,
                gate.position.y * config.cell_size + config.cell_size // 2,
            )
        ),
    )

    player = state.player
    updated_gates = state.gates
    for _ in range(4):
        player, updated_gates = move_player(
            player,
            maze,
            updated_gates,
            enemies,
            Action.RIGHT,
            config,
        )

    assert player.position.x < gate.position.x * config.cell_size
    assert updated_gates == state.gates


def test_determinism_and_clone_restore() -> None:
    """Two seeded engines and clone/restore produce equivalent states."""

    engine_a = make_engine("#######\n#P....#\n#######")
    engine_b = make_engine("#######\n#P....#\n#######")

    for action in (Action.RIGHT, Action.RIGHT, Action.NOOP):
        result_a: StepResult = engine_a.step(action)
        result_b: StepResult = engine_b.step(action)
        assert result_a.observation.grid.tolist() == result_b.observation.grid.tolist()

    clone = engine_a.clone()
    assert clone.snapshot() == engine_a.snapshot()

    saved = engine_a.snapshot()
    engine_a.step(Action.LEFT)
    engine_a.restore(saved)
    assert engine_a.snapshot() == saved


def test_linked_gate_pair_rotates_together() -> None:
    """Touching one end of a pair rotates every member of that pair."""

    maze = Maze.from_text(
        "########\n#P.....#\n#--....#\n#......#\n########",
        "linked_gate.txt",
    )
    config = GameConfig()
    state = GameState.from_maze(maze, config)

    player = replace(
        state.player,
        position=Vec(24, 24),
        direction=state.player.direction,
        desired_direction=state.player.direction,
    )
    updated_gates = state.gates

    for _ in range(4):
        player, updated_gates = move_player(
            player,
            maze,
            updated_gates,
            state.enemies,
            Action.DOWN,
            config,
        )

    paired = [gate for gate in updated_gates if gate.pair_id >= 0]
    assert len(paired) == 2
    assert paired[0].orientation is GateOrientation.VERTICAL
    assert paired[1].orientation is GateOrientation.VERTICAL


def test_noop_does_not_move() -> None:
    """NOOP leaves the player at its exact current position."""

    engine = make_engine("#######\n#P....#\n#######")
    before = engine.state.player.position

    engine.step(Action.NOOP)

    assert engine.state.player.position == before


def test_keydown_actions_are_directional() -> None:
    """Direction keys map to a one-cell action."""

    assert action_from_key(pygame.K_UP) is Action.UP
    assert action_from_key(pygame.K_w) is Action.UP
    assert action_from_key(pygame.K_LEFT) is Action.LEFT
    assert action_from_key(pygame.K_ESCAPE) is Action.NOOP


def test_wall_in_front_refuses_movement_in_all_directions() -> None:
    """Player cannot enter an adjacent wall cell."""

    config = GameConfig()
    maze = Maze.from_text("#####\n##P##\n#####", "wall.txt")
    state = GameState.from_maze(maze, config)
    start = Vec(40, 24)

    for action in (Action.UP, Action.DOWN, Action.LEFT, Action.RIGHT):
        player = replace(state.player, position=start)
        updated, gates = move_player(
            player,
            maze,
            state.gates,
            state.enemies,
            action,
            config,
        )
        assert updated.position == start
        assert gates == state.gates


@pytest.mark.parametrize(
    ("walls", "action"),
    [
        ("...\n.|.\n...", Action.RIGHT),
        ("...\n|..\n...", Action.LEFT),
        ("...\n._.\n...", Action.DOWN),
        ("._.\n...\n...", Action.UP),
    ],
)
def test_edge_wall_blocks_crossing(walls: str, action: Action) -> None:
    """A wall on a cell side stops the player from crossing that side."""

    engine = make_engine("...\n.P.\n...\n---\n" + walls)
    facing = Direction[action.name]
    player = replace(
        engine.state.player, direction=facing, desired_direction=facing
    )
    engine.restore(replace(engine.state, player=player))

    engine.step(action)

    assert engine.state.player.position == player.position


def test_edge_wall_only_blocks_its_own_side() -> None:
    """A wall below a cell leaves sideways movement through that cell free."""

    engine = make_engine("...\n.P.\n...\n---\n...\n._.\n...")

    for _ in range(16):
        engine.step(Action.RIGHT)

    assert engine.state.player.position == Vec(40, 24)


def test_post_gate_rotates_when_its_arm_is_pushed() -> None:
    """Pushing an arm of a post gate turns it and lets the player through."""

    engine = make_engine("P.\n..\n---\n..\n..\n---\n-.\n..")

    engine.step(Action.DOWN)

    assert engine.state.gates[0].orientation is GateOrientation.VERTICAL
    assert engine.state.player.position == Vec(8, 9)


def test_post_gate_parallel_to_movement_does_not_rotate() -> None:
    """Moving along a post gate bar leaves it unchanged."""

    engine = make_engine("P.\n..\n---\n..\n..\n---\n-.\n..")

    engine.step(Action.RIGHT)

    assert engine.state.gates[0].orientation is GateOrientation.HORIZONTAL
    assert engine.state.player.position == Vec(9, 8)
