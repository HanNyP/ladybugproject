"""ASCII maze loading and grid representation."""

from collections import deque
from dataclasses import dataclass
from pathlib import Path

from ladybug.types import Direction, GateOrientation, Vec

ALLOWED_CHARACTERS = frozenset("# .HLSPEV-|")
WALL_SEPARATOR = "---"
# Deuxième grille : murs sur le bord droit (|), bas (_) ou les deux (L).
WALL_CHARACTERS = frozenset(".|_L")

_OFFSETS = {
    Direction.UP: (0, -1),
    Direction.DOWN: (0, 1),
    Direction.LEFT: (-1, 0),
    Direction.RIGHT: (1, 0),
}


class LevelFormatError(ValueError):
    """Raised when an ASCII level is malformed."""

    def __init__(
        self,
        path: str | Path,
        line: int,
        column: int,
        message: str,
    ) -> None:
        super().__init__(f"{path}:{line}:{column}: {message}")


@dataclass(frozen=True, slots=True)
class GatePair:
    """Two adjacent cells composing one linked rotating gate."""

    first: Vec
    second: Vec
    orientation: GateOrientation


@dataclass(frozen=True, slots=True)
class Maze:
    """Immutable rectangular maze and its entity positions."""

    grid: tuple[str, ...]
    player_start: Vec
    enemy_box: Vec
    vegetable_position: Vec
    dots: tuple[Vec, ...]
    hearts: tuple[Vec, ...]
    letters: tuple[Vec, ...]
    skulls: tuple[Vec, ...]
    gates: tuple[tuple[Vec, GateOrientation], ...]
    gate_pairs: tuple[GatePair, ...] = ()
    walls: frozenset[tuple[Vec, Direction]] = frozenset()
    post_gates: tuple[tuple[Vec, GateOrientation], ...] = ()

    @property
    def width(self) -> int:
        """Return the maze width in cells."""

        return len(self.grid[0])

    @property
    def height(self) -> int:
        """Return the maze height in cells."""

        return len(self.grid)

    @classmethod
    def load(cls, path: str | Path) -> "Maze":
        """Load and validate a maze from an ASCII level file."""

        level_path = Path(path)
        try:
            text = level_path.read_text(encoding="utf-8")
        except OSError as exc:
            raise LevelFormatError(level_path, 1, 1, str(exc)) from exc
        return cls.from_text(text, level_path)

    @classmethod
    def from_text(cls, text: str, source: str | Path = "<text>") -> "Maze":  # noqa: C901
        """Parse and validate maze text."""

        lines = text.splitlines()
        wall_lines: list[str] = []
        if WALL_SEPARATOR in lines:
            separator = lines.index(WALL_SEPARATOR)
            lines, wall_lines = lines[:separator], lines[separator + 1 :]
        post_lines: list[str] = []
        if WALL_SEPARATOR in wall_lines:
            separator = wall_lines.index(WALL_SEPARATOR)
            wall_lines, post_lines = (
                wall_lines[:separator],
                wall_lines[separator + 1 :],
            )
        if not lines:
            raise LevelFormatError(source, 1, 1, "level is empty")

        width = len(lines[0])
        if width == 0:
            raise LevelFormatError(source, 1, 1, "first row is empty")

        for row, line in enumerate(lines, start=1):
            if len(line) != width:
                raise LevelFormatError(
                    source,
                    row,
                    len(line) + 1,
                    f"inconsistent row width: expected {width}, found {len(line)}",
                )
            for column, character in enumerate(line, start=1):
                if character not in ALLOWED_CHARACTERS:
                    raise LevelFormatError(
                        source,
                        row,
                        column,
                        f"unsupported character {character!r}",
                    )

        player_positions: list[Vec] = []
        enemy_positions: list[Vec] = []
        vegetable_positions: list[Vec] = []
        dots: list[Vec] = []
        hearts: list[Vec] = []
        letters: list[Vec] = []
        skulls: list[Vec] = []
        gates: list[tuple[Vec, GateOrientation]] = []

        for y, line in enumerate(lines):
            for x, character in enumerate(line):
                position = Vec(x, y)
                if character == "P":
                    player_positions.append(position)
                elif character == "E":
                    enemy_positions.append(position)
                elif character == "V":
                    vegetable_positions.append(position)
                elif character == ".":
                    dots.append(position)
                elif character == "H":
                    hearts.append(position)
                elif character == "L":
                    letters.append(position)
                elif character == "S":
                    skulls.append(position)
                elif character == "-":
                    gates.append((position, GateOrientation.HORIZONTAL))
                elif character == "|":
                    gates.append((position, GateOrientation.VERTICAL))

        cls._require_one(source, lines, "P", player_positions)

        gate_pairs: list[GatePair] = []
        paired_positions: set[Vec] = set()
        gate_map = dict(gates)
        for position, orientation in gates:
            if position in paired_positions:
                continue
            adjacent = (
                Vec(position.x + 1, position.y)
                if orientation is GateOrientation.HORIZONTAL
                else Vec(position.x, position.y + 1)
            )
            if adjacent in gate_map and gate_map[adjacent] is orientation:
                gate_pairs.append(GatePair(position, adjacent, orientation))
                paired_positions.update((position, adjacent))

        maze = cls(
            grid=tuple(lines),
            player_start=player_positions[0],
            enemy_box=(enemy_positions[0] if enemy_positions else Vec(-1, -1)),
            vegetable_position=(
                vegetable_positions[0]
                if vegetable_positions
                else Vec(-1, -1)
            ),
            dots=tuple(dots),
            hearts=tuple(hearts),
            letters=tuple(letters),
            skulls=tuple(skulls),
            gates=tuple(gates),
            gate_pairs=tuple(gate_pairs),
            walls=cls._parse_walls(source, lines, wall_lines),
            post_gates=cls._parse_post_gates(source, lines, post_lines),
        )
        maze.validate_connected(source)
        return maze

    @staticmethod
    def _parse_walls(
        source: str | Path,
        lines: list[str],
        wall_lines: list[str],
    ) -> frozenset[tuple[Vec, Direction]]:
        """Parse the optional edge-wall grid, storing both sides of each wall."""

        if not wall_lines:
            return frozenset()
        first_line = len(lines) + 2
        width = len(lines[0])
        if len(wall_lines) != len(lines):
            raise LevelFormatError(
                source, first_line, 1, f"wall grid needs {len(lines)} rows"
            )

        walls: set[tuple[Vec, Direction]] = set()
        for y, line in enumerate(wall_lines):
            if len(line) != width:
                raise LevelFormatError(
                    source, first_line + y, 1, f"wall row needs {width} columns"
                )
            for x, character in enumerate(line):
                if character not in WALL_CHARACTERS:
                    raise LevelFormatError(
                        source,
                        first_line + y,
                        x + 1,
                        f"unsupported wall character {character!r}",
                    )
                if character in "|L":
                    walls.add((Vec(x, y), Direction.RIGHT))
                    walls.add((Vec(x + 1, y), Direction.LEFT))
                if character in "_L":
                    walls.add((Vec(x, y), Direction.DOWN))
                    walls.add((Vec(x, y + 1), Direction.UP))
        return frozenset(walls)

    @staticmethod
    def _parse_post_gates(
        source: str | Path,
        lines: list[str],
        post_lines: list[str],
    ) -> tuple[tuple[Vec, GateOrientation], ...]:
        """Parse gates pivoting on the bottom-right corner of a cell."""

        if not post_lines:
            return ()
        width = len(lines[0])
        if len(post_lines) != len(lines) or any(
            len(line) != width or set(line) - {".", "-", "|"} for line in post_lines
        ):
            raise LevelFormatError(source, 1, 1, "invalid gate grid")
        orientations = {
            "-": GateOrientation.HORIZONTAL,
            "|": GateOrientation.VERTICAL,
        }
        return tuple(
            (Vec(x, y), orientations[character])
            for y, line in enumerate(post_lines)
            for x, character in enumerate(line)
            if character in orientations
        )

    @staticmethod
    def _require_one(
        source: str | Path,
        lines: list[str],
        character: str,
        positions: list[Vec],
    ) -> None:
        if len(positions) != 1:
            raise LevelFormatError(
                source,
                1,
                1,
                f"expected exactly one {character!r}, found {len(positions)}",
            )

    def cell_at(self, position: Vec) -> str:
        """Return the character stored at an integer cell position."""

        if not self.in_bounds(position):
            return "#"
        return self.grid[position.y][position.x]

    def in_bounds(self, position: Vec) -> bool:
        """Return whether a position is inside the grid."""

        return 0 <= position.x < self.width and 0 <= position.y < self.height

    def is_wall(self, position: Vec) -> bool:
        """Return whether a position is a wall."""

        return not self.in_bounds(position) or self.cell_at(position) == "#"

    def is_passable(self, position: Vec) -> bool:
        """Return whether a position is a non-wall corridor cell."""

        return self.in_bounds(position) and not self.is_wall(position)

    def neighbor(self, position: Vec, direction: Direction) -> Vec:
        """Return the adjacent cell in a direction."""

        dx, dy = _OFFSETS[direction]
        return Vec(position.x + dx, position.y + dy)

    def can_move(self, position: Vec, direction: Direction) -> bool:
        """Return whether no wall or solid cell prevents a one-cell move."""

        return (position, direction) not in self.walls and self.is_passable(
            self.neighbor(position, direction)
        )

    def is_symmetric(self) -> bool:
        """Return whether all grid rows mirror left to right."""

        return all(row == row[::-1] for row in self.grid)

    def validate_connected(self, source: str | Path) -> None:
        """Validate that every passable cell reaches the player start."""

        reached: set[Vec] = {self.player_start}
        pending: deque[Vec] = deque((self.player_start,))

        while pending:
            current = pending.popleft()
            for direction in Direction:
                neighbor = self.neighbor(current, direction)
                if neighbor not in reached and self.can_move(current, direction):
                    reached.add(neighbor)
                    pending.append(neighbor)

        for y, line in enumerate(self.grid):
            for x, character in enumerate(line):
                if character != "#":
                    position = Vec(x, y)
                    if position not in reached:
                        raise LevelFormatError(
                            source,
                            y + 1,
                            x + 1,
                            "passable cell is not connected to P",
                        )
