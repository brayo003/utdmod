#!/usr/bin/env python3
"""
Phase 2.2 test-profile generator for Mob AI Tweaks (MAT) 1.6.4.

Mechanism (verified by bytecode inspection of com/notunanancyowen/MobAITweaks):
  * The config file is <gameDir>/config/mob-ai-tweaks/general_config.txt
  * A line "key=false" adds "key" to MAT's internal disabledFeatures list.
  * getModConfigValue(key) returns TRUE unless the key is in disabledFeatures.
  * An EMPTY config therefore enables EVERY feature (all booleans default true).
  * Integer keys (e.g. pillager_crossbow_range) are read via
    configIntegers.getOrDefault(key, default) and ignore disabledFeatures.

Therefore every profile below writes ALL keys explicitly so that no feature is
left to an implicit default.
"""
import os

HERE = os.path.dirname(os.path.abspath(__file__))

# Default blob exactly as emitted/persisted by MAT 1.6.4 on first run.
DEFAULTS = [
    ("allay_rework", "true"),
    ("blaze_extra_fireballs_count", "0"),
    ("blazes_strafe_when_shooting", "true"),
    ("bosses_enrage", "true"),
    ("bosses_announce_spawn_and_death", "true"),
    ("burn_and_freeze_visual_effects", "true"),
    ("chickens_flee_from_mobs", "true"),
    ("chickens_shed_feathers", "true"),
    ("chickens_shed_feather_chance", "50"),
    ("creeper_explosions_rework", "true"),
    ("disable_golem_infighting", "true"),
    ("drowned_rework", "true"),
    ("drowned_swimming_animation", "true"),
    ("enchantments_from_mod", "true"),
    ("ender_dragon_healing_rework", "true"),
    ("ender_dragon_rework", "true"),
    ("elder_guardians_are_bosses", "true"),
    ("elder_guardians_boss_armor", "8"),
    ("elder_guardians_boss_health", "150"),
    ("evokers_cast_fireball", "true"),
    ("evokers_cast_fireball_cooldown", "20"),
    ("ghasts_cry_tears", "true"),
    ("ghasts_cry_tears_cooldown", "60"),
    ("hostile_mobs_can_escape_boats", "true"),
    ("hostile_mobs_can_sit", "true"),
    ("hostile_mobs_sitting_can_be_startled", "true"),
    ("husks_can_burrow", "true"),
    ("illagers_and_zombie_villagers_fight", "true"),
    ("illagers_use_boats", "true"),
    ("line_of_sight_rework", "true"),
    ("melee_mobs_jump_to_reach", "true"),
    ("phantom_rework", "true"),
    ("phantoms_become_hostile_size", "3"),
    ("phantoms_from_spawner_always_attack", "true"),
    ("pillager_crossbow_range", "15"),
    ("pillagers_eat_food", "true"),
    ("pillagers_can_melee_attack", "true"),
    ("pillagers_use_modded_crossbows", "true"),
    ("ranged_mobs_reposition", "true"),
    ("ranged_mobs_use_guns", "true"),
    ("ravagers_are_minibosses", "true"),
    ("ravager_special_attacks", "true"),
    ("ravager_special_attack_cooldown", "180"),
    ("skeleton_babies", "true"),
    ("skeleton_horsemen", "true"),
    ("skeleton_sniper_AI", "true"),
    ("skeleton_special_attacks", "true"),
    ("skeleton_special_attack_cooldown", "200"),
    ("skeleton_strafe_speed_buff", "true"),
    ("skeletons_can_convert_to_wither", "true"),
    ("skeletons_use_modded_bows", "true"),
    ("sneak_to_approach_animals", "true"),
    ("sniffer_announces_biome_find", "true"),
    ("sniffer_announces_block_find", "true"),
    ("sniffer_rework", "true"),
    ("snow_golem_rework", "true"),
    ("snow_golem_pumpkin_can_be_returned", "true"),
    ("snow_golem_armor_if_it_has_pumpkin", "10"),
    ("snow_golem_accuracy_when_no_pumpkin", "2"),
    ("stray_special_attacks", "true"),
    ("stray_special_attack_cooldown", "120"),
    ("throwable_fire_charges", "true"),
    ("undead_horses_burn_in_day", "true"),
    ("vex_rework", "true"),
    ("villagers_eat_food", "true"),
    ("villagers_have_special_roles", "true"),
    ("wardens_get_stunned_by_bells", "true"),
    ("wither_death_animation", "true"),
    ("wither_rework", "true"),
    ("wither_boss_armor", "12"),
    ("wither_boss_follow_range", "120"),
    ("wither_boss_health", "300"),
    ("wither_skeleton_special_attacks", "true"),
    ("wither_skeleton_special_attack_cooldown", "200"),
    ("wither_skeletons_with_bows_chance", "10"),
    ("zombie_dads_from_bedrock", "true"),
    ("zombie_leader_rework", "true"),
    ("zombie_pigmen_can_use_crossbows", "true"),
    ("zombie_pigmen_with_crossbows_chance", "20"),
    ("zombie_villager_special_attacks", "true"),
]

INT_KEYS = {
    "blaze_extra_fireballs_count", "chickens_shed_feather_chance",
    "elder_guardians_boss_armor", "elder_guardians_boss_health",
    "evokers_cast_fireball_cooldown", "ghasts_cry_tears_cooldown",
    "phantoms_become_hostile_size", "pillager_crossbow_range",
    "ravager_special_attack_cooldown", "skeleton_special_attack_cooldown",
    "snow_golem_armor_if_it_has_pumpkin", "snow_golem_accuracy_when_no_pumpkin",
    "stray_special_attack_cooldown", "wither_boss_armor",
    "wither_boss_follow_range", "wither_boss_health",
    "wither_skeleton_special_attack_cooldown", "wither_skeletons_with_bows_chance",
    "zombie_pigmen_with_crossbows_chance",
}

# Boolean feature groups for the L2 isolation profiles.
GROUP_HOSTILE = {
    "allay_rework", "blazes_strafe_when_shooting", "bosses_announce_spawn_and_death",
    "bosses_enrage", "creeper_explosions_rework", "drowned_rework",
    "drowned_swimming_animation", "elder_guardians_are_bosses", "ender_dragon_healing_rework",
    "ender_dragon_rework", "evokers_cast_fireball", "ghasts_cry_tears",
    "hostile_mobs_can_escape_boats", "hostile_mobs_can_sit",
    "hostile_mobs_sitting_can_be_startled", "husks_can_burrow",
    "illagers_and_zombie_villagers_fight", "illagers_use_boats", "phantom_rework",
    "phantoms_from_spawner_always_attack", "ravagers_are_minibosses",
    "ravager_special_attacks", "skeleton_babies", "skeleton_horsemen",
    "skeleton_sniper_AI", "skeleton_special_attacks", "skeleton_strafe_speed_buff",
    "skeletons_can_convert_to_wither", "stray_special_attacks", "throwable_fire_charges",
    "undead_horses_burn_in_day", "vex_rework", "wardens_get_stunned_by_bells",
    "wither_death_animation", "wither_rework", "wither_skeleton_special_attacks",
    "zombie_dads_from_bedrock", "zombie_leader_rework",
    "zombie_pigmen_can_use_crossbows", "zombie_villager_special_attacks",
}
GROUP_TARGETING = {
    "line_of_sight_rework", "melee_mobs_jump_to_reach", "ranged_mobs_reposition",
    "ranged_mobs_use_guns", "pillagers_can_melee_attack",
    "skeletons_use_modded_bows", "pillagers_use_modded_crossbows",
}
GROUP_MOVEMENT = {
    # No gated boolean controls MoveControl/BodyControl; see profile L2c notes.
    "melee_mobs_jump_to_reach", "ranged_mobs_reposition",
}
GROUP_PASSIVE = {
    "chickens_flee_from_mobs", "chickens_shed_feathers", "sneak_to_approach_animals",
}
GROUP_VILLAGER = {
    "villagers_eat_food", "villagers_have_special_roles",
}

HEADER = (
    "# MAT 1.6.4 test profile: {name}\n"
    "# Generated by Phase 2.2. Every key is explicit; a key set to 'false' is\n"
    "# added to MAT's disabledFeatures list. Integer keys carry numeric defaults.\n"
)


def render(name, enabled_booleans):
    lines = [HEADER.format(name=name)]
    for key, default in DEFAULTS:
        if key in INT_KEYS:
            lines.append(f"{key}={default}")
        else:
            val = "true" if key in enabled_booleans else "false"
            lines.append(f"{key}={val}")
    return "\n".join(lines) + "\n"


def write(profile, enabled):
    d = os.path.join(HERE, profile)
    os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, "general_config.txt"), "w") as fh:
        fh.write(render(profile, enabled))


# L1: restricted coexistence -> every gated boolean disabled.
write("L1", set())

# L2a..L2e: L1 baseline + exactly one group enabled.
write("L2a", GROUP_HOSTILE)
write("L2b", GROUP_TARGETING)
write("L2c", GROUP_MOVEMENT)
write("L2d", GROUP_PASSIVE)
write("L2e", GROUP_VILLAGER)

# L2all: for reference only, everything enabled (== an empty MAT config).
write("L2all", {k for k, _ in DEFAULTS if k not in INT_KEYS})

print("generated profiles under", HERE)
