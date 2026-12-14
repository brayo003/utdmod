# Observation Pipeline Audit — Phase 12B

**Scope.** Verify that each backend's substrate state is converted into the intended observation, that the documented dimensions/ordering/masks hold, that the substrate channels carry real backend-specific information, and that the policy parser reads the cells/channels it claims to.

**Evidence.** `results/stage_a_forensics.json` (`observation_delivery`, `substrate_execution`), `results/stage_b_sensitivity.json` (`observation_action_sensitivity`).

---

## 1. Declared layouts (source)

`observation_adapter.py`:

- **Capacity-controlled (CC):** `5 cells × 6 channels + 2 position = 32`.
  - channel 0 = normalised resource (common task),
  - slots 1..5 per cell = per-substrate fields with an explicit occupancy mask (`slot_mask`),
  - cells in `VON_NEUMANN` order `(centre, N, S, W, E)`.
- **Native:** `5 resource + 5·native_channels + 2 position`; dims vary.

| Model | Substrate | Native dim | CC dim | Native channels |
|---|---|---|---|---|
| A1 | pheromone | 12 | 32 | 1 |
| A2 | pheromone | 12 | 32 | 1 |
| B | environmental stigmergy | 17 | 32 | 2 (T+, T−) |
| C | UTD | 32 | 32 | 5 (A, M, D, B, S) |
| D | none | 7 | 32 | 0 |

## 2. Dimension verification

Measured `obs.size` for every model × mode matches the table exactly (`dims_ok = true`). No silent padding or truncation: native sizes are the true concatenations, and CC is always 32.

## 3. Structural-zero masks

CC slot masks (`observation_adapter.py:36‑50`):

```
A_pheromone : (True,  False, False, False, False)
B_stigmergy : (True,  True,  False, False, False)
C_utd       : (True,  True,  True,  True,  True)
D_none      : (False, False, False, False, False)
```

For every model, every masked-OFF slot was verified to be **exactly 0.0** in the delivered vector (`structural_zeros_ok` = True for A1/A2/B/C/D). A masked-OFF slot is therefore distinguishable from a measured zero.

## 4. Do substrate channels carry real, backend-specific information?

Controlled experiment: apply the **same** `harvest_in_place` action stream for 40 steps on all backends, then read agent 0's CC observation at the same task state.

Raw CC channels at the sampled centre cell (slot 0, slot 1):

| Model | slot 0 | slot 1 | Interpretation |
|---|---|---|---|
| A1 | 1.8653 | 0.0 | pheromone present; other slots structural zero |
| A2 | 1.8653 | 0.0 | same (constant vs quality deposition coincides under full-yield harvest) |
| B | 1.8653 | 1.8653 | T+ **and** T− delivered; their difference cancels |
| C | 0.1723 | 0.0 | activation present; memory not yet formed at t=39 |
| D | 0.0 | 0.0 | no substrate |

The vectors **differ across backends**, so the observation pipeline does transmit substrate information. Two important nuances were found:

1. **B's two fields are both delivered** (T+ = T− = 1.8653 here). `parse_observation` collapses B to `T+ − T−`, which is structurally non-positive (see `POLICY_SENSITIVITY_REPORT.md`, finding C5). The *pipeline* is correct; the *scalar reduction used by the policies* discards B's attraction.
2. **C's memory is zero early.** UTD memory is threshold/timer-gated and forms after roughly 60 steps of repeated deposition (probe: memory 0 at k≤30, 0.0181 at k=60, 0.160 at k=120). The Stage‑2 `access_fraction` metric therefore reports 0 for early C even though activation is already non-zero. This is a reporting limitation, not a wiring defect.

## 5. Parse fidelity

After 10 harvest steps, parsed signals were compared with direct `substrate.value(...)` reads:

| Model | Max abs parse−direct | Note |
|---|---|---|
| A1/A2 | 1.94e‑8 | observations are stored `float32`; direct values are `float64` |
| B | 0.0 | net T+ − T− both zero at this state |
| C | 0.0 | memory both zero at this state |
| D | 0.0 | no signal |

The 1.94e‑8 difference for A is float32 storage precision, not an indexing error. Indices map correctly: CC `resource = obs[k*6+0]`, `slot s = obs[k*6+1+s]`, `position = obs[30:32]`; native `resources = obs[0:5]`, then per-cell substrate blocks, then `obs[-2:]`.

## 6. Cross-backend observation differences (controlled, Stage B)

Holding the task state fixed and producing three valid substrate states (none / deposited at own cell / deposited at the north neighbour):

| Model | primary signal, none / own / north |
|---|---|
| A1 | 0 / 1.8842 (own) / 1.8842 (north) |
| A2 | 0 / 1.8842 / 1.8842 |
| B | 0 / 1.8842 / 1.8842 (primary = T+) |
| C | 0 / 0.1600 / 0.1600 (primary = memory) |

The observation vector changes with substrate state for all four backends, and the change is localised to the substrate channels. **Observation sensitivity is established.**

## 7. Classification

| Category | Verdict |
|---|---|
| Observation wiring defect | **No** |
| Dimension/ordering/mask defect | **No** |
| Stale/incorrect observation delivered to policy | **No** |
| Substrate channels empty or backend-swapped | **No** (all delivered; B's net scalar is the exception discussed) |

**Qualification (C5/C6):** B's delivered T+ is real, but the Phase‑12A scalar reduction (`T+ − T−`) and the `access` metric (positive net signal) make B appear inert. C's early memory is genuinely zero, so "no substrate signal" early on is a property of UTD's formation gate, not a wiring fault.
