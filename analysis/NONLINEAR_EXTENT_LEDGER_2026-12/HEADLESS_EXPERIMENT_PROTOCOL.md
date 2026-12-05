# HEADLESS EXPERIMENT PROTOCOL

Campaign: UTD Nonlinear Historical Extent Ledger (E)  
Date: 2026-12-04

---

## Setup

All experiments run against the production Java implementation in
`src/main/java/com/utdmod/tension/`. No Minecraft world is launched.
Experiment code lives in:
`src/test/java/com/utdmod/tension/experiments/NonlinearExtentLedgerExperiments.java`

Reproduction command:
```bash
./gradlew test --tests "com.utdmod.tension.experiments.NonlinearExtentLedgerExperiments"
```

Raw data output: `analysis/NONLINEAR_EXTENT_LEDGER_2026-12/data/*.csv`

**Controls:**
- Production `ParameterSet` with K=10000 (extentK)
- Production `SubstrateState.applyUnifiedFieldStep` (same code the server runs)
- Isolated single-chunk (no spatial coupling, no server world)
- Mining: 1 block = 1 block-equivalent; impulse = 0.042 per block (stone)
- One integration step = `INTEGRATION_DT_SECONDS = 0.25` game-seconds
- One in-game day = 4800 integration steps (24000 ticks / 5)

---

## EXP-1: Mathematical accumulation validation

**Purpose:** Verify the equation E_new = 1-(1-E_old)×exp(-ΔX/K) has correct properties.

**Procedure:** Apply cumulative disturbance levels in sequence; at each step verify
the step-by-step result matches the cumulative formula E = 1-exp(-X/K).

**Acceptance criteria:**
1. E ∈ [0,1] always
2. Zero input leaves E unchanged
3. Positive input increases E
4. First 1000 blocks contribute more than the second 1000 (diminishing returns)
5. No NaN near E=1.0
6. No overflow for large input (1e9 blocks)
7. Step-by-step = cumulative formula within 1e-12
8. K=10000 is correctly loaded from ParameterSet

---

## EXP-2: Small mining sessions

**Purpose:** Verify ordinary gameplay mining does not saturate E.

**Procedure:** Test sessions of 1, 10, 64, 100, 320, 640, 1000 blocks.
Record E before, E after, D contribution at 7 in-game days.

**Acceptance criteria:**
- 10-stack session (640 blocks): E < 0.10
- 1000-block session: E < 0.15

---

## EXP-3: Progressive excavation

**Purpose:** Verify E covers the full scale of realistic disturbance.

**Procedure:** Test cumulative block levels: 100, 500, 1000, 2500, 5000, 10000,
20000, 40000, 60000, 80000. Record E and D at 7 days.

**Acceptance criteria:**
- E increases strictly with block count
- E(10000) ≈ 0.632 (the 1/e complement; K=blocks means E=1-1/e)
- Ordering preserved across all levels

---

## EXP-4: Accumulation history independence

**Purpose:** Verify the same cumulative disturbance produces the same E regardless
of session structure.

**Procedure:** Four variants, all 10000 total blocks:
- A: one session of 10000
- B: ten sessions of 1000 (with quiet gaps)
- C: 100 sessions of 100 (with quiet gaps)
- D: 20 sessions of 500 (variable-length gaps)

**Acceptance criteria:** All four variants produce E within 1e-9 of each other and
within 1e-9 of the cumulative formula 1-exp(-10000/10000).

---

## EXP-5: Mining vs forestry event pathways

**Purpose:** Verify documented block-equivalent weights apply correctly.

**Procedure:** Exercise individual event types:
- 1 block: 1.0 block-equivalent
- Mature tree: 25.0 block-equivalents
- Young tree: 10.0 block-equivalents
- Zero-accrual step: must not change E

**Acceptance criteria:**
- Each event produces E = 1-exp(-weight/K) within 1e-12
- Mature tree > young tree
- Zero accrual: E unchanged

---

## EXP-6: Permanence

**Purpose:** Verify E survives all persistence and inactivity conditions.

**Procedure:**
1. After 60 quiet in-game days: E unchanged while A/M decay
2. NBT round-trip (writeNbt/fromNbt): E = 0.394 preserved bit-exactly
3. v4 record (no sExtent key): migrates to E=0

**Acceptance criteria:**
- 60-day quiet: E unchanged within 1e-12
- NBT round-trip: E within 1e-12
- v4 migration: E=0 exactly

---

## EXP-7: D interaction

**Purpose:** Verify E contributes to D as intended and does not corrupt other fields.

**Procedure:** Compare four E levels (0, low≈0.049, medium≈0.394, high≈0.727)
through 90 quiet in-game days. Record D at 7d, 30d, 90d, and final A, M, S, B.

**Acceptance criteria:**
- A must be nearly identical across E levels (E doesn't couple into A)
- D at 90d: medium E > zero E by > 0.1
- D at 90d: high E > medium E
- D bounded below 1.0

---

## EXP-8: Regression invariants

**Purpose:** Verify core invariants across the nonlinear implementation.

**Procedure:** Accumulate E over 1000 steps checking monotonicity; run 10000
alternating mine/quiet steps checking finiteness; compare A dynamics with and without
extent accrual.

**Acceptance criteria:**
- E monotone across 10000 accumulation steps
- E bounded in [0,1]
- All 6 fields finite after 10000 steps
- E does not change A dynamics (direct coupling absent)
- E-coupled D >= no-E D (indirect coupling via ledger confirmed)
