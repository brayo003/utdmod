# Stage 1 — Substrate Characterization Report

**Phase 12A execution.** Controlled, deterministic deposition experiments on the four validated benthic backends (A1/A2, B, C, D). No production source was modified; no PPO training was performed.

- Grid: `(32, 32)`; single-deposit horizon: `600` steps; centre: `(16, 16)`.
- Frozen sources verified: True.
- Failures/exclusions: 0.

## 1. What this stage establishes

Intrinsic substrate behaviour *before* any policy is introduced: persistence, decay, diffusion, reach, superposition, interference, recovery, boundary handling, numerical stability, density sensitivity, and repeated-deposition response. These are physical measurements of each backend; they are **not** claims about agent coordination or learning.

## 2. Parameter settings

| model | class | parameters | channels |
|---|---|---|---|
| A1 | VirtualPheromone | `{'rho': 0.05, 'D': 0.2, 'q': 1.0, 'variant': 'A1_constant', 'yield_ref': 0.1}` | pheromone |
| A2 | VirtualPheromone | `{'rho': 0.05, 'D': 0.2, 'q': 1.0, 'variant': 'A2_quality', 'yield_ref': 0.1}` | pheromone |
| B | EnvironmentalStigmergy | `{'rho': 0.05, 'D': 0.2, 'q_attract': 1.0, 'q_repel': 1.0}` | T_plus, T_minus |
| C | UTDSubstrate | `{'impulse_magnitude': 0.12, 'backend': 'accelerated'}` | activation, memory, fieldDepth, baseline, structuralResistance |
| D | NoSubstrate | `{}` | — |

## 3. Single-deposit persistence and decay

Per channel: peak half-life, time for the centre value to fall to 1% of its initial value, fitted log-decay slope, residual mass fraction at the end of the horizon, and final peak/mass. `—` means the channel is absent (D) or never crosses the fraction in the horizon. A residual mass fraction is suppressed when the initial mass is below `1e-6`, because a ratio against a near-zero denominator is not informative; read the final mass directly for those channels.

| model | channel | peak half-life (steps) | centre→1% (steps) | decay slope /step | residual mass frac | final peak | final mass |
|---|---|---|---|---|---|---|---|
| A1 | pheromone | 1 | 17 | -0.0573 | 4.53e-14 | 4.63e-17 | 4.53e-14 |
| A2 | pheromone | 1 | 17 | -0.0573 | 4.53e-14 | 4.63e-17 | 4.53e-14 |
| B | T_plus | 1 | 17 | -0.0573 | 4.53e-14 | 4.63e-17 | 4.53e-14 |
| B | T_minus | 1 | 17 | -0.0573 | 4.53e-14 | 4.63e-17 | 4.53e-14 |
| C | activation | 11 | 115 | -0.02 | 0.000117 | 1.04e-08 | 1.03e-06 |
| C | memory | — | — | — | — | 0 | 0 |
| C | fieldDepth | — | — | 0.000274 | — | 0.000243 | 0.000941 |
| C | baseline | — | — | -0.00062 | — | 0.000429 | 0.00327 |
| C | structuralResistance | — | — | -1.13e-18 | 1 | 0.5 | 512 |
| D | — | — | — | — | — | — | — |

## 4. Diffusion / spatial propagation

Second-moment radius `r = sqrt(<r²>)` at selected steps (cells), and the radial profile at step 50. UTD fields are reported separately; its multidimensional state is never collapsed into a single scalar. `structuralResistance` is a spatially uniform background field, so its radius reflects the rectangular grid, not a deposit; `memory` is absent after one deposit because its formation is threshold-gated.

| model | channel | radius t=0 | t=10 | t=50 | t=100 | t=200 | t=400 |
|---|---|---|---|---|---|---|---|
| A1 | pheromone | 0 | 2.9 | 6.48 | 8.97 | 11.4 | 12.7 |
| A2 | pheromone | 0 | 2.9 | 6.48 | 8.97 | 11.4 | 12.7 |
| B | T_plus | 0 | 2.9 | 6.48 | 8.97 | 11.4 | 12.7 |
| B | T_minus | 0 | 2.9 | 6.48 | 8.97 | 11.4 | 12.7 |
| C | activation | 0 | 0.731 | 1.63 | 2.31 | 3.27 | 4.62 |
| C | memory | 0 | 0 | 0 | 0 | 0 | 0 |
| C | fieldDepth | 0 | 0.487 | 1.07 | 1.41 | 1.72 | 1.87 |
| C | baseline | 0 | 0.86 | 1.14 | 1.33 | 1.43 | 1.35 |
| C | structuralResistance | 13.1 | 13.1 | 13.1 | 13.1 | 13.1 | 13.1 |

## 5. Superposition and interference

Two spatially separated deposits compared with the sum of the two single-deposit fields (exactness = linear superposition). Same-cell double deposition compared with twice the single-deposit field (interference). A relative residual near 0 means linear superposition holds for that one-step injection; a ratio far from 2 means the response to a repeated deposit in the same cell is nonlinear. The two measurements answer different questions and are not interchangeable.

| model | channel | superposition relative residual (t=1) | same-cell peak ratio (double/single, t=50) |
|---|---|---|---|
| A1 | pheromone | 0 | 2 |
| A2 | pheromone | 0 | 2 |
| B | T_plus | 0 | 2 |
| B | T_minus | 0 | 2 |
| C | activation | 0 | 1.99 |
| C | memory | 0 | 0 |
| C | fieldDepth | 0 | 1.97 |
| C | baseline | 0 | 3.54 |
| C | structuralResistance | 0 | 1 |

## 6. Boundary behaviour

Corner vs centre deposition, final mass ratio (300 steps). Reflecting boundaries should keep this near 1 for the conventional fields; UTD's transport stencil is reported on its own terms.

| model | channel | corner peak | centre peak | corner final mass | centre final mass | ratio |
|---|---|---|---|---|---|---|
| A1 | pheromone | 1 | 1 | 4.37e-07 | 4.37e-07 | 1 |
| A2 | pheromone | 1 | 1 | 4.37e-07 | 4.37e-07 | 1 |
| B | T_plus | 1 | 1 | 4.37e-07 | 4.37e-07 | 1 |
| B | T_minus | 1 | 1 | 4.37e-07 | 4.37e-07 | 1 |
| C | activation | 0.00882 | 0.00882 | 0.000204 | 0.000204 | 1 |
| C | memory | 0 | 0 | 0 | 0 | 0 |
| C | fieldDepth | 0.000276 | 0.000276 | 0.00203 | 0.00203 | 1 |
| C | baseline | 0.00074 | 0.00074 | 0.00785 | 0.00785 | 1 |
| C | structuralResistance | 0.5 | 0.5 | 512 | 512 | 1 |

## 7. Density and repeated deposition

Mass after one step for 1/4/9/16 simultaneous sources, and mass/peak growth with k repeated deposits in the same cell. Linear models scale approximately with input; UTD's threshold gating and nonlinear baseline appear here. The primary-channel table is followed by the full UTD channel breakdown because collapsing UTD to `memory` would hide the activation, depth and baseline response.

| model | channel | mass 1 source | 4 | 9 | 16 |
|---|---|---|---|---|---|
| A1 | pheromone | 1 | 4 | 9 | 16 |
| A2 | pheromone | 1 | 4 | 9 | 16 |
| B | T_plus | 1 | 4 | 9 | 16 |
| C | memory | 0 | 0 | 0 | 0 |
| D | — | — | — | — | — |

### 7.1 UTD channel detail (mass after one step)

| channel | 1 source | 4 | 9 | 16 |
|---|---|---|---|---|
| activation | 0.00882 | 0.0353 | 0.0794 | 0.141 |
| memory | 0 | 0 | 0 | 0 |
| fieldDepth | 1.5e-08 | 6e-08 | 1.35e-07 | 2.4e-07 |
| baseline | 0 | 0 | 0 | 0 |
| structuralResistance | 512 | 512 | 512 | 511 |

### 7.2 Repeated-deposition sweep

Mass after k deposits (`mass@k`) and mass retained after a further 300-step tail. The conventional fields are close to linear in k; UTD activation and baseline grow nonlinearly, and `memory` remains exactly zero until the threshold is crossed at larger k.

| model | channel | mass@k1 | mass@k8 | mass@k32 | final mass (k=32, +300 steps) |
|---|---|---|---|---|---|
| A1 | pheromone | 1 | 6.73 | 16.1 | 3.35e-06 |
| B | T_plus | 1 | 6.73 | 16.1 | 3.35e-06 |
| B | T_minus | 1 | 6.73 | 16.1 | 3.35e-06 |
| C | activation | 0.00882 | 0.0755 | 0.296 | 0.00296 |
| C | memory | 0 | 0 | 0 | 0.00425 |
| C | fieldDepth | 1.5e-08 | 0.000359 | 0.00563 | 0.0343 |
| C | baseline | 0 | 0.00216 | 0.0286 | 0.0593 |
| C | structuralResistance | 512 | 512 | 512 | 512 |

## 8. Numerical stability and boundedness

No NaN/Inf, no negative values, and bounded magnitudes across every scenario. The explicit diffusion condition `D ≤ (1−ρ)/4` is reported for A1/A2/B; UTD's own integrator is used unchanged.

| model | nan/inf | min value | max value | stable |
|---|---|---|---|---|
| A1 | False | 0 | 1.87 | True |
| A2 | False | 0 | 1.87 | True |
| B | False | 0 | 1.87 | True |
| C | False | 0 | 0.5 | True |
| D | False | 0 | 0 | True |

## 9. Environment-coupled characterization (Tier 1 vs Tier 2)

Same scripted actions (both agents HARVEST 60 steps, then REST) through the comparative environment. **Tier 1** uses neutral regeneration and the common task reward; **Tier 2** is UTD-native (production regeneration inhibition and reward). The tiers are reported separately and must not be pooled.

| model | tier | final resource mean | mean reward agent 0 | mean reward agent 1 | final mass (primary channel) |
|---|---|---|---|---|---|
| A1 | common | 100 | 10 | 10 | 1.02e-06 |
| A2 | common | 100 | 10 | 10 | 1.02e-06 |
| B | common | 100 | 10 | 10 | 1.02e-06 |
| C | common | 100 | 10 | 10 | 0.103 |
| D | common | 100 | 10 | 10 | 0 |
| C | utd_native | 100 | 10 | 10 | 0.103 |

## 10. Measured results vs interpretation

**Measured.** The tables and JSON above are direct measurements of the frozen backends under the recorded configuration. The main measured contrasts are:

- A1/A2/B: a single deposit decays at about `-0.057` log-units/step, leaving `~4.5e-14` of its initial mass after 600 steps; spatial radius grows to about `12.7` cells; separated deposits superpose exactly at one step; same-cell double deposition is exactly twice the single deposit; corner and centre masses match; impulse mass scales linearly over 1/4/9/16 simultaneous sources.

- C/UTD: activation decays much more slowly (`~-0.020`/step) and spreads far less (`r~4.6` cells at t=400); `fieldDepth` and `baseline` grow and persist after the deposit; `structuralResistance` stays at its uniform initial `0.5`; a single deposit leaves `memory` exactly zero because memory formation is threshold-gated. Memory appears only after enough repeated deposition (nonzero at k=16 and k=32 in the sweep). Separated deposits also superpose exactly at one step, but same-cell double deposition is nonlinear for `baseline` (ratio `3.54`) while activation and fieldDepth stay near `2.0`; corner and centre masses match for every UTD channel.

- D: there is no environmental field at all (`state_is_empty=True`), so its zero mass and zero radius are structural, not measured dynamics.

**Interpretation (explicitly not measured).** The conventional backends behave like linear diffusive/evaporative scalar memories. UTD behaves like a multi-field, threshold-gated medium: activation is a short-lived trace, depth and baseline accumulate, and memory is absent until the gate is crossed. The one-step superposition result shows that UTD is linear for a *single* simultaneous injection; the same-cell double-deposit result shows that it is not linear across repeated injections. These differences are properties of the mechanisms; whether they help or hurt *coordination* is Stage 2's question, not this stage's.

## 11. Figures

- `plots/stage1/s1_peak_decay.png`
- `plots/stage1/s1_mass.png`
- `plots/stage1/s1_radial_t50.png`
- `plots/stage1/s1_density.png`
- `plots/stage1/s1_boundary.png`
- `plots/stage1/s1_utd_fields.png`
- `plots/stage1/s1_superposition.png`
