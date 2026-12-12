"""Game events and the rewards derived from them."""

from ladybug.config import RewardConfig
from ladybug.types import GameEvent


def step_reward(
    events: tuple[GameEvent, ...],
    score_delta: int,
    config: RewardConfig,
) -> float:
    """Return the reward of one tick from its score gain and events."""

    reward = score_delta * config.score_scale // 100 - config.tick_penalty
    reward -= config.death_penalty * events.count(GameEvent.PLAYER_DIED)
    reward += config.level_cleared_bonus * events.count(GameEvent.LEVEL_CLEARED)
    return float(reward)
