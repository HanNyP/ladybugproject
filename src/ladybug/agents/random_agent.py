"""Agent playing random legal actions."""

import random

from ladybug.core.observation import Observation
from ladybug.types import Action


class RandomAgent:
    """Pick uniformly among legal actions, with its own seeded generator."""

    def __init__(self, seed: int | None = None) -> None:
        self._rng = random.Random(seed)

    def act(self, observation: Observation) -> Action:
        """Return a random legal action."""

        legal = [action for action in Action if observation.legal_mask[action]]
        return self._rng.choice(legal)
