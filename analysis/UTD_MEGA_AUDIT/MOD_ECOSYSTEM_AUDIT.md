# Mod Ecosystem Audit

This audit continues `analysis/UTD_MOD_AUDIT/mod_ecosystem_audit.md`, which is preserved unchanged. Its findings remain: artifacts are present locally but actual loaded profile is unverified; `assets/` metadata is not a loader report; there are no detected direct UTD source references/adapters for Scriptor, Spell Library, MobAwareness, Nox, Mob AI Tweaks or JustQuests. UTD does have native Fabric inputs and direct Baritone research-player adapters.

## System recommendations

| Objective | Candidates | Current evidence | Recommendation |
|---|---|---|---|
| One primary magic system | Scriptor 1.2.1-1.20.4; The Spell Library 1.0.8 | Scriptor artifact contains spell/tome data; Spell Library contains spell classes/registry/ticking and ritual classes. Loader dependency relation and public supported API are not verified from local metadata alone. | **No final selection.** Treat Scriptor as provisional primary candidate and determine whether Spell Library is its dependency before choosing. Avoid loading two independent magic systems until relationship is clear. |
| One primary external AI system | MobAwareness 1.0.0, Nox 2.7.1+1.20.4, Mob AI Tweaks 1.6.4 | Local metadata/JARs; no direct UTD references. API overlap, performance, licenses and maintenance not established. | **No selection.** Require exact APIs, dependency graph, loaded profile, compatibility and measured overhead. UTD’s own mob conditioning is not an external mod. |
| Quest system | JustQuests 0.5.3 | Local metadata and nested Fabric Permissions API; no UTD integration | Optional/defer. Only consume explicit quest events through validated event sink if they improve experiments. |
| Infrastructure | Fabric API 0.97.3 asset vs build declaration 0.92.1; Architectury 11.1.17 | UTD source imports Fabric APIs. Asset/build version mismatch is visible. Architectury has no detected UTD direct calls. | Fabric API is required infrastructure; reconcile artifact provenance. Architectury is dependency-only unless a chosen mod requires it. |
| Player control | Baritone API referenced from gradle property and adapters | UTD source has navigation/mining/build adapters and runtime availability checks; test_server contains candidate jar | Keep solely as controlled player-action instrument, not as an ecological simulator. |

No online maintenance/licence audit was performed; those properties remain unknown. No mods were installed, removed or configured. The machine-readable map is `MOD_INTEGRATION_MATRIX.csv`.
