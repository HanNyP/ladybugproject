"""Common interface of game agents."""

from typing import Protocol

from ladybug.core.observation import Observation
from ladybug.types import Action


class Agent(Protocol):
    """Choose one action from an observation."""

    def act(self, observation: Observation) -> Action:
        """Return the action for this tick."""
