"""Tests for ASCII maze loading and initial state construction."""

from pathlib import Path

import pytest

from ladybug.core.maze import LevelFormatError, Maze
from ladybug.core.state import GameState
from ladybug.types import ItemType

LEVEL_PATH = Path(__file__).resolve().parents[1] / "data" / "levels" / "level_01.txt"


def test_level_loads() -> None:
    """The shipped level has the requested dimensions and markers."""

    maze = Maze.load(LEVEL_PATH)

    assert maze.width == 23
    assert maze.height == 23
    assert maze.player_start.x == 11
    assert maze.player_start.y == 12


def test_level_is_symmetric_and_connected() -> None:
    """The level mirrors left to right and every corridor reaches P."""

    maze = Maze.load(LEVEL_PATH)

    assert maze.is_symmetric()
    assert len(maze.gates) >= 10
    assert len(maze.gate_pairs) >= 4


def test_initial_state_counts_items() -> None:
    """Initial state contains all static collectibles and entities."""

    maze = Maze.load(LEVEL_PATH)
    state = GameState.from_maze(maze)

    assert len(maze.hearts) >= 10
    assert len(maze.letters) == 4
    assert len(maze.skulls) >= 2
    expected_collectibles = (
        len(maze.dots)
        + len(maze.hearts)
        + len(maze.letters)
        + len(maze.skulls)
        + 1
    )
    assert len(state.collectibles) == expected_collectibles
    assert len(state.enemies) == 4
    assert len(state.gates) == len(maze.gates)


@pytest.mark.parametrize(
    ("text", "message"),
    [
        ("", "level is empty"),
        ("###########\n#P.......X#\n###########", "unsupported character"),
        ("###########\n#P..#\n###########", "inconsistent row width"),
        ("###########\n#....E....#\n#....V....#\n###########", "exactly one 'P'"),
    ],
)
def test_invalid_level_errors(text: str, message: str) -> None:
    """Malformed levels raise precise format errors."""

    with pytest.raises(LevelFormatError, match=message):
        Maze.from_text(text, "test_level.txt")


def test_disconnected_level_is_rejected(tmp_path: Path) -> None:
    """Every non-wall cell must be reachable from P."""

    path = tmp_path / "disconnected.txt"
    path.write_text(
        "###########\n"
        "#P....#...#\n"
        "#     # V #\n"
        "#     # E #\n"
        "###########\n",
        encoding="utf-8",
    )

    with pytest.raises(LevelFormatError, match="not connected to P"):
        Maze.load(path)


def test_collectible_kind_counts() -> None:
    """Initial collectibles retain their item kinds."""

    maze = Maze.load(LEVEL_PATH)
    state = GameState.from_maze(maze)

    kinds = [collectible.kind for collectible in state.collectibles]
    assert kinds.count(ItemType.DOT) == len(maze.dots)
    assert kinds.count(ItemType.HEART) == len(maze.hearts)
    assert kinds.count(ItemType.LETTER) == len(maze.letters)
    assert kinds.count(ItemType.SKULL) == len(maze.skulls)
    assert kinds.count(ItemType.VEGETABLE) == 1
