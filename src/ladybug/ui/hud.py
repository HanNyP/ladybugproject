"""Score panel drawn under the maze."""

import pygame

from ladybug.config import GameConfig
from ladybug.core.state import GameState

HUD_HEIGHT = 40
TEXT_COLOR = (235, 235, 225)
MISSING_COLOR = (90, 100, 130)
FOUND_COLOR = (100, 190, 220)


def hud_lines(state: GameState, config: GameConfig) -> tuple[str, str]:
    """Return the two text lines of score, lives, multiplier and level."""

    multiplier = config.heart_multipliers[state.multiplier_index]
    status = "GAME OVER" if state.game_over else f"NIV {state.level}"
    return (
        f"SCORE {state.score}  TOP {state.best_score}",
        f"VIES {state.lives}  x{multiplier}  {status}",
    )


def draw_hud(
    surface: pygame.Surface,
    state: GameState,
    config: GameConfig,
    top: int,
) -> None:
    """Draw the panel, with collected bonus letters highlighted."""

    font = pygame.font.Font(None, 14)
    for row, line in enumerate(hud_lines(state, config)):
        surface.blit(font.render(line, False, TEXT_COLOR), (4, top + 3 + row * 12))

    x = 4
    for word, found in (
        (config.special_word, state.special_letters),
        (config.extra_word, state.extra_letters),
    ):
        for letter in word:
            color = FOUND_COLOR if letter in found else MISSING_COLOR
            glyph = font.render(letter, False, color)
            surface.blit(glyph, (x, top + 27))
            x += glyph.get_width() + 1
        x += 10
