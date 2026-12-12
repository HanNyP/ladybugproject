"""Pygame application entry point for the static level view."""

from pathlib import Path

import pygame

from ladybug.config import GameConfig
from ladybug.core.engine import GameEngine
from ladybug.core.maze import Maze
from ladybug.types import Action
from ladybug.ui.hud import HUD_HEIGHT
from ladybug.ui.input import action_from_key
from ladybug.ui.renderer import draw

LEVEL_DIRECTORY = Path(__file__).resolve().parents[3] / "data" / "levels"


def run(level_path: str | Path | None = None) -> None:
    """Open the game window and exit on Escape."""

    selected_path = (
        Path(level_path)
        if level_path is not None
        else LEVEL_DIRECTORY / "level_02.txt"
    )
    maze = Maze.load(selected_path)
    engine = GameEngine(GameConfig(), level_path=selected_path)
    engine.reset()

    pygame.init()
    cell = GameConfig().cell_size
    logical_width = maze.width * cell
    logical_height = maze.height * cell + HUD_HEIGHT
    scale = 3
    window = pygame.display.set_mode(
        (logical_width * scale, logical_height * scale),
        pygame.RESIZABLE | pygame.SCALED,
    )
    pygame.display.set_caption("Ladybug Arcade")

    surface = pygame.Surface((logical_width, logical_height)).convert()
    clock = pygame.time.Clock()

    running = True
    accumulator_ms = 0
    tick_ms = 1000 // GameConfig().logical_fps
    pending_action = Action.NOOP
    debug = False
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False
                elif event.key == pygame.K_F1:
                    debug = not debug
                elif not getattr(event, "repeat", False):
                    pending_action = action_from_key(event.key)

        frame_ms = clock.tick(GameConfig().logical_fps)
        accumulator_ms += frame_ms
        while accumulator_ms >= tick_ms:
            engine.step(pending_action)
            pending_action = Action.NOOP
            accumulator_ms -= tick_ms

        draw(surface, engine.state, debug)
        window_size = window.get_size()
        integer_scale = max(
            1,
            min(window_size[0] // logical_width, window_size[1] // logical_height),
        )
        scaled_size = (
            logical_width * integer_scale,
            logical_height * integer_scale,
        )
        scaled_surface = pygame.transform.scale(surface, scaled_size)
        window.fill((0, 0, 0))
        offset = (
            (window_size[0] - scaled_size[0]) // 2,
            (window_size[1] - scaled_size[1]) // 2,
        )
        window.blit(scaled_surface, offset)
        pygame.display.flip()

    pygame.quit()
