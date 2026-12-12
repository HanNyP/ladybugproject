"""Simple original pygame shapes for provisional sprites."""

import pygame

from ladybug.types import Direction, GateOrientation, Vec

WALL_COLOR = (38, 52, 86)
EDGE_WALL_COLOR = (120, 140, 200)
DOT_COLOR = (235, 205, 120)
HEART_COLOR = (220, 90, 110)
LETTER_COLOR = (100, 190, 220)
SKULL_COLOR = (210, 210, 200)
VEGETABLE_COLOR = (120, 190, 90)
PLAYER_COLOR = (220, 55, 55)
GATE_COLOR = (170, 130, 220)
ENEMY_COLOR = (150, 60, 200)


def draw_wall(surface: pygame.Surface, position: Vec, cell: int) -> None:
    """Draw a square wall tile."""

    rect = pygame.Rect(position.x * cell, position.y * cell, cell, cell)
    pygame.draw.rect(surface, WALL_COLOR, rect)
    pygame.draw.rect(surface, (80, 96, 140), rect, 1)


def draw_edge_wall(
    surface: pygame.Surface,
    position: Vec,
    direction: Direction,
    cell: int,
) -> None:
    """Draw a thin wall on one side of a cell."""

    # Chaque mur est enregistré des deux côtés : on ne le dessine qu'une fois.
    left = position.x * cell
    top = position.y * cell
    if direction is Direction.RIGHT:
        pygame.draw.rect(surface, EDGE_WALL_COLOR, (left + cell - 1, top, 2, cell))
    elif direction is Direction.DOWN:
        pygame.draw.rect(surface, EDGE_WALL_COLOR, (left, top + cell - 1, cell, 2))


def draw_dot(surface: pygame.Surface, position: Vec, cell: int) -> None:
    """Draw a small collectible dot."""

    center = (position.x * cell + cell // 2, position.y * cell + cell // 2)
    pygame.draw.circle(surface, DOT_COLOR, center, max(2, cell // 8))


def draw_heart(surface: pygame.Surface, position: Vec, cell: int) -> None:
    """Draw a geometric heart collectible."""

    left = position.x * cell
    top = position.y * cell
    pygame.draw.circle(surface, HEART_COLOR, (left + 5, top + 5), 4)
    pygame.draw.circle(surface, HEART_COLOR, (left + 11, top + 5), 4)
    pygame.draw.polygon(
        surface,
        HEART_COLOR,
        ((left + 2, top + 7), (left + 8, top + 14), (left + 14, top + 7)),
    )


def draw_skull(surface: pygame.Surface, position: Vec, cell: int) -> None:
    """Draw a simple skull marker."""

    left = position.x * cell
    top = position.y * cell
    pygame.draw.circle(surface, SKULL_COLOR, (left + 8, top + 7), 6)
    pygame.draw.rect(surface, SKULL_COLOR, (left + 5, top + 10, 6, 5))


def draw_letter(
    surface: pygame.Surface,
    position: Vec,
    cell: int,
    letter: str,
) -> None:
    """Draw a letter collectible tile."""

    center = (position.x * cell + cell // 2, position.y * cell + cell // 2)
    pygame.draw.circle(surface, LETTER_COLOR, center, 6)
    glyph = pygame.font.Font(None, 14).render(letter, False, (30, 40, 70))
    surface.blit(glyph, glyph.get_rect(center=center))


def draw_vegetable(surface: pygame.Surface, position: Vec, cell: int) -> None:
    """Draw a simple central vegetable bonus."""

    left = position.x * cell
    top = position.y * cell
    pygame.draw.ellipse(surface, VEGETABLE_COLOR, (left + 3, top + 5, 10, 9))
    pygame.draw.polygon(
        surface,
        (90, 150, 70),
        ((left + 8, top + 5), (left + 11, top + 1), (left + 14, top + 5)),
    )


def draw_gate(
    surface: pygame.Surface,
    position: Vec,
    orientation: GateOrientation,
    cell: int,
) -> None:
    """Draw a rotating gate bar."""

    left = position.x * cell
    top = position.y * cell
    if orientation is GateOrientation.HORIZONTAL:
        rect = pygame.Rect(left + 1, top + 6, cell - 2, 4)
    else:
        rect = pygame.Rect(left + 6, top + 1, 4, cell - 2)
    pygame.draw.rect(surface, GATE_COLOR, rect)


def draw_post_gate(
    surface: pygame.Surface,
    position: Vec,
    orientation: GateOrientation,
    cell: int,
) -> None:
    """Draw a bar pivoting on the bottom-right corner of a cell."""

    x = (position.x + 1) * cell
    y = (position.y + 1) * cell
    arm = cell - 2
    if orientation is GateOrientation.HORIZONTAL:
        rect = pygame.Rect(x - arm, y - 1, 2 * arm, 3)
    else:
        rect = pygame.Rect(x - 1, y - arm, 3, 2 * arm)
    pygame.draw.rect(surface, GATE_COLOR, rect)
    pygame.draw.circle(surface, SKULL_COLOR, (x, y), 2)


def draw_enemy(surface: pygame.Surface, position: Vec, cell: int) -> None:
    """Draw a provisional enemy centered on a sub-unit position."""

    left = position.x - cell // 2
    top = position.y - cell // 2
    pygame.draw.ellipse(surface, ENEMY_COLOR, (left + 3, top + 2, 10, 12))


def draw_player(surface: pygame.Surface, position: Vec, cell: int) -> None:
    """Draw a provisional ladybug-like player shape."""

    left = position.x - cell // 2
    top = position.y - cell // 2
    pygame.draw.ellipse(surface, PLAYER_COLOR, (left + 3, top + 3, 10, 11))
    pygame.draw.line(
        surface,
        (30, 30, 40),
        (left + 8, top + 4),
        (left + 8, top + 13),
        1,
    )
    pygame.draw.circle(surface, (30, 30, 40), (left + 5, top + 8), 1)
    pygame.draw.circle(surface, (30, 30, 40), (left + 11, top + 8), 1)
