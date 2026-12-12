"""Integer sub-unit player movement and gate interaction."""

from dataclasses import replace

from ladybug.config import GameConfig
from ladybug.core.entities import EnemyState, GateState, PlayerState
from ladybug.core.maze import Maze
from ladybug.types import Action, Direction, GateOrientation, Vec

ACTION_DIRECTIONS: dict[Action, Direction | None] = {
    Action.NOOP: None,
    Action.UP: Direction.UP,
    Action.DOWN: Direction.DOWN,
    Action.LEFT: Direction.LEFT,
    Action.RIGHT: Direction.RIGHT,
}

REVERSE: dict[Direction, Direction] = {
    Direction.UP: Direction.DOWN,
    Direction.DOWN: Direction.UP,
    Direction.LEFT: Direction.RIGHT,
    Direction.RIGHT: Direction.LEFT,
}

_DELTAS: dict[Direction, Vec] = {
    Direction.UP: Vec(0, -1),
    Direction.DOWN: Vec(0, 1),
    Direction.LEFT: Vec(-1, 0),
    Direction.RIGHT: Vec(1, 0),
}

_VERTICAL = (Direction.UP, Direction.DOWN)


def direction_delta(direction: Direction) -> Vec:
    """Return the unit displacement for a direction."""

    return _DELTAS[direction]


def cell_of(position: Vec, cell_size: int) -> Vec:
    """Return the cell containing a sub-unit position."""

    return Vec(position.x // cell_size, position.y // cell_size)


def at_center(position: Vec, cell_size: int) -> bool:
    """Return whether a position is exactly on a cell center."""

    half = cell_size // 2
    return position.x % cell_size == half and position.y % cell_size == half


def step_position(position: Vec, direction: Direction) -> Vec:
    """Move a position by one sub-unit."""

    delta = _DELTAS[direction]
    return Vec(position.x + delta.x, position.y + delta.y)


def _post_side(
    cell: Vec, direction: Direction
) -> tuple[tuple[Vec, Vec], GateOrientation]:
    """Return the two posts and the bar orientation that close a cell side."""

    if direction in _VERTICAL:
        row = cell.y - 1 if direction is Direction.UP else cell.y
        return (Vec(cell.x - 1, row), Vec(cell.x, row)), GateOrientation.HORIZONTAL
    column = cell.x - 1 if direction is Direction.LEFT else cell.x
    return (Vec(column, cell.y - 1), Vec(column, cell.y)), GateOrientation.VERTICAL


def _crosses(gate: GateState, direction: Direction) -> bool:
    """Return whether a cell gate bar lies across a movement axis."""

    if direction in _VERTICAL:
        return gate.orientation is GateOrientation.HORIZONTAL
    return gate.orientation is GateOrientation.VERTICAL


def gate_blocks(
    gates: tuple[GateState, ...],
    cell: Vec,
    direction: Direction,
) -> bool:
    """Return whether a closed gate prevents leaving a cell in a direction."""

    posts, closed = _post_side(cell, direction)
    delta = _DELTAS[direction]
    target = Vec(cell.x + delta.x, cell.y + delta.y)
    for gate in gates:
        if gate.on_post:
            if gate.position in posts and gate.orientation is closed:
                return True
        elif gate.position in (cell, target) and _crosses(gate, direction):
            return True
    return False


def _enemy_cells(enemy: EnemyState, cell_size: int) -> set[Vec]:
    """Return the one or two cells a released enemy currently overlaps."""

    half = cell_size // 2
    x, y = enemy.position.x, enemy.position.y
    return {
        cell_of(Vec(x - half, y - half), cell_size),
        cell_of(Vec(x + half - 1, y + half - 1), cell_size),
    }


def _gate_occupied(
    gate: GateState,
    enemies: tuple[EnemyState, ...],
    config: GameConfig,
) -> bool:
    """Return whether rotating a gate would cut through a released enemy."""

    x, y = gate.position.x, gate.position.y
    block = {Vec(x, y), Vec(x + 1, y), Vec(x, y + 1), Vec(x + 1, y + 1)}
    for enemy in enemies:
        if not enemy.released:
            continue
        cells = _enemy_cells(enemy, config.cell_size)
        if gate.on_post:
            # Un ennemi à cheval sur deux cases du plot bloque la rotation.
            if len(cells) == 2 and cells <= block:
                return True
        elif gate.position in cells:
            return True
    return False


def _turned(orientation: GateOrientation) -> GateOrientation:
    if orientation is GateOrientation.HORIZONTAL:
        return GateOrientation.VERTICAL
    return GateOrientation.HORIZONTAL


def _rotate_cell_gate(
    gates: list[GateState],
    gate: GateState,
) -> None:
    """Rotate a cell gate, together with its partner when it has one."""

    if gate.pair_id < 0:
        gates[gates.index(gate)] = replace(gate, orientation=_turned(gate.orientation))
        return

    members = sorted(
        (other for other in gates if other.pair_id == gate.pair_id),
        key=lambda other: (other.position.x, other.position.y),
    )
    if gate.orientation is GateOrientation.HORIZONTAL:
        middle_x = (members[0].position.x + members[1].position.x) // 2
        positions = (
            Vec(middle_x, gate.position.y),
            Vec(middle_x, gate.position.y + 1),
        )
    else:
        middle_y = (members[0].position.y + members[1].position.y) // 2
        positions = (
            Vec(gate.position.x, middle_y),
            Vec(gate.position.x + 1, middle_y),
        )
    orientation = _turned(gate.orientation)
    for member, position, partner in zip(
        members, positions, reversed(positions), strict=True
    ):
        gates[gates.index(member)] = GateState(
            position, orientation, gate.pair_id, partner
        )


def _push_gates(
    gates: tuple[GateState, ...],
    cell: Vec,
    direction: Direction,
    enemies: tuple[EnemyState, ...],
    config: GameConfig,
) -> tuple[GateState, ...] | None:
    """Push the gates met when leaving a cell; None means the way stays shut."""

    updated = list(gates)
    posts, closed = _post_side(cell, direction)
    for index, gate in enumerate(updated):
        if gate.on_post and gate.position in posts and gate.orientation is closed:
            if _gate_occupied(gate, enemies, config):
                return None
            updated[index] = replace(gate, orientation=_turned(closed))

    delta = _DELTAS[direction]
    for place in (cell, Vec(cell.x + delta.x, cell.y + delta.y)):
        found = next(
            (g for g in updated if not g.on_post and g.position == place), None
        )
        if found is None:
            continue
        linked = [
            g
            for g in updated
            if g is found or (found.pair_id >= 0 and g.pair_id == found.pair_id)
        ]
        if any(_gate_occupied(g, enemies, config) for g in linked):
            return None
        if _crosses(found, direction):
            _rotate_cell_gate(updated, found)
    return tuple(updated)


def _near_center(position: Vec, direction: Direction, config: GameConfig) -> bool:
    """Return whether a turn is close enough to a center to be assisted."""

    half = config.cell_size // 2
    along = position.y if direction in _VERTICAL else position.x
    return abs(along % config.cell_size - half) <= config.turn_assist_tolerance


def move_player(
    player: PlayerState,
    maze: Maze,
    gates: tuple[GateState, ...],
    enemies: tuple[EnemyState, ...],
    action: Action,
    config: GameConfig,
) -> tuple[PlayerState, tuple[GateState, ...]]:
    """Advance the player by one fixed tick.

    A direction stays requested until another one is given.
    """

    requested = ACTION_DIRECTIONS[action]
    direction = player.direction
    desired = player.desired_direction
    moving = player.moving
    if requested is not None:
        desired = requested
        if not moving or requested is REVERSE[direction]:
            direction = requested
        moving = True
    if not moving:
        return player, gates

    size = config.cell_size
    position = player.position
    remainder = player.movement_remainder + config.player_speed_subunits_per_tick

    while remainder >= config.speed_divisor:
        cell = cell_of(position, size)
        if (
            desired is not direction
            and _near_center(position, direction, config)
            and maze.can_move(cell, desired)
        ):
            position = Vec(cell.x * size + size // 2, cell.y * size + size // 2)
            direction = desired
        if at_center(position, size):
            if not maze.can_move(cell, direction):
                remainder = 0
                break
            pushed = _push_gates(gates, cell, direction, enemies, config)
            if pushed is None:
                remainder = 0
                break
            gates = pushed
        position = step_position(position, direction)
        remainder -= config.speed_divisor

    return (
        PlayerState(position, direction, desired, remainder, moving),
        gates,
    )
