"""Keyboard input conversion for pygame."""

from typing import Protocol

import pygame

from ladybug.types import Action


class KeyState(Protocol):
    """Read-only mapping of pygame key constants to held states."""

    def __getitem__(self, key: int) -> bool:
        """Return whether a key is held."""


def action_from_key(key: int) -> Action:
    """Convert one keydown event into one movement action."""

    if key in (pygame.K_UP, pygame.K_w):
        return Action.UP
    if key in (pygame.K_DOWN, pygame.K_s):
        return Action.DOWN
    if key in (pygame.K_LEFT, pygame.K_a):
        return Action.LEFT
    if key in (pygame.K_RIGHT, pygame.K_d):
        return Action.RIGHT
    return Action.NOOP


def action_from_keys(keys: KeyState) -> Action:
    """Map held movement keys and alternate layouts to an Action."""

    if keys[pygame.K_UP] or keys[pygame.K_w]:
        return Action.UP
    if keys[pygame.K_DOWN] or keys[pygame.K_s]:
        return Action.DOWN
    if keys[pygame.K_LEFT] or keys[pygame.K_a]:
        return Action.LEFT
    if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
        return Action.RIGHT
    return Action.NOOP
