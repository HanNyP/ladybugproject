"""Integer grid-aligned player movement and gate interaction."""

from dataclasses import replace

from ladybug.config import GameConfig
from ladybug.core.entities import GateState, PlayerState
from ladybug.core.maze import Maze
from ladybug.types import Action, Direction, GateOrientation, Vec

ACTION_DIRECTIONS: dict[Action, Direction | None] = {
    Action.NOOP: None,
    Action.UP: Direction.UP,
    Action.DOWN: Direction.DOWN,
    Action.LEFT: Direction.LEFT,
    Action.RIGHT: Direction.RIGHT,
}


def direction_delta(direction: Direction) -> Vec:
    """Return the integer cell displacement for a direction."""

    return {
        Direction.UP: Vec(0, -1),
        Direction.DOWN: Vec(0, 1),
        Direction.LEFT: Vec(-1, 0),
        Direction.RIGHT: Vec(1, 0),
    }[direction]


def subunit_delta(direction: Direction) -> Vec:
    """Return the one-subunit displacement for a direction."""

    return {
        Direction.UP: Vec(0, -1),
        Direction.DOWN: Vec(0, 1),
        Direction.LEFT: Vec(-1, 0),
        Direction.RIGHT: Vec(1, 0),
    }[direction]


def _is_reverse(first: Direction, second: Direction) -> bool:
    return (first, second) in (
        (Direction.UP, Direction.DOWN),
        (Direction.DOWN, Direction.UP),
        (Direction.LEFT, Direction.RIGHT),
        (Direction.RIGHT, Direction.LEFT),
    )


def _center_of(position: Vec, cell_size: int) -> Vec:
    return Vec(position.x // cell_size * cell_size + cell_size // 2,
               position.y // cell_size * cell_size + cell_size // 2)


def _near_turn_axis(position: Vec, direction: Direction, config: GameConfig) -> bool:
    cell = config.cell_size
    if direction in (Direction.LEFT, Direction.RIGHT):
        center_y = position.y // cell * cell + cell // 2
        return abs(position.y - center_y) <= config.turn_assist_tolerance
    center_x = position.x // cell * cell + cell // 2
    return abs(position.x - center_x) <= config.turn_assist_tolerance


def _snap_at_turn(position: Vec, direction: Direction, config: GameConfig) -> Vec:
    cell = config.cell_size
    if direction in (Direction.LEFT, Direction.RIGHT):
        center_y = position.y // cell * cell + cell // 2
        return Vec(position.x, center_y)
    center_x = position.x // cell * cell + cell // 2
    return Vec(center_x, position.y)


def _cell_ahead(position: Vec, direction: Direction, cell_size: int) -> Vec:
    delta = subunit_delta(direction)
    ahead = Vec(position.x + delta.x, position.y + delta.y)
    return Vec(ahead.x // cell_size, ahead.y // cell_size)


def _gate_blocked(gate: GateState, direction: Direction) -> bool:
    if direction in (Direction.UP, Direction.DOWN):
        return gate.orientation is GateOrientation.HORIZONTAL
    return gate.orientation is GateOrientation.VERTICAL


def _gate_occupied(
    gate: GateState,
    enemies: tuple[object, ...],
    config: GameConfig,
) -> bool:
    for enemy in enemies:
        position = getattr(enemy, "position", None)
        if isinstance(position, Vec) and (
            position == gate.position
            or position
            == Vec(
                gate.position.x * config.cell_size + config.cell_size // 2,
                gate.position.y * config.cell_size + config.cell_size // 2,
            )
        ):
            return True
    return False


def _push_post_gate(
    gates: tuple[GateState, ...],
    cell: Vec,
    direction: Direction,
) -> tuple[GateState, ...]:
    """Rotate the post gate whose bar closes the side being crossed."""

    if direction in (Direction.UP, Direction.DOWN):
        row = cell.y - 1 if direction is Direction.UP else cell.y
        posts = (Vec(cell.x - 1, row), Vec(cell.x, row))
        closed, opened = GateOrientation.HORIZONTAL, GateOrientation.VERTICAL
    else:
        column = cell.x - 1 if direction is Direction.LEFT else cell.x
        posts = (Vec(column, cell.y - 1), Vec(column, cell.y))
        closed, opened = GateOrientation.VERTICAL, GateOrientation.HORIZONTAL

    return tuple(
        replace(gate, orientation=opened)
        if gate.on_post and gate.position in posts and gate.orientation is closed
        else gate
        for gate in gates
    )


def move_player(  # noqa: C901
    player: PlayerState,
    maze: Maze,
    gates: tuple[GateState, ...],
    enemies: tuple[object, ...],
    action: Action,
    config: GameConfig,
) -> tuple[PlayerState, tuple[GateState, ...]]:
    """Advance the player by one fixed tick."""

    requested = ACTION_DIRECTIONS[action]
    if requested is None:
        return replace(player, movement_remainder=0), gates

    direction = player.direction
    desired = player.desired_direction

    if requested is not None:
        desired = requested
        if _is_reverse(direction, requested):
            direction = requested

    if direction != desired:
        if _near_turn_axis(player.position, desired, config):
            center_position = _snap_at_turn(player.position, desired, config)
            turn_cell = Vec(
                center_position.x // config.cell_size,
                center_position.y // config.cell_size,
            )
            if maze.can_move(turn_cell, desired):
                player = replace(player, position=center_position)
                direction = desired

    current_cell = Vec(
        player.position.x // config.cell_size,
        player.position.y // config.cell_size,
    )
    if not maze.can_move(current_cell, direction):
        return (
            replace(
                player,
                direction=direction,
                desired_direction=desired,
                movement_remainder=0,
            ),
            gates,
        )

    remainder = config.cell_size
    position = player.position
    updated_gates = list(_push_post_gate(gates, current_cell, direction))

    while remainder > 0:
        current_cell = Vec(position.x // config.cell_size,
                           position.y // config.cell_size)
        target_cell = _cell_ahead(position, direction, config.cell_size)

        if target_cell != current_cell and not maze.can_move(current_cell, direction):
            remainder = 0
            break

        gate_index = next(
            (index for index, gate in enumerate(updated_gates)
             if not gate.on_post and gate.position == target_cell),
            None,
        )
        if gate_index is not None:
            gate = updated_gates[gate_index]
            pair_positions = (
                tuple(
                    candidate
                    for candidate in updated_gates
                    if candidate.pair_id == gate.pair_id
                    and gate.pair_id >= 0
                )
                if gate.pair_id >= 0
                else (gate,)
            )
            if any(
                _gate_occupied(candidate, enemies, config)
                for candidate in pair_positions
            ):
                remainder = 0
                break
            if _gate_blocked(gate, direction):
                if gate.pair_id >= 0:
                    new_orientation = (
                        GateOrientation.VERTICAL
                        if gate.orientation is GateOrientation.HORIZONTAL
                        else GateOrientation.HORIZONTAL
                    )
                    pair_members = sorted(
                        pair_positions,
                        key=lambda candidate: (
                            candidate.position.x,
                            candidate.position.y,
                        ),
                    )
                    if gate.orientation is GateOrientation.HORIZONTAL:
                        middle_x = (
                            pair_members[0].position.x
                            + pair_members[1].position.x
                        ) // 2
                        new_positions = (
                            Vec(middle_x, gate.position.y),
                            Vec(middle_x, gate.position.y + 1),
                        )
                    else:
                        middle_y = (
                            pair_members[0].position.y
                            + pair_members[1].position.y
                        ) // 2
                        new_positions = (
                            Vec(gate.position.x, middle_y),
                            Vec(gate.position.x + 1, middle_y),
                        )
                    for pair_member, new_position in zip(
                        pair_members,
                        new_positions,
                        strict=True,
                    ):
                        member_index = updated_gates.index(pair_member)
                        partner = next(
                            candidate
                            for candidate in new_positions
                            if candidate != new_position
                        )
                        updated_gates[member_index] = GateState(
                            new_position,
                            new_orientation,
                            gate.pair_id,
                            partner,
                        )
                else:
                    updated_gates[gate_index] = GateState(
                        gate.position,
                        GateOrientation.VERTICAL
                        if gate.orientation is GateOrientation.HORIZONTAL
                        else GateOrientation.HORIZONTAL,
                    )

        delta = subunit_delta(direction)
        position = Vec(position.x + delta.x, position.y + delta.y)
        remainder -= 1

        if position.x // config.cell_size != current_cell.x:
            pass

    return (
        replace(
            player,
            position=position,
            direction=direction,
            desired_direction=desired,
            movement_remainder=remainder,
        ),
        tuple(updated_gates),
    )
