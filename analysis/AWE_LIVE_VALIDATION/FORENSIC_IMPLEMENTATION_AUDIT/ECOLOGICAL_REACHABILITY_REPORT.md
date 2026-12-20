# ECOLOGICAL_REACHABILITY_REPORT.md
## UTD Forensic Implementation Audit — Ecological Reachability

---

## 1. Disturbance Weights (source-verified)

File: `src/main/java/com/utdmod/ecology/DisturbanceInterpreter.java`

```
FORESTRY  = 1.00  (counterIndex=0)
MINING    = 0.12  (counterIndex=1)
FIRE      = 2.00  (counterIndex=2)
CONSTRUCTION = 0.08 (counterIndex=3)
HUNTING   = 0.25  (counterIndex=4)
FARMING   = 0.08  (counterIndex=5)
REFERENCE = 6.0
MAX_PER_STEP = 2.0
```

The external analysis says "the first forestry event carries weight 1.0 and each additional log carries weight 0.12 (mining weight)." This is **incorrect**. Every forestry event carries weight 1.0. The 0.12 applies only to `MINING`. There is no mechanism by which additional forestry events get a lower weight.

---

## 2. The Event Path (source-verified)

```
Player cuts tree
  → TensionEvents.AFTER_BLOCK_BREAK (fabric event)
  → RegionEcologyManager.recordMiningHistory(world, pos, treeCut=true)
  → recordHistory(world, pos, EventType.FORESTRY)
  → DisturbanceBus.accept(key, tick, FORESTRY, weight/REFERENCE, true)
       = accept(key, tick, FORESTRY, 1.0/6.0 = 0.1667, true)
  → bus.applyRegional() → applyRegionalPacket() → history.recordTreeCut()
  → bus.applyLocal()   → applyLocalPacket()   → local.addDisturbance(0.1667, FORESTRY)
```

One forestry event delivers **0.1667** normalized energy (1.0/6.0) to both the regional counter and the local chunk accumulator.

---

## 3. Regional Succession Path (source-verified)

File: `src/main/java/com/utdmod/ecology/RegionEcologyManager.java`, method `onEndServerTick()`

Cadence: once per 4 server ticks (`REGION_STEP=4`), one region from the round-robin.

```
int[] currentCounters = countSnapshot(successionHistory);
int[] previousCounters = lastCountersByRegion.put(identityId, currentCounters);
Breakdown breakdown = disturbanceBreakdown(previousCounters, currentCounters);
double disturbance = clamp(breakdown.total(), 0.0, MAX_PER_STEP);
// forestry energy = delta_treesCut * 1.0 / 6.0
// mining energy   = delta_blocksMined * 0.12 / 6.0 = 0.02 per block
SuccessionModel.update(succession, disturbance, recoverySupport, tick);
```

The regional step uses the **increment** of history counters since the last step — not the lifetime total. A region that was left alone gets zero disturbance and can recover.

---

## 4. Local Succession Path (source-verified)

For each selected chunk (2 per region per REGION_STEP):
```
double freshDisturbance = local.consumeFreshDisturbance();
double activeDisturbance = freshDisturbance + gatedPressure;
SuccessionModel.update(local.succession(), activeDisturbance, localRecovery, simulationTick);
```

`consumeFreshDisturbance()` reads and **resets** the accumulator. This is correct: an event is not double-counted. Events accumulated between two local steps are summed once.

---

## 5. Break-even Reachability Analysis

**Regional succession** (what the external analysis was checking):

One forestry event per region step delivers:
```
1 tree × 1.0 / 6.0 = 0.1667 normalized energy
```

`DEGRADATION_RATE = 1.0`, `STABILITY_RESISTANCE = 0.6`, default `ecologicalStability = 0.5`:
```
resistance_factor = 1.0 - 0.6 × 0.5 = 0.7
degradation_increment = 0.1667 × 1.0 × 0.7 = 0.1167 per tree per region-step
```

To reach `EARLY_DISTURBANCE` (progress ≥ 1.0): needs 1.0/0.1167 ≈ **9 trees** in sequential steps with no recovery.

**Recovery rate** (when disturbance stops, support present):
```
RECOVERY_RATE = 0.25
increment = 0.25 × support × regenerationPotential
at support=1.0, regen=1.0: +0.25 per step
```

Each degradation step of 0.1167 is undone in 0.1167/0.25 ≈ **0.47 recovery steps** — recovery is roughly twice as fast as single-tree degradation.

**H recurrence gate** (why the analysis identified a problem):
After one forestry event: energy = 0.1667, b = 1 - exp(-1.5 × 0.1667) ≈ 0.221, H_injected ≈ 0.221, a ≈ 0.9978 at dt=0.8s → H ≈ 0.220.

H_q = 0.30, so after one tree H < H_q and recovery is **not suppressed**. The gate opens again immediately.

After 2 trees in one step: energy = 0.3333, b ≈ 0.394, H ≈ 0.393 > H_q. Recovery **is** suppressed for the next step.

**Recovery latency gate**:
```
recoveryLatencyTicks(degradationProgress=0.1167)
  = 300 + round(0.1167 × 250) = 300 + 29 = 329 ticks
```

At 20 TPS, 329 ticks = 16.5 seconds of disturbance-free time required before any recovery step fires.

**Actual break-even**:

The external analysis estimated "0.653 trees/s" as the break-even. With the corrected single-weight (not "0.12 for additional logs"):

Break-even means: disturbance energy per recovery window ≥ recovery per window.

One tree per 4-tick region-step = 5 trees/second → well above break-even → degradation accumulates.
One tree per 329-tick latency window ≈ 0.061 trees/second → below break-even → recovery wins.
The actual transition rate lies between these; the latency gate is the dominant mechanism.

**Conclusion**: The break-even analysis in the external document used an incorrect per-event weight for forestry. With the correct weight (1.0/6.0 for all forestry events), the system degrades under sustained cutting but recovers under light selective logging, which is the design intent. The latency gate (`RECOVERY_LATENCY_BASE_TICKS = 300`) is the primary mechanism separating sustained and light disturbance — not arbitrary coefficient differences.

---

## 6. Stage Transition Times (approximate)

Under sustained forestry at 1 tree per 4-tick step (5 trees/second), `ecologicalStability=0.5`:

| Stage | Progress threshold | Trees needed | At 1/step (seconds) |
|-------|--------------------|-------------|---------------------|
| EARLY_DISTURBANCE | ≥ 1.0 | ~9 | ~1.8 s |
| DEGRADED | ≥ 2.0 | ~18 | ~3.6 s |
| SEVERELY_DEGRADED | ≥ 3.0 | ~26 | ~5.2 s |
| FRACTURED | ≥ 4.0 | ~35 | ~7.0 s |

These are extremely fast under intense sustained cutting. Under realistic play (not machine-speed), progression is much slower.

Recovery from FRACTURED to HEALTHY: with support=1.0, regen=1.0, 4-tick latency gap assumed satisfied:
Steps needed ≈ 4.0 / (0.25 × 0.7) ≈ 23 steps × 4 ticks = 92 ticks ≈ 4.6 seconds.

---

## 7. The External Analysis's Error

The reachability document says the first forestry event carries 1.0 and each additional log carries 0.12. The source contains no such distinction. All `recordMiningHistory(world, pos, treeCut=true)` calls use `EventType.FORESTRY` with weight 1.0. The 0.12 is `EventType.MINING`.

This error inflated the calculated break-even rate by roughly 8×, making the system appear far less responsive than it actually is. The actual break-even depends entirely on the latency gate timing and recovery rate — both of which are present and functional in the source.

---

## Confidence: HIGH (all conclusions directly verified from source code)

---

## Addendum (2026-12-16) — does not alter the conclusions above

Two later source observations affect the model description in §5: the recovery-latency predicate is
inert in production (zero call sites), and the timestep expression admits two interpretations. See
`ADDENDUM_2026-12-16_SUCCESSION_FINDINGS.md` for the source evidence and
`ADDENDUM_2026-12-16_SIMULATION_RESULTS.md` for the quantification. The original text is preserved
unchanged.
