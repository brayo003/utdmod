# AWE-7 — Persistence and Dormant-Lifecycle Report

**Code revision:** `6a997755b235f5bd84590bc8d583b8cd8560973e`
**Date:** 2026-11-19
**Evidence:** `analysis/AWE7_VALIDATION/persistence.csv`, `chain.csv`

## 1. What AWE-7 checks

AWE-7 does not change the persistence schema. It verifies that the integrated state produced by the
autonomous chain survives the existing AWE-6 contract and that dormant advancement remains bounded
and exactly accounted.

## 2. Durable representation

The local state remains `LocalEcologyState` in the `RegionPersistentState` schema-2 `localUnits`
list. Each unit is keyed by world + chunk coordinate, not by transient region identity.

A unit contains:

- `EnvironmentalState` (cover, nutrients, litter, habitat complexity, initialized flag);
- `SuccessionState` (stage, disturbance, vegetation condition, soil maturity, etc.);
- local disturbance and dominant event type;
- `lastUpdateTick` (world time);
- `environmentLastStepTick` (`envtick`, world time);
- `tbase` world-time migration marker.

Schema version remains `2`. No key was added or removed by AWE-7.

## 3. Round-trip result

| Check | Result |
|---|---|
| Units captured | `9` |
| Units restored | `9` |
| World key preserved | **PASS** |
| Chunk coordinates preserved | **PASS** |
| Environmental array bit-equal | **PASS** |
| `environmentLastStepTick` preserved | **PASS** |
| `lastUpdateTick` preserved | **PASS** |
| Schema | `2` (unchanged) |
| Serialized local-unit list | `3,559` bytes |
| Serialized stage root | `3,641` bytes |

The harness builds the same `localUnits` NBT root used by the production contract, loads it through
`RegionPersistentState.fromNbt`, re-writes it, and loads it again. All nine units survive both passes.

## 4. Continuation result

A live unit and a unit restored from NBT were advanced over the same 300 simulated seconds using the
production `DormantEvolution` operator.

| Check | Result |
|---|---|
| Maximum environmental difference | `0.0` |
| Verdict | **PASS** |

Serialization therefore preserves the continuation trajectory exactly for this interval.

## 5. Dormant evolution

Starting from the final active state (`envtick = 7200`), the harness requests a 300-second catch-up.

| Check | Result |
|---|---|
| First invocation processed | `120.0 s` |
| First invocation slices | `240` |
| Deferred remainder | `3600` ticks (`180 s`) |
| Total processed after draining | `300.0 s` |
| Invocations required | `3` |
| Final timestamp | Exact (`envtick = target`) |
| State after 5 dormant minutes | finite, bounded, in `[0,1]` |
| State after 30 dormant minutes | finite, bounded, in `[0,1]` |

This preserves the AWE-6 guarantees: bounded catch-up, interleaved 0.5-second slices, no single
coarse Euler step, no fabricated elapsed time, and no truncation hidden as completion.

## 6. Active versus dormant comparison

The same final unit was advanced 300 seconds in two ways:

- active: sixty 1-second steps;
- dormant: the bounded 120-second catch-up drained in three invocations.

| Measure | Result |
|---|---|
| Maximum environmental difference | `2.212903e-04` |
| Verdict | **PASS** |

The difference is small and finite. It reflects the documented substep partition (240 half-second
dormant slices versus 1-second active steps), not a loss of time or state.

## 7. Retention interaction

AWE-7 does not change retention. The units are initialized, so AWE-6 treats them as persistent
autonomous state and retains them past the transient grace window. The harness does not rely on
transient-cache survival for correctness.

## 8. What is not persisted or claimed

- No live chunk unload/reload was performed.
- No server restart or world-save continuation was performed.
- No wall-clock dormancy was tested; all dormancy is simulated world time.
- No new NBT key, schema migration or legacy-world load was introduced by AWE-7.
- No claim is made about disk atomicity beyond the existing AWE-6 implementation.

## 9. Reproduce

```bash
cd /home/lenovo/Git/new_world
./gradlew runAwe7Validation
cat analysis/AWE7_VALIDATION/persistence.csv
grep '^7_persistence\|^8_dormant' analysis/AWE7_VALIDATION/chain.csv
```

## 10. Non-claims

Serialization correctness in a headless JVM is not a live world-save test. The real save/restart path,
chunk lifecycle and Minecraft's persistent-state manager remain **NOT EXERCISED**.
