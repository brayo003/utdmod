# STAGE 5A — Interface Audit: Physical UTD Substrate → Simulation → Agent Observation

**Task:** Stage 5A Phase I. **Kind:** strictly read-only code inspection. **Date:** 2026-12-13.
**Sources inspected:** `multi_agent/ma_env.py`, `multi_agent/b5_1_direct_m/b51_obs_adapter.py`,
`UTD_STAGE_C_CALIBRATION/scripts/faithful_marl_env.py`, `scripts/java_faithful_substrate.py`.
**No production code, coefficient, reward, observation architecture or existing artifact was modified.**

Evidence tags: **OBSERVED** (read in source) / **RECOMPUTED** / **INFERRED** / **UNKNOWN**.

---

## 1. Observation dimensionality and ordering (OBSERVED)

`OBS_DIM = 6 + 6*4 + 2 = 32` (`ma_env.py:76`). Assembly in `ma_env._obs_single` (`ma_env.py:142-149`):

| Block | Cells | Absolute indices | Contents (per block) |
|---|---|---|---|
| 0 | self cell `(x,y)` | 0–5 | `[A, M, D, B, S, res_norm]` |
| 1 | North `(0,−1)` | 6–11 | `[A, M, D, B, S, res_norm]` |
| 2 | South `(0,+1)` | 12–17 | `[A, M, D, B, S, res_norm]` |
| 3 | West `(−1,0)` | 18–23 | `[A, M, D, B, S, res_norm]` |
| 4 | East `(+1,0)` | 24–29 | `[A, M, D, B, S, res_norm]` |
| — | position | 30, 31 | `[x/(w−1), y/(h−1)]` |

- **Field order** inside every block: `OBS_FIELDS = (activation, memory, fieldDepth, baseline, structuralResistance)` then `res_norm` (`ma_env.py:80`, `_block_on` at `ma_env.py:131-135`).
- **M global indices** = `(1, 7, 13, 19, 25)` (`b51_common.py`; `b51_obs_adapter.obs_M_channel`).
- **Neighbour set** is radius-1 **von-Neumann only** — no diagonals (`ma_env.py:146`).
- **Out-of-grid neighbours** → `np.zeros(6)` (`ma_env.py:147-149`); i.e. the agent cannot distinguish "wall/void" from "a cell whose five fields are all exactly 0 and resource 0".

## 2. Normalization, clipping, scaling (OBSERVED / RECOMPUTED)

| Field | Transform | Notes |
|---|---|---|
| `res_norm` | `resource[y,x] / max(1.0, initial_resource)` | `initial_resource = 100.0` → typical full-cell value `≈1.0`; no clip, but resource ≤ 100 keeps it ≤ 1 in practice (`ma_env.py:133`, `faithful_marl_env.py:172`) |
| position | `x/(w−1)`, `y/(h−1)` | ∈ [0,1] |
| `A, M, D, B, S` | **none** | raw substrate values, no rescaling, no standardization, **no clipping** (`ma_env.py:134-135`) |

**RECOMPUTED scale disparity (a representational hazard, not a change):** the substrate impulse is
`0.12`, so `A` at an active/deposited cell is O(0.1) and decays to ~1e-5; `M` grows toward its maximum
`memoryMaximum = 2.0` (B6 target ended at `M = 0.7041`). Passing both raw into a neural net means `A`
may sit ~4 orders of magnitude below `M`, and `S` sits at 0.5. Without normalization, `A` (and `S`,
and small `D/B` deviations) are numerically small relative to `M`.

## 3. Information-loss analysis — Physical UTD → Simulation → Observation (required mapping)

```
PHYSICAL (Java)            SIMULATION (Python)                     OBSERVATION (per agent)
A, M, D, B, S per cell  →  AccelGrid states (same five vars)   →   radius-1 von-Neumann:
(incl. transport, decay)   integrated with INTEGRATION_DT=0.25       self + N + S + W + E
resource field          →  resource[y,x] in [0, cap]           →   res_norm = res / 100
grid (32×32)            →  np arrays 32×32                     →   only 5 cells visible
```

**Information present physically but NOT in the observation:**

1. **Beyond radius 1** — any structure ≥2 cells away is invisible; the agent sees a 5-cell cross only.
2. **Diagonals** — 4 of the 8 neighbours are never observed.
3. **Temporal history** — the observation is **instantaneous** (single step); no frame-stacking, no
   velocity, no memory of prior observations (`_obs_single` returns the current blocks only). The
   agent cannot directly perceive "M is increasing" vs "M is high".
4. **Source / creator identity** — no agent id, no deposition time, no authorship (`obs_layout().sender_state_present = False`).
5. **Global field statistics** — no aggregate, no gradient beyond the immediate cross.
6. **Transport / causal operators** — the physical transport that *changes* states is not exposed.
7. **`S` near-constancy** — `S` inits at `sNeutral = 0.5` (`java_faithful_substrate.py:70,514`) and
   evolves only through a small build gain; N1 measured `S ≡ 0.5` (std = 0) in its conditions. The
   interface *carries* S but S may carry little usable information over short horizons (**UNKNOWN** in general).

**Information preserved:**

- The five substrate variables are **dimensionally distinct** in the observation.
- **Neighbour direction is distinguishable** (blocks are ordered and direction-specific) — the agent
  *can* in principle tell "high M to my N" from "high M to my E".
- `res_norm` and position are provided.

## 4. Does the Python interface faithfully represent the Java substrate? (OBSERVED / partial)

- The substrate physics lives in `scripts/java_faithful_substrate.py` (`JParams`, `INTEGRATION_DT_SECONDS
  = 0.25`, memory formation/decay/diffusion, transport gains), and the two-agent sim reuses an
  accelerated backend with a **parity requirement** (bit-identity, float64, no FMA contraction) recorded
  in the project memory. The observation is built from the same five variables the substrate integrates.
- **UNKNOWN (not verified here):** whether the accelerated backend used by the two-agent env is
  bit-identical to the Java reference **for the exact fields/regimes** an interpretation benchmark would
  probe. This is an existing project constraint, not a new finding; the audit flags it rather than
  asserting parity.

## 5. Confounder / proxy assessment (required)

| Risk | Finding |
|---|---|
| **`res_norm` as a proxy for substrate** | Substrate drives resource: deposition increases `A,D` → regen inhibition `1/(1+A+D)` (`faithful_marl_env.py:134`); a harvested cell is depleted (low `res_norm`). So `res_norm` **correlates** with recent activity and can leak "where activity happened" even when M is ablated. **A resource-only predictor is a required baseline** to bound this. |
| **`res_norm` as a confounder for M** | In `resource_only` obs mode, A/M/D/B/S are zeroed but `res_norm` remains; any apparent M-exploitation must be shown *not* attributable to `res_norm`. |
| **`m_ablation` mode** | zeroes M (index 1) in every block; A/D/B/S and `res_norm` remain (`b51_obs_adapter`, `ma_env` obs_mode). |
| **`resource_only` mode** | zeroes A/M/D/B/S; only `res_norm` + position remain. |
| **Spatial scramble (Arm C of B5.1)** | permutes the M value reported in observation blocks (multiset preserved, spatial structure destroyed); does **not** touch substrate (`b51_obs_adapter.py:112-130`). |

## 6. Interface limitations (summary)

1. Radius-1 cross only (no diagonals, nothing ≥2 away).
2. Instantaneous (no temporal context) → temporal prediction is not directly observable.
3. No source/creator/metadata channel → **source identity is fundamentally unobservable if the
   physical state is identical** (this is the Stage 5A Task-D question; the interface gives no source
   bit).
4. Raw, non-standardized fields with a large `A`≪`M` scale disparity.
5. `S` effectively constant; `D/B` slow and possibly low-variance over short windows.
6. Out-of-grid neighbours indistinguishable from all-zero cells.

## 7. Required output — explicit mapping table

| Physical UTD state | Simulation representation | Agent observation | Loss |
|---|---|---|---|
| `A` (activation) per cell | `AccelGrid.states[(x,y)].activation` (float64) | block f0, **raw**, self+N/S/W/E | values beyond radius-1; history; rescaled context |
| `M` (memory) per cell | `...memory` | block f1, raw | as above |
| `D` (fieldDepth) | `...fieldDepth` | block f2, raw | as above |
| `B` (baseline) | `...baseline` | block f3, raw | as above |
| `S` (structuralResistance) | `...structuralResistance` (init 0.5) | block f4, raw | near-constant; little variance |
| resource | `resource[y,x]` | `res_norm = res/100` | absolute level; only own/neighbour cells |
| grid geometry | 32×32 arrays | position `[x/(w−1), y/(h−1)]` | global layout |
| transport/decay operators | integration functions | **not observed** | causal operators entirely hidden |
| agent identity/source | n/a | **not observed** | source fundamentally hidden |

**Bottom line (Phase I):** the interface **preserves the five UTD variables and neighbour direction**,
but it presents only a **radius-1, instantaneous, non-standardized, source-agnostic** snapshot. Any
claim of "interpretation" must be established *within* these limits, and `res_norm` must be controlled
as a substrate proxy.
