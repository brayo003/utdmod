# LIVE_COMPATIBILITY_TEST_PLAN.md

Purpose: define the **exact** live Minecraft tests that must pass before either third-party mod may be adopted on top of UTD's General Mobs Phase 1.
Nothing in this document was executed. All items are `[UNTESTED]`.

Tag legend: `[VERIFIED]` · `[DOCUMENTED]` · `[INFERRED]` · `[UNTESTED]`.

---

## 0. Environment and prerequisites

- Instance: the authoritative UTD instance `/home/lenovo/.minecraft/instances/utd` (per project memory). Do **not** guess the instance path; confirm by artifact inspection. `[VERIFIED — project memory]`
- Before each configuration, record: full mod list, the exact Fabric Loader version installed at runtime, and SHA-256 of every mod JAR (`sha256sum`). `[UNTESTED]`
- UTD General Mobs must be **enabled** for B/C/D: `mob_conditioning_enabled=true` in `utd-mod-config.properties`. Record the file hash before/after. `[VERIFIED]` (default is `false`).
- Use `/tp` between test areas during controlled sessions (never walk between areas) to avoid baseline interference. `[VERIFIED — project memory]`
- Every test area must include `/utdexp diag add` and `/utdexp anchor` neighborhood snapshots. `[VERIFIED — project memory]`
- Prefer one-shot Python RCON scripts with step counters and timers for visibility during long batteries. `[DOCUMENTED — project memory]`
- Standard experiment protocol per area: 1 min idle → 1–2 min burst → 3 min sustained mining → 3 min recovery. `[DOCUMENTED — project memory]`

Test matrix order (each row is an independent session; do not combine stages):

| Session | Mods installed | Purpose |
|---------|----------------|---------|
| L0 | UTD only | baseline A |
| L1 | UTD + Mob AI Tweaks (defaults) | observe raw overlap |
| L2 | UTD + Mob AI Tweaks (villager toggles off) | intended C |
| L3 | UTD + MobAwareness (all features on) | observe raw conflict |
| L4 | UTD + MobAwareness (overlap features off for zombie/skeleton) | mitigated B |
| L5 | UTD + both (only if L2 and L4 both pass) | compounded |

---

## 1. Gate tests (must pass before any behavioural test)

| ID | Test | Pass criterion | Applies to |
|----|------|----------------|-----------|
| G-01 | **Loader acceptance.** Start the server; confirm Fabric Loader does not reject any mod. | Server reaches "Done"; both mods listed as loaded; no `requires fabricloader >=…` error. | B, C |
| G-02 | **Dependency satisfaction.** Confirm `fabric-api` present and matches MAT's `fabric-api: *`. | No missing-dependency halt. | C |
| G-03 | **Mixin application.** Confirm no mixin apply failures for `mobawareness.mixins.json` / `mob-ai-tweaks.mixins.json` and for `utdmod.mixins.json`. | Zero mixin errors; UTD's `SpawnHelperMixin` still applies. | B, C |
| G-04 | **Startup clean.** Scan server log for exceptions attributable to either mod or UTD. | Zero `Exception`/`mixin` errors referencing the mods. | B, C |
| G-05 | **Load-order independence.** Confirm results are unchanged across two cold starts. | Same mod list/loader hashes; identical startup outcome. | B, C |

If G-01 fails (loader floor unmet), stop: the combination is `BLOCKED` at load time. `[INFERRED]` this is the most likely outcome for MobAwareness.

---

## 2. UTD-invariant preservation tests (the core of this plan)

These test that UTD's design invariants survive the third-party mods. They are the tests that decide adoption.

| ID | UTD invariant | Test | Pass criterion |
|----|---------------|------|----------------|
| I-01 | Vanilla-target authority — UTD never sets/clears targets | With a conditioned zombie/skeleton, record target changes over 5 min via diagnostics/log; verify the mob keeps vanilla target decisions. | No target write attributable to UTD; vanilla aggro behaviour unchanged. |
| I-02 | Attribute-modifier lifecycle — fixed UUIDs, added/removed correctly | Read `GENERIC_MOVEMENT_SPEED`/`GENERIC_ATTACK_SPEED`/`GENERIC_FOLLOW_RANGE` modifier list for a conditioned mob during engage → recover. | Exactly one UTD modifier per attribute while engaged; **removed** after recovery; no duplicate/leaked modifiers; values within caps (`+0.15` speed, `+0.5` attack, `+12` follow). |
| I-03 | Navigation edge policy — write only on edge or idle | Instrument navigation writes (metrics) vs vanilla path state during a conditioning burst. | Write count small and bounded; UTD never overwrites a non-idle vanilla path. |
| I-04 | Hysteresis — no flip-flop at the band boundary | Hold a channel near a threshold; observe band engagement. | No oscillation; state changes only across enter/exit bands; NaN retains state. |
| I-05 | Five-tick cadence preserved | Confirm conditioning work occurs only on the `tickCounter % 5 == 0` step via metrics timestamps. | All UTD conditioning activity falls on 5-tick boundaries. |
| I-06 | Villager ownership — General Mobs layer skips villagers | Confirm no UTD General Mobs navigation/attribute writes to villagers. | Only `VillageActuator` (id `village`) writes villager state within UTD. |
| I-07 | Telemetry observability — conditioning is purely observational | Toggle `mob_conditioning_enabled` off; compare field evolution. | Field/telemetry output identical with conditioning off (no forced field change). |
| I-08 | No stale state after unload | Unload (or kill) a conditioned mob, then reload area. | Latch key removed on `ENTITY_UNLOAD`; no residual modifiers on the new entity. |

**I-02, I-03, I-06 are the decisive tests** for the two mods' headline conflicts:
- If MobAwareness causes **extra navigation writes** to appear in UTD's metrics window (I-03) or makes a mob ignore a UTD corridor target, that evidences conflict M2. `[UNTESTED]`
- If Mob AI Tweaks' villager goals move a villager that `VillageActuator` also commands (I-06), that evidences conflict T7. `[UNTESTED]`

---

## 3. Behavioural-observation tests (per combination)

| ID | Observation | Combination | What to record |
|----|-------------|-------------|----------------|
| B-01 | Do monsters investigate player mining/placing/sprinting? | B, D | Time-to-approach after each sound type; whether conditioned zombie/skeleton behaviour visibly changes. |
| B-02 | Do monsters seek artificial light? | B, D | Whether monsters abandon vanilla idling to path to player light sources. |
| B-03 | Nightly base approach? | B, D | Whether monsters converge on a player-occupied base at night. |
| B-04 | Villager movement source | C, D | With villager toggles ON then OFF, observe who moves villagers (`VillageActuator` trade/migrate vs MAT goals). |
| B-05 | Passive flee vs sneak | C, D | Does a sneaking player stop cow/sheep/pig fleeing under UTD stress? (MAT `sneak_to_approach_animals`.) |
| B-06 | Target range change | C, D | Observe aggro distance for a sneaking/invisible player with UTD follow-range modifiers active. |
| B-07 | Zombie/skeleton goal stack | C, D | Confirm zombie sit-down and skeleton shoot changes occur; assess whether UTD conditioning is still visible. |

---

## 4. Performance tests

| ID | Test | Pass criterion |
|----|------|----------------|
| P-01 | MSPT, idle, N mobs loaded | Compare L0 vs L1/L2/L3/L4; no regression beyond the agreed budget. Distinguish idle/active distributions (startup spikes expected). |
| P-02 | MSPT during sustained mining (3 min) | No sustained regression vs L0. |
| P-03 | Mob-tick cost proxy | Record entity tick time / entity counts; MobAwareness' per-tick goals and MAT's movement rewrite should not push MSPT beyond budget. |
| P-04 | `MobConditioningMetrics` snapshot | UTD's own counters (evaluated/conditioned/modifier writes/nav writes/max duration) comparable to L0. |

> Performance gates require live MSPT data; without it they remain `NOT EXERCISED`. Do not mark PASS from code inspection.

---

## 5. Persistence / shutdown tests

| ID | Test | Pass criterion |
|----|------|----------------|
| S-01 | Save atomicity | After normal shutdown, NBT matches final telemetry snapshots (`temp → force → atomic move`). |
| S-02 | Reload consistency | Restart; conditioned mobs re-derive conditioning idempotently; no duplicate modifiers; latch not persisted (in-memory only by design). |
| S-03 | No cross-mod persistence coupling | Confirm neither mod mutates UTD's persisted substrate/NBT in a way that changes field evolution. |

---

## 6. Attribution / isolation requirements

1. Run **L0 first** and keep its telemetry/logs as the reference for every comparison.
2. Run **L1/L2 before L3/L4**; do not run two unknown mods together until each has passed alone.
3. For any observed anomaly, require a **paired A/B** run (with/without the mod) before attributing causality.
4. Do not walk between test areas; `/tp` only. Snapshot neighborhoods with `/utdexp diag add` + `/utdexp anchor`.

---

## 7. Exit criteria

| Outcome | Condition |
|---------|-----------|
| **Adopt Mob AI Tweaks (restricted)** | G-01..G-05 pass; I-01..I-08 pass; B-04/B-05/B-07 show no UTD-invariant breach; P-01..P-04 within budget. Villager toggles disabled. |
| **Reject Mob AI Tweaks** | Any UTD invariant breached (esp. I-06 villager ownership) or performance regression beyond budget. |
| **Adopt MobAwareness** | Not expected; would require G-01 pass (loader ≥0.19.3) **and** I-01/I-03/I-05 pass with its features enabled, i.e. evidence it does *not* add a competing goal+nav layer for UTD species. |
| **Reject MobAwareness** | Default expectation: loader floor unmet (G-01) and/or I-03/I-05 show competing navigation writes. |
| **Do not adopt either** | Acceptable and the current recommendation until the above evidence exists. |

---

## 8. Explicit non-claims

This plan does **not** claim any runtime compatibility. Every test above is `[UNTESTED]`. Per task constraints, no combination may be declared compatible merely because its `fabric.mod.json` supports Fabric 1.20.4.
