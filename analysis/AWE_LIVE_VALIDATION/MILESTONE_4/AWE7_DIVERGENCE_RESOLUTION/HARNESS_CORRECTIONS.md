# Harness Corrections

**Date**: 2026-12-05  
**File modified**: `simulation_lab/reference/java/com/utdmod/ecology/Awe7Evidence.java`

---

## Change applied

**Method**: `seedSubstrate`  
**Type**: Scenario seed update

### Before

```java
private static void seedSubstrate(ChunkTensionData data, ChunkPos pos) {
    SubstrateState state = data.getOrCreateSubstrateState(pos);
    SubstrateState initial = new SubstrateState(0.20, 0.15, 0.0, 0.12, 0.15);
    state.restoreFromPersistence(0.20, 0.15, 0.0, 0.12, 0.15, 0.0,
        initial.getReadiness(), initial.getRadius(), initial.getCapacity(),
        0.20, 1.0, 0.50, 0.0, 0.0, 0.0, 0.0, 0.0);
}
```

### After

```java
private static void seedSubstrate(ChunkTensionData data, ChunkPos pos) {
    // Harness correction 2026-12-05 (D-9 compatibility):
    // The VegetationEstablishment.isSubstrateAuthorised gate was updated by the D-9 fix
    // (2026-12-03) to require interpreted activation <= CALM_ACTIVATION_MAX (0.03) instead of
    // memory >= MIN_MEMORY (0.04). The old seed of A=0.20 never decayed below the calm
    // threshold in 60 steps, causing zero evaluations. The new seed represents a
    // "historically-disturbed, now-calm" chunk: activation has decayed to a background level
    // (0.005) while memory (0.15) and depth (0.12) remain elevated from prior disturbance.
    // deepHistory (computed from D=0.12) still satisfies MIN_DEEP_HISTORY=0.10.
    // No production equation or parameter was changed.
    SubstrateState state = data.getOrCreateSubstrateState(pos);
    SubstrateState initial = new SubstrateState(0.005, 0.15, 0.0, 0.12, 0.15);
    state.restoreFromPersistence(0.005, 0.15, 0.0, 0.12, 0.15, 0.0,
        initial.getReadiness(), initial.getRadius(), initial.getCapacity(),
        0.005, 1.0, 0.50, 0.0, 0.0, 0.0, 0.0, 0.0);
}
```

---

## Justification

The AWE-7 test scenario is "a chunk that has been historically disturbed and is now eligible for ecological establishment". Under the original authorization gate (`memory >= 0.04`), a freshly-active seed (A=0.20) satisfied this because memory started elevated. Under the D-9-corrected gate (`activation <= 0.03`), the semantically correct initial condition is a chunk that has already decayed to a calm state — M and D remain elevated (structural history intact) while A is low (no current disturbance). The corrected seed matches this semantics.

## What was not changed

- No production source file was modified
- No threshold, coefficient, rate, or equation was changed
- `ACTIVE_STEPS = 60` was not changed (unnecessary — the calm gate is now satisfied at t=0)
- The fake-world implementation was not changed
- The check structure and pass/fail criteria were not changed
- `block_placement` remains NOT_EXERCISED (no change to this boundary)

## Regression tests satisfied by this correction

1. Every intended actuator is registered (8): PASS
2. Production dispatch pathway invoked: PASS (144 dispatches)
3. Eligible actuator conditions evaluated: PASS (evaluations=9)
4. Ineligible conditions rejected: PASS (block_placement NOT_EXERCISED with explicit reason)
5. Outcomes recorded correctly: PASS (plans=9)
6. World mutations independently observable: NOT_EXERCISED (requires real ServerWorld)
7. Unsupported operations fail explicitly: not triggered under corrected seed
8. Evaluation counters reflect actual evaluations: PASS (evaluations=9 matches 9 chunks)
9. Repeated execution deterministic: PASS (repeat_run_byte_identical)
