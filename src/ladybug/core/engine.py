"""Deterministic fixed-tick game engine."""

import copy
import random
from dataclasses import dataclass, replace
from pathlib import Path

import numpy as np

from ladybug.config import GameConfig
from ladybug.core import rules
from ladybug.core.events import step_reward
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
            / "level_02.txt"
        )
        self._level_path = Path(level_path) if level_path is not None else default_level
        self._state = GameState.from_maze(Maze.load(self._level_path), self.config)

    def reset(self, seed: int | None = None) -> Observation:
        """Reset the session and optionally reseed its random generator."""

        if seed is not None:
            self._rng.seed(seed)
        maze = Maze.load(self._level_path)
        # Le meilleur score survit aux remises à zéro de la session.
        self._state = replace(
            GameState.from_maze(maze, self.config),
            best_score=self._state.best_score,
        )
        return make_observation(self._state, self._legal_mask())

    def step(self, action: Action) -> StepResult:
        """Advance exactly one fixed tick."""

        previous = self._state
        state = replace(previous, tick=previous.tick + 1)
        events: tuple[GameEvent, ...] = ()

        if previous.game_over:
            pass
        elif previous.death_ticks > 0:
            state = replace(state, death_ticks=previous.death_ticks - 1)
            if state.death_ticks == 0:
                state = rules.respawn(state)
        else:
            player, gates = move_player(
                previous.player,
                previous.maze,
                previous.gates,
                previous.enemies,
                action,
                self.config,
            )
            if gates != previous.gates:
                events = (GameEvent.GATE_PUSHED,)
            state = replace(state, player=player, gates=gates)
            state, rule_events = rules.apply_rules(state, self.config)
            events += rule_events

        self._state = state
        reward = (
            0.0
            if previous.game_over
            else step_reward(events, state.score - previous.score, self.config.reward)
        )
        truncated = (
            self.config.max_ticks_per_episode is not None
            and state.tick >= self.config.max_ticks_per_episode
        )

        return StepResult(
            observation=make_observation(self._state, self._legal_mask()),
            reward=reward,
            terminated=state.game_over,
            truncated=truncated,
            events=events,
            info={"tick": self._state.tick},
        )

    def legal_actions(self) -> tuple[Action, ...]:
        """Return actions that can alter the current state."""

        actions: list[Action] = [Action.NOOP]
        if self._state.game_over or self._state.death_ticks > 0:
            return tuple(actions)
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
