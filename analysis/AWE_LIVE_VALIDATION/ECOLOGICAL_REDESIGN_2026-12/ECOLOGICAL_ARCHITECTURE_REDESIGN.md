# Ecological Architecture Redesign — Substrate-Coupled Succession

Status: **DESIGN PROPOSAL** (read-only analysis; no production code, coefficient, threshold, JAR, or Git state was changed)
Recorded: 2026-12-04
Repository: `/home/lenovo/Git/new_world`
Branch: `defect-correction-baseline`
HEAD: `a63713efcdd286e643ed9a331043da7b9556f75f`
Remote: `git@github.com:brayo003/utdmod.git`
Deployed baseline JAR SHA-256: `60873519aa1c04c5c63f4baf2dc82c82f1728cb45d4df59ea6235bdeeb80946e`
Deployed build: `20261130_173305` (recorded commit `6a997755b235f5bd84590bc8d583b8cd8560973e`, `dirty=true`)

Evidence-class tags used throughout:

| Tag | Meaning |
|---|---|
| `[SOURCE]` | Read directly from production source or persisted NBT schema at the cited path/line. |
| `[DERIVATION]` | Mathematical consequence of source equations and stated parameters. |
| `[OBSERVATION]` | Measured from a recorded run or replay artifact. |
| `[DESIGN]` | A proposal in this document; **not** implemented and **not** production evidence. |

> This document does not claim any gate passed. The deployed baseline is audited as **NOT READY**
> in `IMPLEMENTATION_AND_VALIDATION_PLAN.md`; the proposal here is **READY WITH UNRESOLVED
> QUESTIONS** pending implementation and calibration.

---

## 1. Problem statement

The deployed ecological succession model is a **local ladder with a substrate-shaped gate**, not a
substrate-coupled process. Its two ladders (`SuccessionModel.update` and `SuccessionProcess.step`)
consume a scalar `activeDisturbance` and a scalar `recoverySupport`; the A/M/D/E substrate state
enters only as an externally computed `recoverySupport` plus policy gating. The ladder's own
variables — degradation, recovery, vegetation, regeneration, stability — do **not** appear in the
substrate derivative, and the substrate's A/M/D do **not** enter the ladder except through the one
scalar support term.

Two consequences are observable in the recorded evidence:

1. **The severity ladder is practically unreachable under achievable disturbance.** The per-tree
   degradation gain is smaller than one recovery drain, so any delivery slower than roughly one tree
   per local step cannot accumulate. The prior `1.354 trees/s` figure is the large-burst asymptote,
   not the operative break-even; the exact analysis is in `S3B_REACHABILITY_ANALYSIS.md`.
2. **`ecologicalStability` ratchets upward during quiet periods.** `degrade()` subtracts
   `energy · STABILITY_LOSS_RATE` (`0.10`) but `recover()` adds
   `increment · STABILITY_RESTORE_RATE` (`0.08`) with no upper target, so a long quiet period drives
   stability toward 1.0 and then suppresses future degradation by `(1 − 0.6·S)`.

The redesign below replaces the free-running ladder with a **bounded, substrate-coupled state
machine** that reuses the already-persisted fields, so no new saved state and no schema migration is
required.

---

## 2. Current architecture (source fact)

### 2.1 Two independent ladders

| Ladder | Entry point | What it consumes | What it writes |
|---|---|---|---|
| Progression | `SuccessionModel.update(state, disturbance, recoverySupport, tick)` — `SuccessionModel.java:314` | scalar energy, scalar support | stage, degradation, recovery, ground, vegetation, regeneration, stability |
| Environmental | `SuccessionProcess.step(...)` — invoked from the same local step via `DormantEvolution.step` (`RegionEcologyManager.java:940`) | `activeDisturbance` as a pulse | cover classes, soil maturity, litter |

`[SOURCE]` `SuccessionModel.update` branches on energy only (`:330-339`): positive energy calls
`degrade()`; zero energy with positive support and positive degradation calls `recover()`;
otherwise it holds. There is no term that reads substrate A, M, D, or E inside `degrade()` or
`recover()` (`:391-435`).

### 2.2 Production call sites

`[SOURCE]`
- Regional ladder: `RegionEcologyManager.java:1622-1623`.
- Local ladder: `RegionEcologyManager.java:1737-1738`.
- `SuccessionModel.recoveryQualified()` (`SuccessionModel.java:236`) has **zero** production call
  sites; the recovery-latency patch is inert. It is not deployed as-is.

### 2.3 Disturbance delivery

`[SOURCE]` `RegionEcologyManager.recordHistory` (`:621-651`) does four things for a typed event:
increments the regional counter, stamps `local.addDisturbance(weight/REFERENCE, type)`, drains any
pending entries for the chunk, and emits telemetry. The regional ladder then consumes the
**increment** of the six counters (`:1615-1619`); the local ladder consumes
`local.consumeFreshDisturbance()` plus gated neighbour pressure (`:1731-1738`).

This split is the source of the accounting defects catalogued in
`DISTURBANCE_ACCOUNTING_AUDIT.md` (region-membership dependence, missing claim-time drain, LRU
eviction, unbounded per-chunk lists, persistence drops, split/merge loss).

### 2.4 Substrate coupling today

`[SOURCE]`
- `recoverySupport` is a single scalar derived from mean tension and a low-tension counter
  (`RegionEcologyManager.java:1481-1487`). It does not use A, M, D, or E directly.
- `EndogenousCoupling` feeds ecology → substrate only through M and D (and optional S):
  `MEMORY_GAIN_PER_STEP=0.0004`, `DEPTH_GAIN_PER_STEP=0.00004`,
  `STRUCTURAL_RESISTANCE_GAIN_PER_STEP=0.0002` per 0.25 s step (`EndogenousCoupling.java:62-76`).
- The ecological forcing is `0.60·litter + 0.40·soilMaturity` for M and
  `0.65·soilMaturity + 0.35·woody` for D (recorded in the Phase-0 trace; gains at
  `EndogenousCoupling.java:128-158`).
- Extent E is a monotone saturating ledger, `E ← 1 − (1−E)·exp(−ΔX/K)`, `K=10000`
  (`SubstrateState.java:268-279`, `ParameterSet.java:204`). It couples to field depth only through
  `depthLedgerExtentGain=1.5e-4` (`ParameterSet.java:186`).

So the current causal graph is:

```
player event ──► RegionHistory counters ──► disturbance scalar ──► succession ladder
                     │                                              │
                     └──► local accumulator ──► local ladder        └──► stage / visuals
substrate A/M/D ──► mean tension ──► recoverySupport ──► ladder
ecology (litter/soil/woody) ──► M, D, (S)   [small gains]
E (external removal) ──► field depth        [small gain]
```

There is **no** A→susceptibility, M/D→recovery-capacity, or E→fragility edge. The ladder is
architecturally disconnected from the substrate except for one support scalar.

---

## 3. Proposed architecture

### 3.1 State vector — reuse persisted fields

`[DESIGN]` The proposal deliberately does **not** add a new persisted class. It reinterprets the
existing `SuccessionState` fields (`SuccessionState.java:34-56`) with explicit dynamical roles:

| Symbol | Existing field | Range | New role |
|---|---|---|---|
| `H` | `groundDisturbance` | `[0,1]` | Leaky disturbance **history** (not a one-step pulse). Drives suppression and damage memory. |
| `D` | `degradationProgress` | `[0,4]` | Recoverable **structural scar**. The severity ladder variable. |
| `R` | `recoveryProgress` | `[0,4]` | Recovery **ladder**. Advances only through the recovery gate. |
| `P` | `regenerationPotential` | `[0,1]` | Biological **capital** (propagules, survivors, seed bank). |
| `S_e` | `ecologicalStability` | `[0,1]` | Bounded **resilience**, relaxing toward a substrate-derived target; **no additive ratchet**. |
| `soilMaturity` | `soilMaturity` | `[0,1]` | Unchanged; still driven by `SuccessionProcess`. |
| `stage` | `stage` | enum | Derived from `D`/`R` by the existing threshold functions. |

`vegetationCondition` remains a visible-composition variable driven by `D`/`H`; it is not a new
dynamical degree of freedom.

**Why reuse rather than add fields.** The deployed JAR was built from a dirty tree that lacks
`lastDisturbanceTick` and the pending queue (Phase-0 verification). Adding new persisted fields
forces another schema migration and another divergence between deployed and working tree. Reusing
fields keeps NBT stable (`SuccessionState.java:205-299`) and makes the redesign testable against the
existing persistence tests.

### 3.2 Substrate coupling contract

`[DESIGN]` Define bounded normalized substrate inputs:

```
Â = A/(1+A)          M̂ = M/(1+M)          D̂ = D_sub/(1+D_sub)
E ∈ [0,1]            S_sub ∈ [0,1]
```

where `D_sub` is `fieldDepth` (substrate depth), **not** the ecological scar `D`.

Three bounded modifiers:

```
susceptibility     χ   = clamp(1 + α_A·Â + α_E·E − α_S·S_e − α_D·D̂ − α_M·M̂, 0.5, 1.5)
carrying capacity  P_max = clamp(P0 + a_M·M̂ + a_D·D̂ − a_E·E, P_min, 1)
resilience target  S*  = clamp(s0 + s_P·P + s_M·M̂ + s_D·D̂ + s_S·S_sub − s_H·H − s_E·E, 0, 1)
```

Directional semantics:

| Driver | Effect on ecology | Rationale |
|---|---|---|
| `A` activation | ↑ susceptibility | Acute perturbation makes ground easier to damage. |
| `M` memory | ↑ `P_max`, ↑ `S*`, ↓ susceptibility | Retained organic legacy is recolonisation capital. |
| `D_sub` field depth | ↑ `P_max`, ↑ `S*`, ↓ susceptibility | Deep structure holds roots, water, and propagules. |
| `E` extent | ↓ `P_max`, ↓ `S*`, ↑ susceptibility | Cumulative physical removal is lost substrate volume; it is **not** the same as depth. |
| `S_e` resilience | ↓ susceptibility | Intact biotic structure resists damage. |
| `S_sub` structural resistance | ↑ `S*` | Substrate structure supports ecological resilience. |

**E is distinct from D.** `[SOURCE]` E is a monotone cumulative ledger of removed block-equivalents
(`SubstrateState.java:268-279`); `fieldDepth` is an intensive, relaxable structural field. E may
contribute to `D_sub` through `depthLedgerExtentGain` (`ParameterSet.java:186`) but must never
replace it. In the proposed ecology, E enters only as an **external** degradation of capacity; the
ecological model does not produce E. This is deliberate and is what makes the loop non-runaway
(§6.3).

### 3.3 Dynamics (summary; full derivation in the companion document)

`[DESIGN]`

```
H'  = H·e^(−Δt/τ_H) + (1−H)·(1 − e^(−η_H·U))                         (leaky history)
ΔD  = (1 − D/4)·[1 − exp(−U·(κ_u + κ_h·H)·χ·(1 − ρ_e·S_e))]           (damage, saturating)
q   = clamp(1 − H/H_q, 0, 1)                                           (recovery gate)
P'  = P + κ_P·q·(P_max − P)·Δt − κ_L·U·P                               (capital)
D'  = D − κ_D·q·P·D·Δt                                                (first-order repair)
R'  = R + κ_R·q·P·(1 − R/4)·Δt                                        (recovery ladder)
S_e'= S_e + (S* − S_e)·(1 − e^(−Δt/τ_S))                               (bounded resilience)
```

`U` is normalized event energy (`weight / REFERENCE`, capped at `MAX_PER_STEP=2.0`). The `(1−D/4)`
factor guarantees `D≤4`; `(1−R/4)` guarantees `R≤4`; `P_min>0` prevents an absorbing barren state.

### 3.4 Disturbance bus — exactly once

`[DESIGN]` Replace the two divergent delivery paths (regional increment vs local fresh accumulator)
with one **disturbance packet** consumed exactly once:

```
DisturbancePacket {
    long  sequence;      // monotonic, assigned at accept
    long  tick;          // world-time tick of the event
    ChunkPos chunk;      // exact chunk of the event
    EventType type;      // may be null for integration boundary
    double energy;       // weight/REFERENCE, clamped
}
```

Delivery contract:

1. **Accept** appends to a bounded per-chunk coalescing queue and assigns `sequence`.
2. **Claim** (first time a region owns the chunk) drains the queue once into regional history and
   local history, marking each packet consumed by `sequence`.
3. **Step** consumes the chunk's **fresh** energy exactly once and advances the local ladder.
4. **Persistence** stores the high-water `sequence` per chunk; replay of an already-consumed packet
   is a no-op.
5. **Split/merge** transfers extensive counters by summation and intensive succession/stress by
   area-weighted mean (with conservative max for `lastDisturbanceTick`); see
   `DISTURBANCE_ACCOUNTING_AUDIT.md` §6.

The bus makes the regional and local ladders consume the **same** event exactly once, removing the
current double-counting/loss asymmetry.

### 3.5 Locality and migration

`[DESIGN]`
- Ecological state is keyed by `(world, chunk)` (`LocalEcologyState`, `RegionEcologyManager` local
  map). Region identity is only an aggregation view; it must not be the ecological unit of record.
- Neighbour influence is bounded: propagule pressure and disturbance spread are capped by
  `SpatialEcology.NEIGHBOUR_INFLUENCE_MAX`, and spread is gated to undisturbed healthier ground
  (`SuccessionModel.transitionZoneNeighbourPressure`, `:376-389`).
- On split/merge, local units survive by chunk key; retired identities are never reused. This
  already partially holds (`LocalKey` keying) and must be extended to `SuccessionState`/`RegionHistory`
  transfer.

---

## 4. What changes and what does not

| Element | Current | Proposed | Change? |
|---|---|---|---|
| `SuccessionState` fields | 9 fields | Same fields, new semantics | No schema change |
| `SuccessionModel.update` signature | `(state, disturbance, support, tick)` | Same public shape; internal dynamics replaced | Internal |
| `DisturbanceInterpreter` weights | `FORESTRY=1.0`, `MINING=0.12`, `REFERENCE=6.0`, `MAX_PER_STEP=2.0` | Unchanged | No |
| Recovery support | mean-tension scalar | Replaced by `q(H)` gate + substrate `P_max`/`S*` | Yes (design) |
| Stability | additive `+increment·0.08` | Relaxation to `S*` | Yes (design) |
| E semantics | extent ledger | Unchanged; new ecological consumer only | No |
| Weather | world-level flag | Unchanged here; see weather audit | No |
| Persistence | NBT | Same keys; add bus high-water only if bus is adopted | Minimal |

**Not changed by this document:** no coefficient, threshold, equation, JAR, or Git state. All
numeric parameters in §5 are proposals for a follow-up implementation and calibration campaign.

---

## 5. Parameter set (design proposal)

`[DESIGN]` Values chosen so that a single isolated tree produces a visible but sub-threshold scar,
repeated delivery accumulates, and quiet recovery completes on a minutes timescale.

| Parameter | Value | Units | Role |
|---|---:|---|---|
| `τ_H` | 90 | s | Disturbance-history decay |
| `η_H` | 1.5 | — | History loading per unit energy |
| `H_q` | 0.30 | — | History above which recovery is fully suppressed |
| `κ_u` | 1.2 | — | Base damage per unit energy |
| `κ_h` | 2.0 | — | History-amplified damage |
| `ρ_e` | 0.5 | — | Resilience damage resistance |
| `α_A` | 0.25 | — | Activation susceptibility |
| `α_E` | 0.20 | — | Extent susceptibility |
| `α_S` | 0.30 | — | Resilience protection |
| `α_D` | 0.20 | — | Depth protection |
| `α_M` | 0.15 | — | Memory protection |
| `P0` | 0.35 | — | Base carrying capacity |
| `a_M` | 0.35 | — | Memory → capacity |
| `a_D` | 0.25 | — | Depth → capacity |
| `a_E` | 0.20 | — | Extent → capacity loss |
| `P_min` | 0.05 | — | Capacity floor (no absorbing barren state) |
| `κ_P` | 1/45 | s⁻¹ | Capital regrowth |
| `κ_L` | 1.0 | — | Capital loss per unit energy |
| `κ_D` | 1/45 | s⁻¹ | Scar repair |
| `κ_R` | 1/20 | s⁻¹ | Recovery-ladder advance |
| `τ_S` | 30 | s | Resilience relaxation |
| `s0` | 0.10 | — | Base resilience target |
| `s_P` | 0.35 | — | Capital → resilience |
| `s_M` | 0.20 | — | Memory → resilience |
| `s_D` | 0.20 | — | Depth → resilience |
| `s_S` | 0.15 | — | Substrate structure → resilience |
| `s_H` | 0.30 | — | History → resilience loss |
| `s_E` | 0.20 | — | Extent → resilience loss |

All modifiers are clamped to `[0.5,1.5]`; all state variables are clamped to their documented
ranges on every write, preserving the existing `SuccessionState` write-validation contract.

---

## 6. Behavioural properties A–H

The proposal is required to satisfy A–H. The table states the mechanism; proofs and simulations are
in `ECOLOGICAL_DYNAMICS_DERIVATION.md`.

| Property | Requirement | Mechanism |
|---|---|---|
| **A. Isolated disturbance** | One event must not shatter the unit. | Saturating `1−e^(−·)` damage; one tree peak `D≈0.115` (design simulation). |
| **B. Repeated accumulation** | Repeated events must accumulate to severe scar. | `(1−D/4)` saturating accumulation; `0.14 trees/s` reaches `D≥3` after ~22 trees / 158 s (design simulation). |
| **C. Structural persistence** | Scar must persist while pressure persists. | `q=0` when `H>H_q`; `E` lowers `P_max`, slowing repair. |
| **D. Real recovery** | Quiet must actually restore the unit. | `q→1`, `P→P_max`, `D→0`, `R→4`, `S_e→S*`. |
| **E. Quiet-period history** | Past quiet must matter, but not permanently. | `H` and `E` retain history; legacy `E=0.8` recovers slower (design simulation). |
| **F. Bounded stability** | No ratchet; resilience must be bounded and reversible. | `S_e` relaxes to bounded `S*`; no additive term. |
| **G. Locality** | A disturbance must affect the place it happened. | Chunk-keyed state; bounded neighbour terms. |
| **H. No runaway collapse** | No absorbing dead state; bounded response. | `P_min>0`, `P_max≥P_min`, `D≤4`, `S_e∈[0,1]`, `q>0` eventually. |

---

## 7. Coupling-loop stability argument (summary)

`[DESIGN]` The substrate → ecology edges are all bounded monotone maps into `[0.5,1.5]` or `[0,1]`.
The ecology → substrate edges are the existing `EndogenousCoupling` increments, which are at most
`4.0e-4` (M) and `4.0e-5` (D) per 0.25 s step and saturate with headroom `(1−M/M_max)`,
`(1−D/D_max)`. Critically, **ecology never produces E**: E is only increased by external physical
removal (`ChunkTensionManager.java:69,110`). Therefore the only positive-feedback path that could
run away (E → lower capacity → more damage → more E) does not close. The remaining loop is
negative-feedback: M/D raise recovery capacity, recovery raises M/D only through the small bounded
gains. No eigenvalue exceeds 1 in the linearized quiet state because both sides are contraction
maps. The full argument and the 200,000-step boundedness test are in
`ECOLOGICAL_DYNAMICS_DERIVATION.md` §8.

---

## 8. Migration and compatibility

`[DESIGN]`
1. **NBT**: existing keys are reused; `stage` is recomputed from `D`/`R` on load. A pre-redesign
   record with `D=0, H=0, P=default, S_e=default` starts HEALTHY.
2. **Deployed-vs-working divergence**: the deployed JAR lacks `lastDisturbanceTick` and the pending
   queue. The bus high-water mark must be added only in the implementation branch, not assumed
   present in the deployed baseline.
3. **Rollback**: because no new fields are introduced, reverting the model code restores the old
   ladder reading the same NBT (with the caveat that old `S_e` may be >1? No — clamped to `[0,1]`).
4. **Telemetry**: keep `SuccessionTelemetry` schema; add optional `H`, `q`, `P_max`, `S*` fields
   behind the existing gate.

---

## 9. Unresolved questions

`[DESIGN]`
- Calibration of `κ_u`, `κ_h`, `H_q` against the live event mix (forestry vs mining) is not yet
  done; the design simulation used a single average tree energy.
- Whether `E` should also raise `H` (physical ground removal is itself a disturbance) or only lower
  capacity. The proposal currently does the latter to keep E distinct from D.
- Whether `R` should be a separate ladder at all, or derived monotonically from `D` and `P`. It is
  retained to preserve the existing stage thresholds and tests.
- Interaction with `SuccessionProcess` cover/soil: the redesign leaves the environmental ladder
  unchanged, so the two ladders can still diverge. A follow-up must define whether cover is driven
  by `D`/`P` or remains independent.

---

## 10. References

- `src/main/java/com/utdmod/ecology/SuccessionModel.java:314-435`
- `src/main/java/com/utdmod/ecology/SuccessionState.java:34-56,205-299`
- `src/main/java/com/utdmod/ecology/LocalEcologyState.java:43-49,193-211`
- `src/main/java/com/utdmod/ecology/RegionEcologyManager.java:621-752,1481-1487,1600-1767`
- `src/main/java/com/utdmod/ecology/DisturbanceInterpreter.java`
- `src/main/java/com/utdmod/ecology/SuccessionProcess.java`
- `src/main/java/com/utdmod/tension/SubstrateState.java:268-279`
- `src/main/java/com/utdmod/tension/ParameterSet.java:117,186,204`
- `src/main/java/com/utdmod/coupling/EndogenousCoupling.java:62-76,128-158`
- `analysis/AWE_LIVE_VALIDATION/S3B_ARCHITECTURAL_REACHABILITY_AUDIT/AUDIT_REPORT.md`
- `analysis/AWE_LIVE_VALIDATION/SESSIONS/session-00/S3B_DIAGNOSIS_RUN1.md`
