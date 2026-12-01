# AWE-3 — Source Attribution

**Baseline commit:** `6a997755b235f5bd84590bc8d583b8cd8560973e`
**Stage:** AWE-3, endogenous substrate coupling
**Status:** engineering complete; live Minecraft `NOT EXERCISED`
**Evidence:** `analysis/AWE3_VALIDATION/source_attribution.csv` (600 rows), `experiments.csv` (C2, C6)
**Implementation:** `src/main/java/com/utdmod/tension/FieldAttribution.java`

---

## 1. The required partition

For every substrate variable `X ∈ {A, M, D, B, S}` the derivative computed in
`FieldDerivative.computeUnified` is partitioned at the **point of term evaluation**:

```
dX = F_intrinsic(X) + F_transport(X) + G_endo(X) + U_ext(X)
```

The partition is **not** inferred from the final value, a finite difference, or a replay
comparison. Each of the four buckets is filled from the exact local variables that the operator
already computes, before they are summed into `dX`. This is the only way to guarantee that a
term is neither double-counted nor relabelled.

`FieldAttribution` stores a `5 × 4` array:

| Kind index | Name | Meaning |
|---|---|---|
| 0 | `INTRINSIC` | local reaction terms of the original operator |
| 1 | `TRANSPORT` | inter-chunk advection/diffusion and organisation-ledger coupling |
| 2 | `ENDOGENOUS` | the AWE-3 ecological source `G_endo` |
| 3 | `EXTERNAL` | the externally supplied perturbation `U_ext` |

Production integration passes `attribution = null`, so the collector is never allocated and the
production path pays **zero** attribution cost. Evidence harnesses reuse one instance across steps,
so the 600-row file allocates once.

---

## 2. Exact term assignment per variable

The assignments below are the literal `attribution.set(...)` calls in
`FieldDerivative.computeUnified`.

### Activation `A`

```
F_intrinsic = -dissipation
F_transport = 0.75 · transportDrive
G_endo      = 0
U_ext       = responseGain · inputDrive
```

Activation's only positive exogenous input is the external perturbation. The factor `0.75` is the
existing transport weight in the unmodified operator; it is **not** an AWE-3 coefficient. AWE-3
adds nothing to `A`.

### Memory `M`

```
F_intrinsic = saturation + forgetting
F_transport = antiDiffusion + diffusionM
G_endo      = G_M = κ_M · σ_M · max(0, 1 − M/M_max)
U_ext       = 0
```

Memory formation and forgetting are local; the two diffusion terms are spatial; the ecological
source is the retained-organic increment. These are physically and temporally distinct quantities,
so the split is not cosmetic.

### Depth `D`

```
F_intrinsic = (ledger − organizationLedger)·growthFactor − depthDecay
F_transport = organizationLedger·growthFactor + depthDiffusion
G_endo      = G_D = κ_D · σ_D · max(0, 1 − D/D_max(M))
U_ext       = 0
```

The Depth ledger contains one term driven by the spatially organised field
(`depthLedgerOrganizationGain · organization · activityGate`). That single term is assigned to
`TRANSPORT` because it is the ledger's representation of cross-chunk structural organisation; every
other ledger contribution, plus decay, is intrinsic. The depth Laplacian is transport.

### Baseline `B`

```
F_intrinsic = localDrive + decayB
F_transport = regionalPull
G_endo      = 0
U_ext       = 0
```

`regionalPull` is the estimator's pull toward the regional aggregate and is the only inter-chunk
term. AWE-3 adds nothing to `B`.

### Structural resistance `S`

```
F_intrinsic = organizationBuild + recenter
F_transport = 0
G_endo      = 0
U_ext       = −(impulseLoss + rateLoss)
```

The external term is negative by construction: external impulses and burst rate can only *damage*
structural resistance. AWE-3 adds nothing to `S`.

---

## 3. Measured partition (C6)

C6 runs 120 steps with a non-zero ecological source on every step and two external impulses
(steps 40 and 41), recording all five variables each step. The 600 rows are in
`source_attribution.csv`.

### Residual

```
max |dX − (F_intrinsic + F_transport + G_endo + U_ext)| = 4.33680868994e-19
```

This is floating-point round-off at the 1e-19 level, i.e. the partition is exact to machine
precision. The check `C6_attribution.max_partition_residual` is `PASS`. No tolerance beyond
`1e-12` was needed.

### Contribution magnitudes across the 600 rows

| Bucket | Max absolute contribution |
|---|---:|
| `F_intrinsic` | `6.55385e-3` |
| `F_transport` | `5.3225e-4` |
| `G_endo` | `2.55e-4` |
| `U_ext` | `8.29967e-3` |

- `G_endo` is non-zero in **240 / 600** rows (the Memory and Depth rows of every step).
- `U_ext` is non-zero in **2 / 600** rows (the two impulse steps, on Activation).
- `G_endo` is exactly zero for Activation, Baseline and Structural Resistance in **all** rows,
  which directly demonstrates that the source is not leaking into other variables.
- `U_ext` is exactly zero for Memory and Depth in all rows, which demonstrates that external
  forcing and endogenous forcing are not conflated.

---

## 4. Separability controls

The attribution is not merely a bookkeeping identity; the four buckets can be varied
independently.

| Control | Result | Evidence |
|---|---|---|
| Zero source vs uncoupled baseline | Bit-identical (`0.0` delta) | `C1_zero_coupling.uncoupled_overload_equivalence` |
| Source-only measurement | `G_M = 2.72e-4`, `G_D = 2.30862e-5`; equals the attributed value | `C2_isolation.*`, `experiments.csv` |
| External-only perturbation | Activation differs from baseline (`1.8987e-5`); Memory/Depth unaffected | `ControlD.external_only` |
| External and endogenous together | Activation is driven by external, Memory/Depth by endogenous; the two are separable | `ControlD.external_and_endogenous_separable` |
| Ecology present, coupling disabled | Exactly equals the substrate-only trajectory (delta `0.0`) | `ControlB` |
| Coupling enabled | Memory exceeds the disabled run by `0.0366223465951` | `ControlC` |

The C2 measured increments match the attributed increments to within `1e-12`, confirming that the
number recorded in the attribution is the same number applied to the state.

---

## 5. Why this is not double counting

| Question | Answer |
|---|---|
| Is `G_M` hidden inside intrinsic Memory formation? | No. Intrinsic formation is gated by Activation above threshold; `G_M` is driven by litter/soil and is non-zero even when `A = 0`. The C6 rows show them as separate columns at the same step. |
| Is `G_D` hidden inside the Depth ledger? | No. The ledger is driven by activation, flow, aspect, organisation and baseline; `G_D` is driven by soil and woody structure. They are recorded separately and summed explicitly. |
| Does the transport bucket contain reaction? | No. Only the actual advective/diffusive terms and the organization-ledger term (which is by definition spatial organisation) are assigned to transport. |
| Are external impulses ever folded into intrinsic? | No. `U_ext` is the `responseGain · inputDrive` term and the `−(impulseLoss + rateLoss)` term only. C6 records them under `EXTERNAL`. |
| Is the partition only true at the start? | No. It is checked on every one of the 600 recorded variable-steps, including both impulse steps and every state range visited. |

---

## 6. Production cost

`FieldAttribution` is opt-in. `ChunkTensionData.integrateAllSubstrateStates` calls
`SubstrateState.integrateCopy(..., endogenous)` **without** an attribution argument, which resolves
to the `attribution = null` overload. The `if (attribution != null)` block is therefore not entered
in production: no array is allocated, no `reset()` runs, no `set()` runs. The performance report
confirms that the only measured cost of the coupled path is the source evaluation itself
(~`5.09 ns` per call in isolation) plus a constant `+32 bytes/chunk-step` allocation that is present
with or without attribution.

---

## 7. Explicit limitations

- Attribution is a **per-derivative-term** partition. It does not attempt to attribute the Euler
  update or clamp; those are applications of `dX`, not sources of `dX`.
- The organization-ledger term is classified as `TRANSPORT` because it is the ledger's spatial
  organisation contribution. This classification is documented here so it cannot be mistaken for a
  hidden reaction term.
- No live Minecraft attribution was collected. The live verdict is `NOT EXERCISED`.
