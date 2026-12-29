# Package Audit

Date: 2026-12-29  
Source repository: `/home/lenovo/Git/new_world`  
Source research tree: `simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION`  
Release directory: `UTD-MARL/` (new isolated tree; original files untouched)

## 1. Original implementation identified

The validated substrate/environment stack is:

1. `scripts/java_faithful_substrate.py` — frozen Python replica of the Java UTD
   production core (`JParams`, `State`, `Grid`, derivative/transport/stencil
   evaluation). SHA-256:
   `52bacdac6565ed5cb7e790915d20de50c4b8188365f56d109cd4505f87c3a9a5`.
2. `accelerated_backend/accelerated_substrate.py` — adopted Numba
   `AccelGrid` array backend, bit-identical to the reference in validation
   evidence. SHA-256:
   `3a6033ecc2ab4813dc9ffccaef22011a7e351f2dd6fc0c6e16e96a1c6e4aad13`.
3. `accelerated_backend/stagec_backend.py` — runtime backend switch that pins
   and verifies the accelerated digest before binding it into the canonical
   environment module.
4. `scripts/faithful_marl_env.py` — base MARL harness: 32-D local observation,
   six actions, resource/inhibition/reward bookkeeping, decomposition side
   channel. SHA-256:
   `e06d3878b7e03d0b5233545b6737306eeeaf28163b52da76d3e9be1e70377377`.
5. `scripts/phase8_stage3_env.py` — addition of the optional successional
   fertility coupling; defaults off and bit-identical to the base environment.
6. `multi_agent/ma_env.py` — `MATwoAgentEnv` and `make_ma_env`, defining shared
   vs private substrates, scrambled coupling input, sender suppression, and
   experiment arms A–D.

The canonical copies in `UTD_STAGE_C_CALIBRATION/scripts/` of
`java_faithful_substrate.py` and `faithful_marl_env.py` are byte-identical to
the `scripts/` copies; the package copies the `scripts/` paths and preserves the
exact bytes.

## 2. Packaging changes made

All changes are confined to the new `UTD-MARL/` directory:

- Copied the six canonical modules byte-identically into
  `src/utd_marl/_canonical/`.
- Added `bootstrap.py` to place `_canonical/` on `sys.path`, allowing the
  canonical modules' existing absolute imports to resolve without editing them.
- Added stable wrappers:
  - `substrate.py`: `Substrate` with initialize/reset, `advance`/`step`,
    `apply_interaction`, `get_state`/`get_spatial_state`, `field_array`,
    JSON snapshot save/load, restore, and param introspection.
  - `environment.py`: `UTDEnvironment`/`make_environment` around canonical
    `make_ma_env`, exposing reset/step/observe/get_state and shared-arm
    snapshot/restore; validates actions and config invariants.
  - `agents.py`: `Agent` ABC, `RandomAgent`, `ScriptedAgent`, `RestAgent`.
  - `config.py`: profile loading/validation and protective invariants.
  - `interfaces.py`: lightweight `EnvironmentProtocol`/`AgentProtocol`.
  - `cli.py`/`__main__.py`: `python -m utd_marl info|config`.
- Added four valid JSON profiles: reference, training, evaluation, experimental
  (disabled template only).
- Added examples 01–04, 24 automated tests, scripts for validation, release
  build, manifest generation, and clean-environment validation.
- Added the full docs suite, evidence copies, claim ledger, and derived D3
  identification-rate summary.
- Historical experiment directories were not modified, moved, or regenerated.
  Raw bulk data (~1.1 GB historical tree, including tens of thousands of
  episode files) was not copied.

No canonical module was edited. No absolute-import source file was patched.
No equations, coefficients, integration cadence, state fields, observations,
rewards, action IDs, or validated conditions were changed.

## 3. Interface behavior

`Substrate` delegates every integration step to `Grid.integrate` (reference) or
`AccelGrid.integrate` (accelerated). The accelerated path verifies the pinned
SHA-256 at construction. Interaction impulses/extents are aggregated per cell
exactly as the canonical environment does; `apply_interaction` calls one full
synchronous grid integration with a single-cell impulse/extent map.

`UTDEnvironment` calls `stagec_backend.activate(mode)` and constructs
`make_ma_env(arm=..., **kwargs)`. The reference profile explicitly sets
`coupling=false`, matching Stage 5C/5D/5E validated task runs rather than the
factory default `coupling=true` ambiguity. Defaults for reward coefficients
remain those of `FaithfulMARLEnv`: resource `1.0`, degradation `-0.5`, recovery
`0.3`, survival `0.01`, initial resource `100.0`. Factory model constants
`impulse_magnitude=0.12`, `resource_regen_rate=0.02`, `harvest_yield=0.1` are
preserved. The 32-D observation order and 6-action encoding are unchanged.

Environment snapshot/restore is intentionally limited to shared-substrate arms
without shadow-sender instrumentation; attempting other arms raises
`NotImplementedError` rather than silently losing private/shadow state.

## 4. Evidence audit and historical integrity

Preserved under `evidence/` (copied files; SHA-256 recorded in
`evidence/evidence_index.json`):

- Stage 5B, 5C, 5D, 6, 7, 7A `FINAL_REPORT.md` files.
- Stage 5 corrected audit and Gate C closure report.
- Stage 5D and 5E frozen protocols; Stage 6/7 experiment manifests.
- Stage 5C summary/recompute, Stage 5D recompute, Stage 6 decoder/persistence
  summaries, Stage 7/7A statistics and verdict reassessment/leakage audit.
- Stage 5E D3 summaries for decay_200, decay_600, distant, and the combined D3
  pre-registered contrasts.
- Accelerated backend adoption/validation reports and envdiff validation JSON.

Known historical gaps preserved honestly:

- **Stage 5E** is an untracked/incomplete historical directory: there is no
  `FINAL_REPORT.md`, and `raw_results/D3_removal/` has episodes but no
  `summary.json`. The combined `D3/summary.json` still contains the
  pre-registered distant-minus-removal contrast. Derived identification rates
  in `evidence/summaries/stage5e_derived_identification_rates.json` were
  computed read-only from the existing episode files and are explicitly marked
  as derived, not original summary output.
- Stage 5B's environment-facing receiver did not execute; its episode files are
  Stage 6 copies and null returns are documented in the Stage 5C report.
- Stage 5C used one training seed per condition and translation-row
  configurations; the four-cell collapse test gives p=0.25.
- Stage 5D's learned depositor failed; depth 2 did not meet margin and depth 3
  lost the advantage; concurrent coordination showed no UTD-specific gain.
- Stage 5E D3: decay_200 B identification 84.375% (432/512) but B−A return
  difference 0.2522 < 0.5 margin; decay_600 B identification 71.09375%
  (364/512) but B−A return difference 0.0552 < 0.5; distant B identification
  93.75% (480/512), distant B−A return difference 0.3488 < 0.5 margin;
  pre-registered distant-minus-removal B return difference 0.6928068,
  p=0.00390625, meets margin. The substrate can retain directional information
  after consequential recoverability degrades; practical return thresholds were
  not passed for decay conditions. No reference tuning was applied.
- Gate C remains NOT PASSED. Stage 6/7/7A verdicts remain as reported with
  Stage 7A's restriction of behavioral utility to decision-classification
  improvement within the frozen task.

## 5. What was intentionally not done

- No Minecraft mod edits, build, launch, or runtime validation.
- No retraining, result regeneration, or raw dataset replacement.
- No new UTD physics, decay, recovery-threshold, or dwell controls activated.
- No inclusion of historical checkpoints/datasets in the archive.
- No claim of universal behavioral utility, coordination, or stigmergy
  superiority.

## 6. Verdict

`PACKAGE_COMPLETE_WITH_DOCUMENTED_LIMITATIONS`

The package is complete as a reproducible software and evidence release for the
validated substrate/environment stack. Limitations are intrinsic historical
scope and evidence gaps, not hidden packaging failures. See
`HANDOFF_TO_NEXT_AGENT.md` for the clean-environment validation records and
artifact locations.
