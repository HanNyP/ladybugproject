"""Frozen gameplay configuration for the Ladybug game."""

from dataclasses import dataclass, field


@dataclass(frozen=True, slots=True)
class RewardConfig:
    """Rewards and penalties returned by the engine step."""

    # TODO(validate): pourcentage du score gagné converti en récompense.
    score_scale: int = 100
    death_penalty: int = 100
    level_cleared_bonus: int = 1000
    tick_penalty: int = 0


@dataclass(frozen=True, slots=True)
class LevelParams:
    """Difficulty parameters for one level."""

    level: int = 1
    enemy_release_interval_ticks: int = 300
    enemy_base_speed: int = 3
    enemy_level_speed_bonus: int = 1
    enemy_time_speed_bonus: int = 1
    enemy_speed_margin: int = 1
    chase_ticks: int = 300
    patrol_ticks: int = 300


@dataclass(frozen=True, slots=True)
class GameConfig:
    """Complete initial gameplay configuration."""

    cell_size: int = 16
    logical_fps: int = 60
    turn_assist_tolerance: int = 4

    # TODO(validate): vitesse provisoire du joueur en sous-unités par tick.
    player_speed_subunits_per_tick: int = 4
    # TODO(validate): vitesse provisoire des ennemis en sous-unités par tick.
    enemy_speed_subunits_per_tick: int = 3

    # TODO(validate): les vitesses sont en « 1/speed_divisor » de sous-unité par tick.
    speed_divisor: int = 4
    # TODO(validate): distance (Manhattan) sous laquelle un ennemi touche le joueur.
    collision_distance: int = 8
    # TODO(validate): accélération des ennemis toutes les 30 secondes.
    enemy_time_speed_interval_ticks: int = 1800
    enemy_strategies: tuple[str, ...] = ("chase", "intercept", "random", "chase")
    # TODO(validate): anticipation de l'interception et poids du hasard.
    intercept_lookahead_cells: int = 4
    random_best_weight: int = 3

    initial_lives: int = 3
    # TODO(validate): durée provisoire de la séquence de mort.
    death_sequence_ticks: int = 120
    multiplier_reset_on_death: bool = True

    dot_score: int = 10
    heart_score: int = 100
    heart_multipliers: tuple[int, ...] = (1, 2, 3, 5)
    # TODO(validate): ordre d'apparition des lettres, repris d'un niveau à l'autre.
    letter_cycle: str = "SPECIALXTR"

    special_word: str = "SPECIAL"
    extra_word: str = "EXTRA"
    # TODO(validate): aucun score de lettre n'était donné dans les règles initiales.
    letter_score: int = 500
    extra_life_award: int = 1
    special_life_award: int = 3

    # TODO(validate): apparition provisoire après trois ennemis relâchés.
    vegetable_release_enemy_count: int = 3
    # TODO(validate): délai d'apparition (équivaut à trois relâchements d'ennemis).
    vegetable_spawn_delay_ticks: int = 900
    # TODO(validate): durée provisoire de gel après la prise du légume.
    vegetable_freeze_ticks: int = 300
    # TODO(validate): valeurs provisoires du bonus selon le niveau.
    vegetable_values: tuple[int, ...] = (100, 200, 300, 400, 500)

    skull_kills_player: bool = True
    enemies_affected_by_skulls: bool = False

    # TODO(validate): intervalle provisoire de relâchement des ennemis.
    enemy_release_interval_ticks: int = 300
    enemy_release_interval_min_ticks: int = 180
    enemy_release_interval_level_decrease: int = 12
    enemy_level_speed_bonus: int = 1
    enemy_time_speed_bonus: int = 1
    enemy_player_speed_margin: int = 1

    # TODO(validate): durées provisoires des phases de poursuite et de patrouille.
    chase_ticks: int = 300
    patrol_ticks: int = 300

    level_params: tuple[LevelParams, ...] = field(
        default_factory=lambda: (LevelParams(),)
    )
    max_ticks_per_episode: int | None = None
    reward: RewardConfig = field(default_factory=RewardConfig)
