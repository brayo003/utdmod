# Project Overview

UTD-MARL studies a deterministic, continuous-field substrate coupled to a
grid-world multi-agent environment. The central scientific question is whether
substrate traces left by interactions can carry recoverable information and
influence later agent behavior under frozen, controlled conditions. The
historical program progressed through failure/audit stages into narrowly scoped
positive evidence and several explicit non-findings.

## Validated computational core

- **Reference model:** `java_faithful_substrate.py`, a line-by-line Python port
  of the Java production UTD core. It defines five coupled fields (activation,
  memory, fieldDepth, baseline, structuralResistance) plus timers/ledgers on a
  synchronous grid.
- **Accelerated backend:** `accelerated_substrate.py` (`AccelGrid`), a Numba
  float64 implementation validated bit-identical over environment arms and
  multi-episode lockstep (`evidence/accelerated/ACCEL_VALIDATION_envdiff.json`,
  0 divergences). It is the default backend in bundled profiles.
- **Environment stack:** `FaithfulMARLEnv` (32-D local observation, 6 actions,
  reward decomposition), `Stage3Env` (optional coupling, default off), and
  `ma_env.py` (multi-agent arms A–D).
- **Package wrappers:** `Substrate`, `UTDEnvironment`, agents, config profiles,
  examples, tests, and documentation.

## Research trajectory in brief

1. **Stage 5 / 5B:** Gate C navigation/exploitation criterion was not passed.
   Stage 5B receiver did not execute as an environment-facing policy;
   exploitation not demonstrated.
2. **Stage 6:** Established interaction-trace production, substrate
   information content, and incremental information over ordinary observations
   in a P/S decoder task; persistence supported (~0.78 after 400 rest steps);
   structural attribution not established; no behavioral endpoint tested.
3. **Stage 7 / 7A:** An independent receiver decision-classification task
   showed substrate information use with causal ablation and held-out
   generalization. Stage 7A restricted the behavioral-utility claim to decision
   classification improvement within the frozen task, not agency/awareness.
4. **Stage 5C:** Sequential transfer on accelerated backend with a scheduled
   depositor showed strong row-level held-out returns (B−A 1.075, p=0.00390625),
   but one training seed, translation-row dependence (four-cell collapse
   p=0.25), no learned depositor, no concurrent coordination; Gate C unchanged.
5. **Stage 5D:** Across 8 training seeds, scheduled trace worked (B−A 0.542,
   p=0.0039; correct side 54/96 vs 24/96), but learned depositor failed
   (constant direction), depth-2 gap 0.353 below margin 0.5, depth-3 gone,
   concurrent coordination had no UTD-specific gain over ordinary observation,
   and pheromone comparisons apply only to this task.
6. **Stage 5E:** Pre-publication D2/D3 validation directory is incomplete
   (no final report; D3_removal lacks summary JSON). D3 shows retained
   directional identification after 200/600 rest steps and distant activity,
   with pre-registered causal removal return contrast 0.693 (p=0.0039, margin
   met), while decay_200/600 practical return margins were not met.

## Intended use of this release

- Reproduce the frozen substrate/environment behavior and verify parity.
- Provide stable interfaces for building new experiments on top of the exact
  validated model.
- Preserve historical claims at their correct evidence level.
- Hand off a clean, installable, documented package without pretending that
  unresolved scientific endpoints were established.

## Non-goals

- No new scientific claims from packaging.
- No performance tuning, no future-control activation, no Minecraft runtime
  integration.
- No replacement or regeneration of historical datasets/results.
