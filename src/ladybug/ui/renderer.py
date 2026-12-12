"""Static pygame renderer for Ladybug state."""

import pygame

from ladybug.config import GameConfig
from ladybug.core.state import GameState
from ladybug.types import ItemType, Vec
from ladybug.ui import sprites
from ladybug.ui.debug import draw_debug
from ladybug.ui.hud import draw_hud

BACKGROUND_COLOR = (18, 24, 42)
CORRIDOR_COLOR = (28, 38, 64)


def draw(  # noqa: C901
    surface: pygame.Surface,
    state: GameState,
    debug: bool = False,
) -> None:
    """Render a state without modifying it."""

    config = GameConfig()
    cell = config.cell_size
    surface.fill(BACKGROUND_COLOR)

    for y, row in enumerate(state.maze.grid):
        for x, character in enumerate(row):
            position = Vec(x, y)
            rect = pygame.Rect(x * cell, y * cell, cell, cell)
            if character == "#":
                sprites.draw_wall(surface, position, cell)
            else:
                pygame.draw.rect(surface, CORRIDOR_COLOR, rect)

    for position, direction in state.maze.walls:
        sprites.draw_edge_wall(surface, position, direction, cell)

    # Cadre : le bord de la grille est infranchissable.
    maze_rect = pygame.Rect(0, 0, state.maze.width * cell, state.maze.height * cell)
    pygame.draw.rect(surface, sprites.EDGE_WALL_COLOR, maze_rect, 1)

    for collectible in state.collectibles:
        if collectible.kind is ItemType.DOT:
            sprites.draw_dot(surface, collectible.position, cell)
        elif collectible.kind is ItemType.HEART:
            sprites.draw_heart(surface, collectible.position, cell)
        elif collectible.kind is ItemType.LETTER:
            sprites.draw_letter(
                surface, collectible.position, cell, collectible.letter or ""
            )
        elif collectible.kind is ItemType.SKULL:
            sprites.draw_skull(surface, collectible.position, cell)
        elif collectible.kind is ItemType.VEGETABLE:
            sprites.draw_vegetable(surface, collectible.position, cell)

    for gate in state.gates:
        if gate.on_post:
            sprites.draw_post_gate(surface, gate.position, gate.orientation, cell)
        else:
            sprites.draw_gate(surface, gate.position, gate.orientation, cell)

    for enemy in state.enemies:
        sprites.draw_enemy(surface, enemy.position, cell)

    # La coccinelle disparaît pendant la séquence de mort.
    if state.death_ticks == 0 and not state.game_over:
        sprites.draw_player(surface, state.player.position, cell)

    if debug:
        draw_debug(surface, state)

    draw_hud(surface, state, config, state.maze.height * cell)
