"""F1 overlay: enemy targets and gate states."""

import pygame

from ladybug.core.enemy_ai import is_patrolling
from ladybug.core.state import GameState
from ladybug.types import GateOrientation

TARGET_COLORS = (
    (255, 90, 90),
    (90, 220, 255),
    (255, 190, 60),
    (130, 255, 130),
)
LABEL_COLOR = (255, 255, 255)


def draw_debug(surface: pygame.Surface, state: GameState) -> None:
    """Draw a line to each enemy target, H/V on gates and the current phase."""

    cell = state.cell_size
    font = pygame.font.Font(None, 11)

    for index, enemy in enumerate(state.enemies):
        if not enemy.released or enemy.target is None:
            continue
        color = TARGET_COLORS[index % len(TARGET_COLORS)]
        # Décalage d'un pixel par ennemi pour voir les cibles superposées.
        end = (
            enemy.target.x * cell + cell // 2 + index,
            enemy.target.y * cell + cell // 2 + index,
        )
        pygame.draw.line(surface, color, (enemy.position.x, enemy.position.y), end)
        pygame.draw.rect(surface, color, (end[0] - 3, end[1] - 3, 6, 6), 1)

    for gate in state.gates:
        offset = cell if gate.on_post else cell // 2
        center = (gate.position.x * cell + offset, gate.position.y * cell + offset)
        label = "H" if gate.orientation is GateOrientation.HORIZONTAL else "V"
        glyph = font.render(label, False, LABEL_COLOR)
        surface.blit(glyph, glyph.get_rect(center=center))

    phase = "PATROL" if is_patrolling(state.enemy_tick, state) else "CHASE"
    surface.blit(font.render(phase, False, LABEL_COLOR), (2, 2))
