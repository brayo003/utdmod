# OBSERVATION INTERFACE PRESERVATION REPORT

**Artifact:** `PHASE6_OBSERVATION_PRESERVATION`
**Spec:** `check.txt` → `# UTD-MARL: Isolated Self-Conditioning and Sender-Attribution Experiment`, `PHASE 6 — OBSERVATION INTERFACE PRESERVATION`
**Module:** `multi_agent/self_conditioning_experiment/sce_observation_preservation.py`
**Raw results:** `results/phase6_observation_preservation.json`
**Console log:** `results/phase6_run.log`
**Verification class:** `LIVE OBSERVED` (deterministic, scripted, no training, no RNG)
**Git HEAD:** `e85124f4f4a00077bba9a9f4eee0b6326952835c`

---

## 1. Purpose

Phase 6 verifies that the economic experiment uses the **actual production receiver observation
interface** and that the four experiment conditions do **not** alter it. Spec requirements
(verbatim): use the production interface; do **not** expose `transport`; do **not** add sender
identity; do **not** add new communication variables; do **not** increase observation dimensions
or neighbourhood radius; verify the receiver receives identical observation **structures** across
the four conditions; record the observation schema and hash.

The purpose is to test the **existing** interface, not to build a new one that makes coordination
easier.

---

## 2. Command

```bash
cd simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/multi_agent/self_conditioning_experiment
PYTHONUNBUFFERED=1 python sce_observation_preservation.py
```

### Observed console output (`results/phase6_run.log`)

```
[backend] activated mode=accelerated bound=AccelGrid accel_sha256=3a6033ecc2ab4813...
================ PHASE 6 — OBSERVATION INTERFACE PRESERVATION ================
schema: obs_dim=32 blocks=['self', 'neighbour_N', 'neighbour_S', 'neighbour_W', 'neighbour_E'] transport_exposed=False sender_state_present=False
schema_sha256=a8d1bbbd9c40189bac2e3e99a9829ee0a0a23a10e9a322add4e28c5323c4a3c3
marker test: M_mapping_ok=True position_mapping_ok=True obs_dim_ok=True
scenario S1 — matched full-yield substrate (YD inert; SE reward-only):
  [S1] structure_invariant=True shape=[800, 32] dtype=float32
  [S1] BASELINE_vs_YD   identical=True  max_abs_diff=0.000e+00
  [S1] BASELINE_vs_SE   identical=True  max_abs_diff=0.000e+00
  [S1] BASELINE_vs_YD_SE identical=True  max_abs_diff=0.000e+00
  [S1] YD_vs_SE         identical=True  max_abs_diff=0.000e+00
  [S1] YD_vs_YD_SE      identical=True  max_abs_diff=0.000e+00
  [S1] SE_vs_YD_SE      identical=True  max_abs_diff=0.000e+00
scenario S2 — scarcity (init_resource=0; YD changes substrate physics):
  [S2] structure_invariant=True shape=[800, 32] dtype=float32
  [S2] BASELINE_vs_YD   identical=False max_abs_diff=1.023e+00
  [S2] BASELINE_vs_SE   identical=True  max_abs_diff=0.000e+00
  [S2] BASELINE_vs_YD_SE identical=False max_abs_diff=1.023e+00
  [S2] YD_vs_SE         identical=False max_abs_diff=1.023e+00
  [S2] YD_vs_YD_SE      identical=True  max_abs_diff=0.000e+00
  [S2] SE_vs_YD_SE      identical=False max_abs_diff=1.023e+00

================ PHASE 6 SUMMARY ================
structure invariant (all scenarios) = True
S1: all 4 conditions value-identical = True
S2: BASELINE==SE = True   YD differs from BASELINE = True
transport_exposed = False   sender_identity_present = False   obs_dim = 32
```

---

## 3. Observation schema (recorded)

The schema is taken from the frozen `b51_obs_adapter.obs_layout()` and the `ma_env.MATwoAgentEnv._obs_single`
block construction; the canonical JSON is hashed.

| Property | Value |
|---|---|
| `obs_dim` | **32** (unchanged) |
| blocks | `[self, neighbour_N, neighbour_S, neighbour_W, neighbour_E]` |
| block width | 6 |
| per-block fields | `activation, memory(M), fieldDepth, baseline, structuralResistance, resource_normalised` |
| M indices | `(1, 7, 13, 19, 25)` |
| position indices | `(30, 31)` |
| neighbour offsets | `(0,-1), (0,1), (-1,0), (1,0)` → **von Neumann radius 1** |
| `transport` exposed | **False** |
| sender identity/state present | **False** |
| dtype | `float32` |
| **schema SHA-256** | `a8d1bbbd9c40189bac2e3e99a9829ee0a0a23a10e9a322add4e28c5323c4a3c3` |

The observation-producing source files are the frozen ones already covered by the source
manifest (`ma_env.py`, `b51_obs_adapter.py`, `b51_common.py`, `faithful_marl_env.py`); all 10
registered sources hash-match (`source_integrity.all_ok = true`). **No observation code was
modified.**

---

## 4. Empirical layout proof (marker injection)

The block layout and neighbour offsets are not merely asserted — they are verified by injecting
distinct M markers into the receiver's self / N / S / W / E cells and reading one observation
(no episode run):

| cell | marker | observed at obs index |
|---|---|---|
| self | 11.0 | index 1 |
| N (0,−1) | 22.0 | index 7 |
| S (0,+1) | 33.0 | index 13 |
| W (−1,0) | 44.0 | index 19 |
| E (+1,0) | 55.0 | index 25 |

`M_mapping_ok = True`. The normalised position landed exactly at indices 30/31
(`position_mapping_ok = True`). `obs_dim_observed = 32` (`obs_dim_ok = True`). This confirms the
documented layout empirically.

---

## 5. Cross-condition observation comparison

One matched receiver (`HARVEST in place for 500 steps, then REST`), with the registered sender
(`navigate to target, dwell 400, REST`), config C1, was run under **all four conditions** and the
**full 800-step receiver observation stream** was compared element-wise.

### S1 — matched full-yield substrate (default resource)

| pair | identical | max abs diff |
|---|---|---|
| BASELINE vs YD | **True** | 0.000e+00 |
| BASELINE vs SE | **True** | 0.000e+00 |
| BASELINE vs YD_SE | **True** | 0.000e+00 |
| YD vs SE | **True** | 0.000e+00 |
| YD vs YD_SE | **True** | 0.000e+00 |
| SE vs YD_SE | **True** | 0.000e+00 |

All four conditions produced the **byte-identical** receiver observation stream
(`58ad9d735155e071…`, all four). This is the expected result: at full yield `yield/harvest_yield =
1.0`, so YD deposits exactly `0.12` (= BASELINE), and SE is reward-only (it changes *who is paid*
for M, never the substrate). Reinforcement: `b6_total` = 116.8709 for BASELINE and YD, and 50.0000
for SE and YD_SE — the reward difference is real, but it does **not** touch the observation.

### S2 — scarcity (`initial_resource = 0`)

| pair | identical | max abs diff |
|---|---|---|
| BASELINE vs SE | **True** | 0.000e+00 |
| YD vs YD_SE | **True** | 0.000e+00 |
| BASELINE vs YD | False | 1.023 |
| BASELINE vs YD_SE | False | 1.023 |
| YD vs SE | False | 1.023 |
| SE vs YD_SE | False | 1.023 |

Here the grouping is **exactly by deposition mode** (`{BASELINE, SE}` vs `{YD, YD_SE}`): SE again
does not move the substrate (reward-only → identical to BASELINE), while YD **does** change the
substrate because in scarcity `yield < harvest_yield` (mean yield ≈ 0.027), so the deposit shrinks
and the receiver's observation stream legitimately differs (up to 1.023). This is a **substrate
physics** difference, not an interface difference: the **structure** (shape `(800, 32)`, dtype
`float32`, layout, field order) is identical across every condition in both scenarios
(`structure_invariant = True`).

---

## 6. Harness defect found and corrected during Phase 6

The first Phase 6 run reported a spurious asymmetry in S1 — BASELINE differed from the other
three conditions (which were mutually identical) by `2.18e-04`. A dedicated bisection
(`sce_obs_divergence_probe.py`) located the cause:

- **Root cause:** `DwellThenRestSender` (and its internal `ScriptedSender`) is **stateful**
  (`self._harvests`, navigation state). The first version of the harness passed **one shared
  sender instance** to all four conditions, so only the first condition (BASELINE) ran with a
  fresh sender; the remaining three reused a sender whose dwell counter was already exhausted,
  following a different trajectory.
- **Proof:** a single-process probe that builds **fresh actors per condition** over the identical
  S1 setup produced **identical** observation streams across all four conditions
  (`58ad9d735155e071…`), and identical shared-grid field fingerprints.
- **Correction:** [sce_observation_preservation.py](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/multi_agent/self_conditioning_experiment/sce_observation_preservation.py)
  now instantiates fresh sender/receiver actors for every episode; the corrected run is the one
  reported above.

**Scope / impact:** this is an **experiment-harness** defect in a Phase-6 script, not a production
defect. The frozen sources are unchanged and hash-match. The Phase 3–5 harnesses instantiate
actors fresh per episode and are unaffected (Phase 4's `sce_self_conditioning.py` builds
`sender, receiver = …` inside `run_scenario`; Phase 5 builds them inline per `run_episode` call).
The lesson — *never reuse a stateful scripted actor across episodes/conditions* — is recorded.

---

## 7. Answers to the Phase-6 requirements

| Requirement | Result |
|---|---|
| Uses the actual production receiver observation interface | **YES** — frozen `_obs_single` / `_block_on`, unmodified |
| `transport` exposed | **NO** (`transport_exposed = False`) |
| Sender identity added | **NO** (`sender_state_present = False`) |
| New communication variables added | **NO** |
| Observation dimensions increased | **NO** (`obs_dim = 32`) |
| Neighbourhood radius increased | **NO** (von Neumann radius 1) |
| Receiver receives identical observation **structures** across the four conditions | **YES** (`structure_invariant = True`, both scenarios) |
| Observation schema + hash recorded | **YES** (`schema_sha256 = a8d1bbbd…`) |

**Classification:** `LIVE OBSERVED`.

**Scope note (honest):** "identical structures" is verified two ways — (a) the encoder schema
(dimension, block layout, field order, dtype) is identical across all conditions by construction
and recorded by hash; (b) on the matched substrate the receiver's entire observation stream is
**element-wise identical** across conditions (S1, all six pairs; S2, within each deposition-mode
group). Where YD genuinely alters substrate **values** (S2 scarcity), the interface **structure**
remains identical — a physics difference, not an interface change.

**Next:** Phase 7 (`FINAL_EXPERIMENT_REPORT.md`).
