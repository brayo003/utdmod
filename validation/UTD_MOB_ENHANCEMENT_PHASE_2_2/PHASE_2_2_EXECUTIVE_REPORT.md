# UTD General Mobs — Phase 2.2 Executive Report
## Alternative Candidate Closure, Controlled Environment Provisioning and Instrumentation

**Date:** 2026-11-18
**Status: PHASE 2.2 COMPLETE — Ready for Phase 2.3 runtime campaign**

---

## Candidate comparison (Gate A)

**Result: MAT PREFERRED. Nox retained as separate profile candidate.**

Both Nox 2.7.1+1.20.4 and MAT 1.6.4 are technically compatible with the test environment (Fabric Loader 0.18.1, MC 1.20.4). Both carry an identical, unavoidable residual risk: an unconditional `MoveControlMixin` that cannot be disabled via their respective configuration systems.

**Why MAT is preferred for the initial campaign:**
1. No additional dependency — MAT requires only Fabric API (already installed). Nox requires midnightlib >=1.4.1, introducing an extra provisioning variable.
2. Prior audit in Phase 2.1 — MAT's mixin list and config keys were already fully documented. L1 results can be compared directly against the Phase 2.1 audit predictions.
3. Configuration system (plain text) is fully enumerated from bytecode. Every key was extracted and verified.

**Why Nox is not discarded:**
Nox does not modify passive animals (no ChickenEntityMixin) and does not modify villagers (no VillagerEntityMixin). This makes Nox the superior candidate for separate L2d/L2e passive-animal and villager experiments. Nox profiles are preserved and documented. Nox is not installed alongside MAT in the initial campaign.

---

## Test instance (Gate B)

Instance: `/home/lenovo/.minecraft/instances/utd-general-mobs-test/`
- Minecraft 1.20.4 ✅
- Fabric Loader 0.18.1 ✅
- Fabric API 0.97.3+1.20.4 installed ✅
- UTD test JAR installed ✅
- MAT staged (not in mods/ yet — moved before L1 run) ✅
- MobAwareness, Baritone, Nox, duplicate UTD: all ABSENT ✅

Original SKLauncher instance (`/home/lenovo/.minecraft/instances/utd/`) **not modified**. ✅

---

## UTD test build (Gate C)

Build command:
```
JAVA_HOME=/usr/lib/jvm/java-17-openjdk-amd64 ./gradlew clean test build --no-daemon
```
Result: **BUILD SUCCESSFUL** (1m 41s, 11 tasks executed)

Artifact: `utdmod-1.4.0-road-ecology-mobtest.jar`
SHA-256: `8c3102a8a7fc05f0de66f9a9684981b4e9da7772fe0f7fcfc11db40843d6abfb`

Authorized changes only (source diff):
- NEW: `MobConditioningDiagnostics.java` (Gate D diagnostic command)
- MODIFIED: `UTDMod.java` +2 lines (register diagnostic command)
- MODIFIED: `utd-mod-config.properties`: `mob_conditioning_enabled=true`, `modal_enabled=false` (annotated)

No coefficients, species mappings, hysteresis parameters, navigation policy, ecological interpretation, or substrate logic were changed.

---

## Instrumentation (Gate D)

Command: `/utdmobdiag [snapshot|latency|latch|reset]`

Exposes: entities evaluated, entities conditioned, state transitions, modifier applications, modifier removals, navigation writes, interpretation lookups, chunks evaluated, total duration, max duration, current latch size.

Constraints satisfied: no second accumulator, no per-tick logging, no entity iteration, no conditioning-decision changes, no actuator cadence changes, safe to call repeatedly.

Per-species counters: **NOT ADDED** — not supported by existing MobConditioningMetrics snapshot; would require execution-path change (prohibited by Gate D rule 10).

---

## Configuration profiles (Gate E)

| Profile | File | MAT | Features active |
|---|---|---|---|
| L0 | configs/L0_utd_baseline.properties | NO | UTD only |
| L1 | configs/L1_mat_restricted.txt | YES | All configurable features disabled |
| L2a | configs/L2a_hostile_ai.txt | YES | hostile sit + melee jump only |
| L2b | configs/L2b_targeting_detection.txt | YES | line_of_sight_rework only |
| L2c | configs/L2c_movement_control.txt | YES | Same as L1 — measures ungated MoveControlMixin |
| L2d | configs/L2d_passive_animals.txt | YES | Passive animal features only |
| L2e | configs/L2e_villagers_RESERVED.txt | — | RESERVED |

---

## Provisioning integrity (Gate F)

| Check | Result |
|---|---|
| MAT SHA-256 matches Phase 2.1 | PASS |
| Test JAR SHA-256 verified | PASS |
| mob_conditioning_enabled=true in JAR | PASS |
| MobConditioningDiagnostics.class in JAR | PASS |
| Original instance untouched | PASS |
| Minecraft not launched | PASS |
| Evidence manifest complete (20 entries, all present) | PASS |

---

## What remains unverified

| Item | Reason |
|---|---|
| Runtime compatibility — L0 baseline metrics | Requires Phase 2.3 authorization (Minecraft launch) |
| Runtime compatibility — L1 coexistence | Requires Phase 2.3 authorization |
| L2a–L2d feature-group interactions | Requires Phase 2.3 authorization |
| L2e villager interaction | Requires separate additional authorization |
| MoveControlMixin actual runtime effect on navigation writes | INCONCLUSIVE — cannot determine without live server |
| Nox coexistence with UTD | NOT EXERCISED — Nox not installed in initial campaign |

---

## Phase 2.3 readiness

**Environment is ready for Phase 2.3 live runtime experiments.**

To begin Phase 2.3:
1. Authorize Minecraft server launch.
2. Begin with L0 — UTD only (no enhancement mod in mods/).
3. Run `/utdmobdiag reset`, observe for 10+ minutes, capture `/utdmobdiag snapshot`.
4. Proceed to L1 by moving MAT JAR into mods/ and deploying L1 config.
5. Repeat for L2a through L2d per execution readiness criteria in `L0_L1_L2_EXECUTION_READINESS.md`.
6. Apply Phase 2.1 acceptance criteria to all results.

**Do not launch Minecraft until Phase 2.3 is separately authorized.**
