"""Scoring, lives and level progression, without pygame."""

from dataclasses import replace

from ladybug.config import GameConfig, LevelParams
from ladybug.core.entities import CollectibleState, PlayerState
from ladybug.core.state import GameState, cell_center, home_enemies
from ladybug.types import GameEvent, ItemType, Vec

Outcome = tuple[GameState, tuple[GameEvent, ...]]


def level_params(config: GameConfig, level: int) -> LevelParams:
    """Return the difficulty of a level, extrapolating past the listed ones."""

    listed = config.level_params
    if level <= len(listed):
        return listed[level - 1]
    last = listed[-1]
    extra = level - len(listed)
    return replace(
        last,
        level=level,
        enemy_release_interval_ticks=max(
            config.enemy_release_interval_min_ticks,
            last.enemy_release_interval_ticks
            - extra * config.enemy_release_interval_level_decrease,
        ),
        enemy_base_speed=min(
            config.player_speed_subunits_per_tick + config.enemy_player_speed_margin,
            last.enemy_base_speed + extra * config.enemy_level_speed_bonus,
        ),
    )


def player_cell(state: GameState) -> Vec:
    """Return the grid cell occupied by the player."""

    return Vec(
        state.player.position.x // state.cell_size,
        state.player.position.y // state.cell_size,
    )


def vegetable_value(config: GameConfig, level: int) -> int:
    """Return the vegetable bonus for a level, capped at the last value."""

    return config.vegetable_values[min(level, len(config.vegetable_values)) - 1]


def _spawn_vegetable(state: GameState, config: GameConfig) -> GameState:
    if state.vegetable_spawned or state.level_tick < config.vegetable_spawn_delay_ticks:
        return state
    maze = state.maze
    # Sans « V », le légume apparaît dans la boîte centrale.
    position = (
        maze.vegetable_position
        if maze.in_bounds(maze.vegetable_position)
        else maze.enemy_box
    )
    if not maze.in_bounds(position):
        return state
    vegetable = CollectibleState(position, ItemType.VEGETABLE)
    return replace(
        state,
        collectibles=(*state.collectibles, vegetable),
        vegetable_spawned=True,
    )


def _collect_letter(state: GameState, letter: str, config: GameConfig) -> Outcome:
    """Record a letter in every word that needs it and reward completed words."""

    events = [GameEvent.LETTER_EATEN]
    lives = state.lives
    progress: list[frozenset[str]] = []
    for word, found, award in (
        (config.special_word, state.special_letters, config.special_life_award),
        (config.extra_word, state.extra_letters, config.extra_life_award),
    ):
        if letter in word:
            found = found | {letter}
        if found >= set(word):
            lives += award
            events.append(GameEvent.EXTRA_LIFE)
            found = frozenset()
        progress.append(found)

    state = replace(
        state,
        lives=lives,
        special_letters=progress[0],
        extra_letters=progress[1],
    )
    return state, tuple(events)


def _lose_life(state: GameState, config: GameConfig) -> Outcome:
    lives = state.lives - 1
    state = replace(
        state,
        lives=lives,
        game_over=lives <= 0,
        death_ticks=config.death_sequence_ticks if lives > 0 else 0,
        multiplier_index=(
            0 if config.multiplier_reset_on_death else state.multiplier_index
        ),
    )
    events: tuple[GameEvent, ...] = (GameEvent.PLAYER_DIED,)
    if state.game_over:
        events += (GameEvent.GAME_OVER,)
    return state, events


def respawn(state: GameState, config: GameConfig) -> GameState:
    """Reset positions and enemy timers; collected items stay collected."""

    start = cell_center(state.maze.player_start, state.cell_size)
    return replace(
        state,
        player=PlayerState(start),
        enemies=home_enemies(state.maze, config),
        enemy_tick=0,
        freeze_ticks=0,
    )


def check_collision(state: GameState, config: GameConfig) -> Outcome:
    """Take a life when a released enemy touches the player, even frozen."""

    player = state.player.position
    for enemy in state.enemies:
        gap = abs(enemy.position.x - player.x) + abs(enemy.position.y - player.y)
        if enemy.released and gap < config.collision_distance:
            return _lose_life(state, config)
    return state, ()


def _collect(state: GameState, item: CollectibleState, config: GameConfig) -> Outcome:
    """Apply the effect of one collected item."""

    score = state.score
    if item.kind is ItemType.DOT:
        score += config.dot_score
        return replace(state, score=score), (GameEvent.DOT_EATEN,)
    if item.kind is ItemType.HEART:
        score += config.heart_score * config.heart_multipliers[state.multiplier_index]
        index = min(state.multiplier_index + 1, len(config.heart_multipliers) - 1)
        state = replace(state, score=score, multiplier_index=index)
        return state, (GameEvent.HEART_EATEN,)
    if item.kind is ItemType.LETTER and item.letter is not None:
        state = replace(state, score=score + config.letter_score)
        return _collect_letter(state, item.letter, config)
    if item.kind is ItemType.VEGETABLE:
        state = replace(
            state,
            score=score + vegetable_value(config, state.level),
            freeze_ticks=config.vegetable_freeze_ticks,
        )
        return state, (GameEvent.VEGETABLE_EATEN, GameEvent.ENEMIES_FROZEN)
    if item.kind is ItemType.SKULL and config.skull_kills_player:
        return _lose_life(state, config)
    return state, ()


def next_level(state: GameState, config: GameConfig) -> GameState:
    """Start the following level, keeping score, lives, letters and multiplier."""

    level = state.level + 1
    fresh = GameState.from_maze(state.maze, config, level)
    return replace(
        fresh,
        score=state.score,
        best_score=state.best_score,
        lives=state.lives,
        multiplier_index=state.multiplier_index,
        special_letters=state.special_letters,
        extra_letters=state.extra_letters,
        tick=state.tick,
        params=level_params(config, level),
    )


def apply_rules(state: GameState, config: GameConfig) -> Outcome:
    """Apply one tick of rules after the player has moved."""

    state = replace(
        state,
        level_tick=state.level_tick + 1,
        freeze_ticks=max(0, state.freeze_ticks - 1),
    )
    state = _spawn_vegetable(state, config)

    cell = player_cell(state)
    picked = [item for item in state.collectibles if item.position == cell]
    if not picked:
        return state, ()

    state = replace(
        state,
        collectibles=tuple(
            item for item in state.collectibles if item.position != cell
        ),
    )
    events: list[GameEvent] = []
    for item in picked:
        state, new_events = _collect(state, item, config)
        events.extend(new_events)

    state = replace(state, best_score=max(state.best_score, state.score))

    goals = (ItemType.DOT, ItemType.HEART)
    took_goal = any(item.kind in goals for item in picked)
    if took_goal and not any(item.kind in goals for item in state.collectibles):
        events.append(GameEvent.LEVEL_CLEARED)
        state = next_level(state, config)
    return state, tuple(events)
