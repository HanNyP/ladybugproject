"""Deterministic fixed-tick game engine."""

import copy
import random
from dataclasses import dataclass, replace
from pathlib import Path

import numpy as np

from ladybug.config import GameConfig
from ladybug.core import rules
from ladybug.core.enemy_ai import update_enemies
from ladybug.core.events import step_reward
from ladybug.core.maze import Maze
from ladybug.core.movement import ACTION_DIRECTIONS, move_player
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
                state = rules.respawn(state, self.config)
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
            state, enemy_events = self._run_enemies(state, events)
            events += enemy_events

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

    def _run_enemies(
        self,
        state: GameState,
        events: tuple[GameEvent, ...],
    ) -> tuple[GameState, tuple[GameEvent, ...]]:
        """Check contact, move the enemies, then check contact again."""

        over = (GameEvent.PLAYER_DIED, GameEvent.LEVEL_CLEARED)
        if any(event in events for event in over):
            return state, ()
        state, hit = rules.check_collision(state, self.config)
        if hit:
            return state, hit
        state, released = update_enemies(state, self.config, self._rng)
        state, hit = rules.check_collision(state, self.config)
        return state, released + hit

    def legal_actions(self) -> tuple[Action, ...]:
        """Return actions that can alter the current state."""

        actions: list[Action] = [Action.NOOP]
        if self._state.game_over or self._state.death_ticks > 0:
            return tuple(actions)
        # Un reste plein garantit qu'au moins un pas est tenté.
        player_now = replace(
            self._state.player, movement_remainder=self.config.speed_divisor
        )
        for action in (
            Action.UP,
            Action.DOWN,
            Action.LEFT,
            Action.RIGHT,
        ):
            player, gates = move_player(
                player_now,
                self._state.maze,
                self._state.gates,
                self._state.enemies,
                action,
                self.config,
            )
            moved = player.position != player_now.position
            if player.direction is ACTION_DIRECTIONS[action] and (
                moved or gates != self._state.gates
            ):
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
        """Return an independent copy of the state and random generator."""

        return replace(copy.deepcopy(self._state), rng_state=self._rng.getstate())

    def restore(self, state: GameState) -> None:
        """Restore a copied game state."""

        if state.rng_state is not None:
            self._rng.setstate(state.rng_state)
        self._state = replace(copy.deepcopy(state), rng_state=None)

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
