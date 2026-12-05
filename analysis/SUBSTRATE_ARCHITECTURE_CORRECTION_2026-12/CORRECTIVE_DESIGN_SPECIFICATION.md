# CORRECTIVE DESIGN SPECIFICATION

Campaign: UTD substrate architecture correction, 2026-12-03.
Branch: `defect-correction-baseline` over commit `a63713e`.
Basis: `SUBSTRATE_SEMANTIC_CONTRACT.md` (defect register D-1..D-10),
`PHASE2_MEMORY_FORMATION_AND_DECAY.md`, `PHASES_3_5_DESIGN_DECISIONS.md`.

This document records the minimum necessary changes approved before
implementation, the motivation for each from measured evidence, and the
explicit constraints that bound the solution. It is a contract between the
design and the implementation: any change not listed here requires a new
design entry.

---

## 1. Scope constraints (non-negotiable)

1. The five-field architecture (A, M, D, B, S) is preserved. No field is
   removed, renamed, or redefined for a different purpose.
2. B and S equations are **not changed** to compensate for M/D defects.
   D-5 (B slow-adaptation) is explicitly deferred.
3. No unrelated coefficients are adjusted.
4. All existing public APIs and save-format compatibility are maintained;
   any format change is documented and migrated.
5. E (the new extent state, if confirmed justified) is an additional bounded
   ledger, **not** a sixth dynamical field. It has no derivative, no spatial
   transport, and no coupling into A, M, B, or S.
6. Ecological safeguards (local vegetation condition, stress, propagules,
   woody composition gates) are not removed or weakened.
7. Determinism, telemetry gating, NBT backward compatibility, and
   zero-input invariants are maintained.

---

## 2. Change 1 — Memory formation threshold (D-1)

**Defect:** `memoryFormationThreshold = 0.02`; campaign peak A = 0.0194;
no memory formed across 88 in-game days.

**Root cause (Phase 2 measurement):** compound:
- (a) The in-flight A-1 owner amendment fixed the dominant cause: Baritone
  pathing at 0.6–0.7 m/s fell below the old 0.01 sq-displacement floor, so
  movement contributed zero impulse during the campaign. Post-A-1, any
  moving player sustains A ≈ 0.06–0.08 and forms memory robustly at
  θ = 0.02.
- (b) Sparse stationary mining (0.2 bps, no movement) holds A ≈ 0.02–0.045
  with Poisson gaps; the 10 s qualification resets on dips, so M ≈ 0.004
  after 1200 s at θ = 0.02. With θ = 0.012: M ≈ 0.04 (at the ecological
  gate, proportional, not saturating).

**Evidence:** EXP-2.5 (intermittent campaign-realistic regime, seed 4711):
pre-A-1 Baritone pathing 0.2 bps → M 0.0036 at θ = 0.02, M 0.039 at
θ = 0.012. Negative controls (zero input, isolated block per 60 s): M = 0
at all candidates. Campaign peak A 0.0194 gives 62 % headroom at 0.012.

**Decision:** `memoryFormationThreshold` 0.02 → **0.012**.

**What is NOT changed:** `memoryFormationGain` (0.02), qualification window
(10 s), formation ramp (5 s). These are retained; the threshold correction
is the minimum necessary change.

**Documentation drift correction (D-10):** `EQUATIONS.md` and
`PARAMETER_CATALOG.md` updated: θ_M 0.05 → 0.012, `memoryDecayRate` 0.001
→ 0.0002, `v3FieldDepthDecay` 0.0005 → 0.00002 (all measured production
values).

---

## 3. Change 2 — Disturbance extent state E (D-4)

**Defect:** 20 %, 50 %, 90 % excavation all saturate M at the same level
(1.986/1.987). The substrate encodes disturbance *rate*, not *volume or
extent*. Materially different physical histories cannot be distinguished.

**Justification (Phase 3 measurement):** EXP-3.2 — a bounded monotone
accumulator E (simulated alongside production) correctly distinguishes
20/200/400 blocks (E 0.04/0.40/0.80), is rate-independent (100 blocks at
5 bps vs 0.5 bps → identical E), and handles repeated-small vs
single-large (4 × 50 = one 200-block event: same E). Rate information is
preserved in A/M/D; E adds volume information that none of the five fields
retain.

**Double-counting audit:** block-removal events feed the A impulse (rate)
*and* E (volume). These are different physical channels; no quantity appears
twice in either field's equation.

**Design (approved):**

- **Update rule:** `E ← min(1.0, E + b_step / 500)` per integration step,
  where `b_step` = block-removal equivalents consumed for this chunk during
  the last 5 ticks. Contributions: 1 per mined block, 25 per mature felled
  tree, 10 per young tree.
- **Bounds:** E ∈ [0.0, 1.0]; upper bound 1.0; saturation at 500
  block-equivalents (reference: fully strip-mined chunk design volume).
- **Saturation policy:** linear with hard clamp (not exponential-approach):
  same total volume must give identical E regardless of event count or rate.
- **Spatial attribution:** the chunk containing the removed block; no
  neighbour spread (extent is local physical fact).
- **Recovery/permanence:** **permanent** (decay rate 0). Physical removal in
  Minecraft does not heal; the ecological response grows *on* the scar. If
  decay is ever needed, it requires a matched block-placement accounting
  pipeline — a future design decision, not part of this correction.
- **Save/load:** NBT key `sExtent`, double, default 0 on v1–v4 migration.
  `FIELD_CONTRACT_VERSION` 4 → 5.
- **Plumbing:** `SubstrateState.extentE` field; `ChunkTensionData`
  `pendingExtentBlocks` accumulator, consumed into `integrateCopy` 10-arg
  alongside impulses; `ProductionEpochScheduler.captureExtent` mirrors
  `captureImpulses`; `ChunkTensionManager.addMiningTension` +
  `addForestryTension` call `addPhysicalExtent`.

---

## 4. Change 3 — E-coupled Depth formation ledger (D-3, D-4)

**Defect (D-3):** D is exposure-driven. When activity stops, only decay
remains; measured: D → 0 within ~1 day of quiet even after a 400-block
excavation (EXP-3.1). The declared semantics "slow structural consolidation
of disturbance" cannot be satisfied by an exposure-only ledger.

**What was tried and ruled out:** 20× reduction of `v3FieldDepthDecay` (the
dominant decay is `depthSelfDamping = 1.0E-4`, not `v3FieldDepthDecay` 2E-5;
sweeping decay 20× changes D at 3 days from 0.026 to 0.033 — negligible).
Decay tuning alone cannot rescue D (EXP-3.1, confirmed).

**Decision:** add one new ledger term in `FieldDerivative.computeUnified`:

```
ledger += depthLedgerExtentGain * ctx.extent
```

with `depthLedgerExtentGain = 1.5E-4`. Sizing: at rest (exposure ≈ 0), D
equilibrates toward `D_eq = 1.5E-4·E / 1.2E-4 ≈ 1.25·E`, approach
timescale 1/1.2E-4 ≈ 8,333 steps ≈ 1.7 in-game days ("consolidation").
Self-limitation from `growthFactor = 1 − D/Dmax_eff` caps the saturated
equilibrium at D ≈ 0.769 for E = 1 (measured: V-7.1). deepHistory
normalization (D/1.0, clamped) = 0.769 — above the woody gate (0.55),
the mature gate (0.70), and the authorization gate (0.10).

Decay coefficients (`v3FieldDepthDecay` 2E-5, `depthSelfDamping` 1E-4) are
**not changed**. The E-coupled equilibrium, not decay reduction, provides
persistence.

**Consequence:** an undisturbed chunk (E = 0) still has D → 0 at rest —
correct semantics (no history, no structural depth).

---

## 5. Change 4 — World-time retention clock (D-7)

**Defect:** `pruneInactive(45 min wall-clock)` uses `System.currentTimeMillis()`
against the persisted `lastAccessMs`. A server restart after > 45 min wall
time prunes every unvisited chunk immediately — including chunks with years
of structural history. World-time and wall-time are conflated.

**Decision:** replace wall-clock retention with world-time retention.

- `ChunkTensionData` gains `lastAccessWorldTicks` map (monotonic world ticks,
  persisted); `currentWorldTick` field; `setWorldTick(worldTick)` pushed by
  `TensionServerTick` each game tick (both the scheduler and synchronous
  paths); `touch(pos)` stamps both maps.
- **New method:** `pruneInactiveWorld(long timeoutTicks)` with TTL policy:
  base 3 in-game days (72,000 ticks); high-tension guard (T ≥ 0.35):
  12 days; contamination level 1: 15 days; level 2: 18 days. All in
  world ticks — downtime contributes zero.
- **Production scheduler:** both call sites changed from
  `pruneInactive(45 × 60 × 1000)` to `pruneInactiveWorld(3 × 24000)`.
- **Legacy `pruneInactive`:** retained; also cleans the new maps.
- **Migration:** records without `lastAccessWorldTicks` load with stamp 0.
  `setWorldTick`'s first positive call backfills all zero-stamped entries to
  that world tick (one-time migration: every record starts with a full new
  budget). Wall-clock values cannot be mapped to world time — documented.

---

## 6. Change 5 — Ecological authorization gate (D-2, D-9)

**Defect D-2:** `isSubstrateAuthorised` required `memory ≥ 0.04` as an
unconditional hard gate. M decays in 7–16 min (rest) while D persists
days/indefinitely. M expires first, making recovery structurally impossible
after M decays even when D (the structural record) persists. 1.9 M
vegetation evaluations → zero establishments in the campaign.

**Defect D-9:** no recent-disturbance calmness input in the authorization.
A chunk being actively strip-mined passes the gate as long as stale M/D
persist.

**Decision:**

- OLD gate: `deepHistory ≥ 0.10 && memory ≥ 0.04 && stress ≤ 0.65`
- NEW gate: `deepHistory ≥ 0.10 && activation ≤ 0.03 && stress ≤ 0.65`

Where `activation` is the interpreted channel A/(1+A).

**Rationale for 0.03 calmness threshold (EXP-2.5 measured):**
walking player normalized A ≈ 0.07–0.08; sparse stationary mining peak
≈ 0.043; a chunk minutes after the last event: A < 0.01. The threshold
therefore rejects currently-disturbed sites (D-9 fixed) while admitting
historically-disturbed, now-calm ones (D-2 fixed).

**What is NOT changed:** `MIN_MEMORY` constant retained as documentation
(retired from the gate); `WOODY_MEMORY = 0.12` retained as the woody
*composition* gate (legitimate: woody cover requires recent-enough trace);
local vegetation condition, soil, propagule, stress safeguards unchanged;
score weights unchanged (M keeps 0.20 weight in the establishment score).

**AWE-5 vs. succession ladder:** this change touches only the AWE-5 gate
(`VegetationEstablishment.isSubstrateAuthorised` and the actuator call
site); the succession ladder (`SuccessionModel`, `RegionEcologyManager`) is
the owner's in-flight work and is not modified.

---

## 7. No-change decisions (explicitly recorded)

The following were investigated and found not to require change:

| Item | Finding | Status |
|------|---------|--------|
| `memoryDecayRate` (2.0E-4) | Measured half-life 8–17 min. Consistent with "intermediate trace"; the ecological durability problem is the gate and D's collapse, not M's decay | **RETAIN** |
| `memoryQualificationSeconds` (10 s) | Intermittency is the protection against spikes; shortening is unnecessary post-A-1 | **RETAIN** |
| `v3FieldDepthDecay` + `depthSelfDamping` | Decay tuning alone cannot rescue D (EXP-3.1). E-coupling is the fix | **RETAIN** |
| Mining rate multiplier | Bounded by 0.98/step decay (D-8 downgraded) | **RETAIN** |
| B equation (D-5) | Fast tracker; "slowly adapting" role not expressed. Out of scope: B not redefined to compensate | **DEFERRED** |
| S equation (D-6) | Elevated-S preconditions unreachable under D-1; resolve as side effect once M/D form | **SIDE EFFECT** |
| Spatial transport | Consistent with documented semantics | **RETAIN** |

---

## 8. Summary of approved changes

| Change | File(s) | Parameter / API | Before | After |
|--------|---------|-----------------|--------|-------|
| θ_M (D-1) | `ParameterSet` | `memoryFormationThreshold` | 0.02 | **0.012** |
| E state (D-4) | `SubstrateState`, `ChunkTensionData`, `FieldStepContext`, `ChunkTensionManager`, `ProductionEpochScheduler` | new `extentE` field, `addPhysicalExtent`, `consumePendingExtent`, `integrateCopy` 10-arg | absent | **added** |
| E ledger term (D-3/D-4) | `ParameterSet`, `FieldDerivative` | new `depthLedgerExtentGain = 1.5E-4`, `extentSaturationBlocks = 500` | 0 | **1.5E-4 · ctx.extent** |
| NBT contract version | `ChunkTensionData` | `FIELD_CONTRACT_VERSION` | 4 | **5** |
| World-time TTL (D-7) | `ChunkTensionData`, `TensionServerTick` | `pruneInactiveWorld(3×24000)`, `setWorldTick` | wall-clock | **world ticks** |
| Ecological gate (D-2/D-9) | `VegetationEstablishment`, `EcologicalVegetationActuator` | `isSubstrateAuthorised` signature | `memory ≥ 0.04` gate | **`activation ≤ 0.03`** gate |
| Docs drift (D-10) | `EQUATIONS.md`, `PARAMETER_CATALOG.md` | θ_M, `memoryDecayRate`, `v3FieldDepthDecay` | stale | **aligned to production** |
