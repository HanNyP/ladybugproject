"""Deterministic fixed-tick game engine."""

import copy
import random
from dataclasses import dataclass, replace
from pathlib import Path

import numpy as np

from ladybug.config import GameConfig
from ladybug.core.maze import Maze
from ladybug.core.movement import move_player
from ladybug.core.observation import Observation, make_observation
from ladybug.core.state import GameState
from ladybug.types import Action, GameEvent


@dataclass(frozen=True, slots=True)
class StepResult:
    """Result returned after exactly one engine tick."""

    observation: Observation
    reward: float
    terminated: bool
    truncated: bool
    events: tuple[GameEvent, ...]
    info: dict[str, object]


class GameEngine:
    """Own and advance all state for one game session."""

    def __init__(
        self,
        config: GameConfig | None = None,
        seed: int | None = None,
        level_path: str | Path | None = None,
    ) -> None:
        self.config = config if config is not None else GameConfig()
        self._rng = random.Random(seed)
        default_level = (
            Path(__file__).resolve().parents[3]
            / "data"
            / "levels"
            / "level_01.txt"
        )
        self._level_path = Path(level_path) if level_path is not None else default_level
        self._state = GameState.from_maze(Maze.load(self._level_path), self.config)

    def reset(self, seed: int | None = None) -> Observation:
        """Reset the session and optionally reseed its random generator."""

        if seed is not None:
            self._rng.seed(seed)
        maze = Maze.load(self._level_path)
        self._state = GameState.from_maze(maze, self.config)
        return make_observation(self._state, self._legal_mask())

    def step(self, action: Action) -> StepResult:
        """Advance exactly one fixed tick."""

        player, gates = move_player(
            self._state.player,
            self._state.maze,
            self._state.gates,
            self._state.enemies,
            action,
            self.config,
        )
        next_state = replace(
            self._state,
            player=player,
            gates=gates,
            tick=self._state.tick + 1,
        )

        gate_events = (
            (GameEvent.GATE_PUSHED,)
            if gates != self._state.gates
            else ()
        )
        terminated = False
        truncated = (
            self.config.max_ticks_per_episode is not None
            and next_state.tick >= self.config.max_ticks_per_episode
        )
        self._state = next_state

        return StepResult(
            observation=make_observation(self._state, self._legal_mask()),
            reward=0.0,
            terminated=terminated,
            truncated=truncated,
            events=gate_events,
            info={"tick": self._state.tick},
        )

    def legal_actions(self) -> tuple[Action, ...]:
        """Return actions that can alter the current state."""

        actions: list[Action] = [Action.NOOP]
        for action in (
            Action.UP,
            Action.DOWN,
            Action.LEFT,
            Action.RIGHT,
        ):
            player, gates = move_player(
                self._state.player,
                self._state.maze,
                self._state.gates,
                self._state.enemies,
                action,
                self.config,
            )
            if player.position != self._state.player.position:
                actions.append(action)
            elif player.direction != self._state.player.direction:
                actions.append(action)
            elif gates != self._state.gates:
                actions.append(action)
        return tuple(actions)

    def clone(self) -> "GameEngine":
        """Return an independent deep copy for planning."""

        cloned = object.__new__(GameEngine)
        cloned.config = self.config
        cloned._rng = copy.deepcopy(self._rng)
        cloned._level_path = self._level_path
        cloned._state = copy.deepcopy(self._state)
        return cloned

    def snapshot(self) -> GameState:
        """Return an independent copy of the current state."""

        return copy.deepcopy(self._state)

    def restore(self, state: GameState) -> None:
        """Restore a copied game state."""

        self._state = copy.deepcopy(state)

    @property
    def state(self) -> GameState:
        """Return a copy to prevent external mutation."""

        return copy.deepcopy(self._state)

    def _legal_mask(self) -> np.ndarray:
        legal = self.legal_actions()
        mask = np.zeros(5, dtype=np.bool_)
        for action in legal:
            mask[int(action)] = True
        return mask
