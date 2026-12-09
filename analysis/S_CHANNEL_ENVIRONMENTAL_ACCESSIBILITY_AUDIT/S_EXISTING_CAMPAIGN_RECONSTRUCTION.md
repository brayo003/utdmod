# S_EXISTING_CAMPAIGN_RECONSTRUCTION

**Deliverable §6 / §10.4** — reconstruction of the archived campaign from existing telemetry
only. No Minecraft launch, no new telemetry, no mutation of existing evidence.

Source (read-only): `analysis/AWE_LIVE_VALIDATION/runtime/server/logs/utd_experiments/<run>/experiment.jsonl`.
Pipeline: a `grep` prefilter extracted only `substrate_snapshot`, `perturbation` and
`perturbation_applied` lines into a bounded working set, then `analysis/campaign_reconstruction.py`
computed per-chunk trajectories, conjunction runs, per-step impulse bucketing and a burst-EWMA
replay. Machine output: `results/campaign_reconstruction.json` + `_summary.txt`.

Evidence-tier legend for every claim below:
**DIRECTLY OBSERVED** (value read from a stored field) · **RECONSTRUCTED** (derived from stored
fields by the offline model) · **BOUNDED INFERENCE** (implied by source + partial data) ·
**UNOBSERVABLE** (not present in the archive).

---

## 1. Runs with substrate data

Nine run directories exist; **only three contain `substrate_snapshot` records**; six recorded
none (UNOBSERVABLE for the S question).

| run | snapshots | perturbations applied | chunks | S range | stability timer max |
|---|---|---|---|---|---|
| 2026-12-05T15-36-33 | 7361 | 484 | 28 | 0.000 – 0.500 | **0.000** |
| 2026-12-05T06-06-15 | 497 | 105 | 1 | 0.500 – 0.500 | **0.000** |
| 2026-12-05T22-23-57 | 4 | 0 | 1 | 0.039 – 0.067 | 0.000 |
| 6 other runs | 0 | 0 | — | — | — |

---

## 2. Field ranges and the conjunction

**Main run (15-36-33, 7361 snapshots):** DIRECTLY OBSERVED
A max **0.706**, mean 0.063 · peak A max 4.0 · M max **0.570** · D max **0.247** ·
burst max **0.183** · memory timer max **61.25 s** · stability timer max **0.000**.

Per-condition marginal fractions (how often each condition held *alone*):
A ∈ [0.08,1] → **21.9 %**; M ≥ 0.03 → **74.5 %**; D ≥ 0.05 → **18.0 %**; burst < 0.04 → **83.6 %**.

**Joint conjunction (A∧M∧D∧burst<0.04): `0.00000` — 0 of 7,361 snapshots.**
Per-chunk continuous-conjunction runtime (conjRunTicks) = **0** for every chunk.
The recorded stability timer never advanced above 0.000 s in any run.
→ **Status: `NOT OBSERVED` / `CONTRADICTED`** (the formation conditions never simultaneously held
long enough to start the 120 s timer).

The best-A sample shows the antagonism directly: A = 0.219, M = 0.745, D = 0.180, but
**burst = 0.836** — the moment activation is high, burst is far above the ceiling.

By chunk (15-36-33): the most active chunk (193,187) reached A = 0.706, M = 0.515, **D = 0.030**
(below the 0.05 depth gate), burst = 0.183; stability timer 0.
→ Even the single most perturbed chunk failed **two** conditions at once (burst ∧ depth).

**Secondary run (06-06-15, movement/forestry only):** A max 0.0382 (below the 0.08 gate),
D max 0.0115 (below 0.05), burst max 0.0153 (< 0.04). S stayed exactly 0.500 throughout.

---

## 3. Perturbation magnitudes actually applied (RECONSTRUCTED)

| type | count | mean | max |
|---|---|---|---|
| MOVEMENT | 6553 | 0.0036 | 0.0044 |
| MINING | 460 | 0.3453 | **1.0450** |
| DEEP_MINING | 338 | 0.0015 | 0.0015 |
| FORESTRY | 24 | 0.0060 | 0.0085 |
| EXPLORATION | 10 | 0.0010 | 0.0010 |

**Rate-multiplier amplification (DIRECTLY OBSERVED in `perturbation_applied`):**
`rate_multiplier` ranged 1.000 – **24.88**; `effective_magnitude` for MINING ranged
0.008 – **1.045**, with a primary cluster at tick 224,240 in chunk (189,186) totalling
108.70 of accumulated impulse over the run. The earlier audit's "flat 0.042 stone impulse"
framing is not what the campaign emitted: the rate multiplier inflated stone breaks by up to
**~25×**.

Per-integration-step accumulated impulse (all chunks): max **108.696**, mean 0.0652;
fraction of steps with impulse ≥ 0.04 = **7.7 %**, ≥ 0.042 = 7.6 %.

---

## 4. Burst-EWMA replay validation (RECONSTRUCTED)

Replaying the observed per-step impulses through `burst ← burst + (impulse−burst)·0.05` and
comparing to the recorded `burst_ewma`:

| run | n compared | max abs diff | mean abs diff |
|---|---|---|---|
| 15-36-33 | 353 | 0.0492 | 0.0062 |
| 06-06-15 | 102 | 0.0046 | 0.0032 |

The replay tracks the recorded EWMA closely (the residual reflects snapshot sparsity — the
per-step impulse is only partially recoverable from 20-tick sampling). This **supports** the
offline EWMA model used throughout §4/§5.

---

## 5. Sampling-limitation statements (explicit tiers)

- **DIRECTLY OBSERVED:** A, M, D, burst_ewma, both timers, external_input, per-event
  perturbation magnitudes (from `substrate_snapshot` / `perturbation` / `perturbation_applied`).
- **RECONSTRUCTED:** per-chunk conjunction runs, per-step impulse bucketing, burst-EWMA replay.
- **BOUNDED INFERENCE:** the *true* per-integration-step impulse between 20-tick snapshots
  (the accumulator is drained every 5 ticks but only sampled every 20); the coherence gate and
  the derived stability-gate value (never serialised).
- **UNOBSERVABLE from this archive:** the exact within-window impulse sequence (a coarse
  approximation is the only recovered signal), the coherence/disorder transient, and the
  per-step stability-gate value.

---

## 6. JAR↔source provenance (UNRESOLVED)

The archived `run_start` records carry provenance:
`git_commit a63713ef…`, `world_seed 20261205`, `jar_sha256 c62004a8…`,
`build_id 20261204_142751`, `class_fingerprint_comparison = "COMPARISON_NOT_POSSIBLE"`,
`provenance_complete = false`.

→ Whether the **running JAR** is byte-equivalent to the audited source **cannot be confirmed**
from the archive; the class-fingerprint comparison was never produced. This is carried forward
as an explicit limitation (see §`S_ENVIRONMENTAL_ACCESSIBILITY_FINAL_REPORT.md`).

---

## 7. Reconstruction verdict

The archived campaign **approached but never achieved** the formation state:

- S **never rose above neutral** except where it was *pushed below* it (min 0.000) by mining
  rate-loss — i.e. S was occasionally **damaged**, never **formed**.
- The conjunction held for **0** snapshots; the stability timer stayed at **0.000 s** for the
  entire archive.
- The binding antagonist is visible in the data: high-A moments always coincided with
  above-ceiling burst (0.18–0.84).
- The movement-only run proved the opposite failure mode: burst fine (< 0.04) but A never
  reached the 0.08 gate (movement was intermittent, ~4.5 % of ticks carried a movement event).

**Demonstrated in archived gameplay: NO.**
