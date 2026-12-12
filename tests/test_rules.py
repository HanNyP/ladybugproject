"""Tests for scoring, lives and level progression."""


import pytest

from helpers import engine_at
from ladybug.config import GameConfig, RewardConfig
from ladybug.core.rules import level_params
from ladybug.types import Action, GameEvent, ItemType, Vec
from ladybug.ui.hud import hud_lines

FAST_VEGETABLE = GameConfig(vegetable_spawn_delay_ticks=3)


def letter_engine(letter: str, **overrides: object):  # type: ignore[no-untyped-def]
    """Return an engine one step away from the given bonus letter."""

    config = GameConfig(letter_cycle=letter)
    return engine_at("PL..", config, **overrides)


def test_dot_scores_ten_once() -> None:
    """A dot gives 10 points, emits its event and disappears."""

    engine = engine_at()

    result = engine.step(Action.RIGHT)

    assert engine.state.score == 10
    assert result.events == (GameEvent.DOT_EATEN,)
    assert result.reward == 10.0
    assert result.observation.grid[1, 0, 1] == 0
    engine.step(Action.LEFT)
    engine.step(Action.RIGHT)
    assert engine.state.score == 10


def test_heart_multiplier_progresses_and_caps() -> None:
    """Hearts give 100 x1, x2, x3, x5, then stay at x5."""

    engine = engine_at("PHHHHH.")
    scores = []
    for _ in range(5):
        before = engine.state.score
        engine.step(Action.RIGHT)
        scores.append(engine.state.score - before)

    assert scores == [100, 200, 300, 500, 500]
    assert engine.state.multiplier_index == 3


def test_letter_is_recorded_in_every_word_needing_it() -> None:
    """A shared letter counts for SPECIAL and EXTRA."""

    engine = letter_engine("E")

    result = engine.step(Action.RIGHT)

    assert engine.state.special_letters == {"E"}
    assert engine.state.extra_letters == {"E"}
    assert engine.state.score == 500
    assert GameEvent.LETTER_EATEN in result.events


def test_letter_already_taken_only_scores() -> None:
    """A letter already collected does not advance or complete a word."""

    engine = letter_engine("S", special_letters=frozenset("S"))

    result = engine.step(Action.RIGHT)

    assert engine.state.special_letters == {"S"}
    assert engine.state.score == 500
    assert engine.state.lives == 3
    assert GameEvent.EXTRA_LIFE not in result.events


@pytest.mark.parametrize(
    ("letter", "field", "found", "lives"),
    [("X", "extra_letters", "ETRA", 4), ("S", "special_letters", "PECIAL", 6)],
)
def test_completed_word_awards_lives_and_resets(
    letter: str, field: str, found: str, lives: int
) -> None:
    """EXTRA gives one life, SPECIAL three, and the word starts again."""

    engine = letter_engine(letter, **{field: frozenset(found)})

    result = engine.step(Action.RIGHT)

    assert engine.state.lives == lives
    assert getattr(engine.state, field) == frozenset()
    assert GameEvent.EXTRA_LIFE in result.events


def test_special_and_extra_completed_on_the_same_tick() -> None:
    """One shared letter can complete both words at once."""

    engine = letter_engine(
        "A",
        special_letters=frozenset("SPECIL"),
        extra_letters=frozenset("EXTR"),
    )

    result = engine.step(Action.RIGHT)

    assert engine.state.lives == 3 + 3 + 1
    assert result.events.count(GameEvent.EXTRA_LIFE) == 2
    assert engine.state.special_letters == engine.state.extra_letters == frozenset()


def test_vegetable_appears_after_delay_and_freezes() -> None:
    """The vegetable is absent until its timer expires."""

    engine = engine_at("P V  ", FAST_VEGETABLE)

    def vegetables() -> int:
        return sum(i.kind is ItemType.VEGETABLE for i in engine.state.collectibles)

    engine.step(Action.NOOP)
    engine.step(Action.NOOP)
    assert vegetables() == 0
    engine.step(Action.NOOP)
    assert vegetables() == 1

    engine.step(Action.RIGHT)
    result = engine.step(Action.RIGHT)

    assert engine.state.score == 100
    assert engine.state.freeze_ticks == 300
    assert GameEvent.VEGETABLE_EATEN in result.events
    assert GameEvent.ENEMIES_FROZEN in result.events
    engine.step(Action.NOOP)
    assert vegetables() == 0


@pytest.mark.parametrize(("level", "value"), [(1, 100), (3, 300), (9, 500)])
def test_vegetable_value_depends_on_level(level: int, value: int) -> None:
    """The bonus grows with the level and is capped."""

    engine = engine_at("PV  ", FAST_VEGETABLE, level_number=level, level_tick=2)

    engine.step(Action.RIGHT)

    assert engine.state.score == value


def test_skull_costs_a_life_then_respawns() -> None:
    """Death lasts 120 ticks, resets the multiplier and keeps collected items."""

    engine = engine_at(".PS..", multiplier_index=2)
    engine.step(Action.LEFT)

    result = engine.step(Action.RIGHT)
    result = engine.step(Action.RIGHT)

    assert result.events == (GameEvent.PLAYER_DIED,)
    assert result.reward == -100.0
    assert engine.state.lives == 2
    assert engine.state.multiplier_index == 0
    assert engine.legal_actions() == (Action.NOOP,)
    for _ in range(119):
        engine.step(Action.RIGHT)
    assert engine.state.death_ticks == 1
    engine.step(Action.RIGHT)
    assert engine.state.player.position == Vec(24, 8)
    assert engine.state.score == 10
    assert len(engine.state.collectibles) == 2


def test_last_life_ends_the_game() -> None:
    """Losing the last life terminates and freezes the session."""

    engine = engine_at("PS..", lives=1)

    result = engine.step(Action.RIGHT)

    assert result.terminated
    assert result.events == (GameEvent.PLAYER_DIED, GameEvent.GAME_OVER)
    after = engine.step(Action.RIGHT)
    assert after.terminated and after.events == () and after.reward == 0.0


@pytest.mark.parametrize("last", [".", "H"])
def test_level_is_cleared_on_the_last_goal(last: str) -> None:
    """Taking the last dot or heart starts the next level."""

    engine = engine_at(
        "P" + last + "LS",
        multiplier_index=1,
        lives=2,
        special_letters=frozenset("P"),
    )

    result = engine.step(Action.RIGHT)

    state = engine.state
    assert GameEvent.LEVEL_CLEARED in result.events
    assert result.reward >= 1000
    assert state.level == 2
    assert state.params == level_params(engine.config, 2)
    assert state.lives == 2
    assert state.score > 0
    assert "P" in state.special_letters
    assert state.player.position == Vec(8, 8)
    assert len(state.collectibles) == 3


def test_level_not_cleared_while_a_heart_remains() -> None:
    """All dots are not enough."""

    engine = engine_at("P.H")

    result = engine.step(Action.RIGHT)

    assert GameEvent.LEVEL_CLEARED not in result.events
    assert engine.state.level == 1


def test_next_levels_get_harder_up_to_the_limit() -> None:
    """Release interval decreases down to its floor."""

    config = GameConfig()

    assert level_params(config, 2).enemy_release_interval_ticks == 288
    assert level_params(config, 50).enemy_release_interval_ticks == 180


def test_reward_follows_reward_config() -> None:
    """Score scale and tick penalty come from the configuration."""

    config = GameConfig(reward=RewardConfig(score_scale=50, tick_penalty=1))

    assert engine_at(config=config).step(Action.RIGHT).reward == 4.0


def test_best_score_survives_reset() -> None:
    """The session best is kept when a new game starts."""

    engine = engine_at()
    engine.step(Action.RIGHT)

    engine.reset()

    assert engine.state.score == 0
    assert engine.state.best_score == 10


def test_gate_push_is_reported() -> None:
    """Pushing a gate emits its event."""

    engine = engine_at("P.\n..\n---\n..\n..\n---\n-.\n..")

    assert GameEvent.GATE_PUSHED in engine.step(Action.DOWN).events


def test_hud_shows_the_state() -> None:
    """The panel reports score, best, lives, multiplier and level."""

    engine = engine_at(score=120, best_score=900, lives=2, multiplier_index=3)

    assert hud_lines(engine.state, engine.config) == (
        "SCORE 120  TOP 900",
        "VIES 2  x5  NIV 1",
    )
