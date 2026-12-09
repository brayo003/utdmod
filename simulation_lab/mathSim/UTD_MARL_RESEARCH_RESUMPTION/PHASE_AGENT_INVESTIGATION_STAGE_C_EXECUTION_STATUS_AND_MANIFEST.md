# Stage C — Execution Status, SHA-256 Manifest and Git Summary

**Project:** SXC-IGC / UTD · **Workstream:** UTD Agent Investigation — Stage C
**Deliverables:** §14.9 (SHA-256 manifest) and §14.10 (read-only git status/diff summary),
plus the execution-status record for the authorized calibration.
**Status:** CALIBRATION EXECUTING (frozen 32×32 / 100,000-step config).

---

## 1. Execution status

| Step (directive §13) | State |
|---|---|
| 1. Correct the closure memo | **DONE** → `PHASE_AGENT_INVESTIGATION_STAGE_C_CLOSURE_DECISION_MEMO_REV2.md` (Rev 1 preserved) |
| 2. Resolve statistical defects | **DONE** (3 defects fixed in Rev 2) |
| 3. Assess existing variability evidence | **DONE** → FB-3 report: no existing artifact is representative |
| 4. Execute non-confirmatory calibration | **RUNNING** — launched, detached, resumable (this file) |
| 5. Power and sample size | **BLOCKED** on §4 completion (variability inputs) |
| 6. Produce Rev 6 | **BLOCKED** on §5 (needs actual `Σ_Δ`, `σ_d`) |
| 7. Consistency audit; 8. Freeze | **BLOCKED** on §6 |
| 9. Confirmatory Stage C | **BLOCKED** on §8 |
| 10. Analyze and report | **BLOCKED** on §9 |
| — Sham-construction verification (§14.5) | **DONE** → `PHASE_AGENT_INVESTIGATION_STAGE_C_SHAM_CONSTRUCTION_VERIFICATION.md` |

**Harness built and verified (frozen config):** `stagec_env.py`, `stagec_harness.py`,
`stagec_runner.py`, `stagec_analysis.py`, `stagec_power.py`, `stagec_calibration.py`,
`stagec_sham_verify.py`, `stagec_verify.py`. Mechanics gate PASS: sham gate eligible at 32×32;
determinism reproducible; within-pair randomization deterministic, seed-sensitive, balanced.

---

## 2. Calibration (the FB-3 input) — running

* **Study:** `calibration` — 8 independent training seeds `{0..7}` × 4 arms
  (`A_resource_only`, `B_full`, `M_ablation`, `S_sham`) = **32 runs**.
* **Frozen config:** grid 32×32, `n_agents=2`, `max_steps=500`, budget 100,000 env steps
  (=200 episodes), frozen PPO (hidden_dim=64, obs_dim=32).
* **Unit of replication:** the trained RUN (paired across arms by seed). Episodes/steps/cells
  are **never** treated as independent replicates.
* **Launch command (already run, detached via `setsid`; resumable — skips completed runs):**

  ```
  cd simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/scripts
  setsid nohup python -u stagec_runner.py --study calibration \
      --seeds 0 1 2 3 4 5 6 7 --arms A_resource_only B_full M_ablation S_sham \
      --workers 3 --outdir ../stagec_calibration --budget-steps 100000 \
      --grid 32 --max-steps 500 --n-agents 2 --eval-episodes 10 --eval-seed-base 1000 \
      > ../stagec_calibration_run.log 2>&1 < /dev/null &
  ```
* **Artifacts:** one JSON per run at `stagec_calibration/{arm}__seed{k}.json`; manifest at
  `stagec_calibration/manifest.json` (source hashes + within-pair assignment `Z` + git HEAD).
* **Measured cost:** isolated benchmark ≈3.7–4.0 h per 100,000-step run, but the **in-situ**
  batch pace is materially slower. At T+5 h 40 m each worker had consumed ≈5.6 CPU-h with **no
  run complete**, and an on-load probe measured ≈200–330 ms per env-step (vs ≈136 ms isolated).
  Working estimate is therefore **≈6–9 h per run**, i.e. a wall-clock ETA of **≈2.5–4 days** for
  the 32-run calibration at 3 workers on this 4-core box. The pace is CPU/memory-bandwidth
  bound (3 workers + IDE on 4 cores), **not** stalled — workers run at ~98.5% CPU with no swap
  thrash. (The original 40–43 h figure assumed the isolated 4 h/run; it is revised upward here.)
* **Status:** 32 pending, 0 complete at the time of writing (each run takes hours).

**Why this is the blocker (not a design defect):** the frozen substrate cannot be optimised
(prohibited), the grid/budget cannot be reduced (would change the geometry), and the box has
4 logical cores. The remaining cost is pure wall-clock compute, now being consumed.

### Resume / completion
Re-run the *same* command to resume (completed runs are skipped). Then:

```
# 1) calibration estimate -> variability JSON (NON-CONFIRMATORY)
python stagec_calibration.py --outdir ../stagec_calibration \
    --out ../stagec_calibration_estimate.json \
    --variability-out ../stagec_variability.json

# 2) prospective power / sample size (feeds Rev 6 N)
python stagec_power.py --variability ../stagec_variability.json \
    --out ../stagec_power_result.json

# 3) confirmatory run at the powered N (seeds disjoint from calibration)
python stagec_runner.py --study confirmatory --seeds-start 100 --seeds-count <N> \
    --workers 3 --outdir ../stagec_confirmatory --budget-steps 100000 --grid 32

# 4) confirmatory statistics (H1 sign-flip, H3a/H3b one-sided upper-bound, Holm)
python stagec_analysis.py ../stagec_confirmatory
```

Thresholds are fixed a priori and must **not** be tuned to calibration or confirmatory
outcomes: `m_TV = δ_a = δ_b = 0.05`, family-wise `α = 0.05`, target power `0.80`.

### Monitoring (read-only)
```
# number of completed runs (0 .. 32); each completed run writes one JSON
ls stagec_calibration/*__seed*.json | wc -l
# live progress / final line
tail -f stagec_calibration_run.log      # completion prints: "[runner] DONE study=calibration runs=32"
```
The calibration is **complete** when the log prints `[runner] DONE study=calibration runs=32 …`
and 32 `*__seed*.json` files exist. A single large training run is expected to take hours; the
absence of artifacts for the first few hours is normal.

### Finalization (after completion)
```
# per-run SHA-256 manifest for the completed calibration
sha256sum stagec_calibration/*__seed*.json stagec_calibration/manifest.json \
    > stagec_calibration_sha256.txt
```
Then: (i) write the calibration report (`stagec_calibration_estimate.json` + provenance/
limitations), (ii) compute power and required `N` (`stagec_power_result.json`), and only then
(iii) produce and audit **Rev 6** against these actual results. **Calibration completion does
not itself authorize confirmatory execution** — Rev 6 must be completed and frozen first.

Interim estimates from a partial (e.g. two-seed) calibration may be used **only** to diagnose
the pipeline and detect gross problems; they are **not** sufficient to fix power or the final
sample size.

---

## 3. SHA-256 manifest

### 3.1 Frozen sources (verified UNCHANGED)

| Path | SHA-256 |
|---|---|
| `scripts/java_faithful_substrate.py` | `52bacdac6565ed5cb7e790915d20de50c4b8188365f56d109cd4505f87c3a9a5` |
| `scripts/faithful_marl_env.py` | `e06d3878b7e03d0b5233545b6737306eeeaf28163b52da76d3e9be1e70377377` |
| `../MARL_LEARNING/ppo_architecture.py` (repo: `…/mathSim/MARL_LEARNING/`) | `24b6b1c2bb32a4e453dd1a89badd261db01b690fd52ed808cbff4ba98259a4b9` |

### 3.2 Governing documents

| Document | SHA-256 |
|---|---|
| `PHASE_AGENT_INVESTIGATION_SPEC.md` (Rev 5) | `b76dc0c7df271ca3b3727919062a986c76912d1e3da0f54bec48fc1c988c013c` |
| `PHASE_AGENT_INVESTIGATION_SPEC_REV5_DEFECT_ANNEX.md` | `e01337387e0bdea1060eb02deb906c8187a4fd7299d3cf70c94788c33a43d737` |
| `PHASE_AGENT_INTEGRATION_SPEC.md` (Stage B Rev 2.1, frozen) | `09565e778054b4039c0f6b5f4967c87b058d103f7b091885007081372fa3c630` |
| `scripts/stageB_smoke.json` (Stage B artifact) | `7d93e2599ca9b0e7a56570593a8d024bf5f68f1548c9a85ad9f503ddca881264` |
| `PHASE_AGENT_INVESTIGATION_STAGE_C_CLOSURE_DECISION_MEMO.md` (Rev 1, preserved) | `e4672a56b60ce96e13b075822b49d006825f82cd75be959529a0167dcfee3b37` |
| `PHASE_AGENT_INVESTIGATION_STAGE_C_CLOSURE_DECISION_MEMO_REV2.md` | `b9955f7f4eec7d0fecde90d995c208b630214a311d50d3546a9afa1aed592efe` |
| `PHASE_AGENT_INVESTIGATION_STAGE_C_FB3_AND_FEASIBILITY_REPORT.md` | `eec688a10482279ed25c3a7d99097b678f466ccd1640599493d37c0fc6da75b2` |

### 3.3 Stage C harness (this workstream; not frozen)

| Path | SHA-256 |
|---|---|
| `scripts/stagec_env.py` | `6b795dbe3dc7add01624be1174f2ea554a064e9abc7ff22a809803768e8a4840` |
| `scripts/stagec_harness.py` | `30b6960a916d6db8823f682e99ee1c83c84ea7e55273d27cdbb5c9f546bf8889` |
| `scripts/stagec_runner.py` | `3c6fe7f8333e83dd9af2a8888a882e813ec2ebed8de8c2c974fc4d7c35a7f544` |
| `scripts/stagec_analysis.py` | `d9a2b157520e99384e190ee1a511c4f1492e9561c5d9aaa3d9a77a38a03ff4c7` |
| `scripts/stagec_power.py` | `b10f6d46718051eddaae60871a885004bcdb60a554e093cf92bdfe063f0aa79e` |
| `scripts/stagec_calibration.py` | `fb3cc967a20d5888a3737ed9c40e6ddefd299b4e5060fe39631a3bf7096fc852` |
| `scripts/stagec_sham_verify.py` | `75172447250428963ef96816cbeef8d1908192e000e07c59be361398eb872c58` |
| `scripts/stagec_verify.py` | `65f1420679955f3ffd58cbc5d7a6a8bb0efc8fe111b7cffd2daf6baa5466aaca` |

### 3.4 Stage C artifacts (this workstream)

| Artifact | SHA-256 |
|---|---|
| `stagec_sham_verification.json` | `8ff586387fa0af982a721a2b275f579ab1d073ef3499b70a5cc377d683d31356` |
| `stagec_calibration/manifest.json` | recorded in-file; regenerate hash after batch completes |
| `stagec_calibration/*__seed*.json` | per-run; hashed in the final manifest once the batch completes |

---

## 4. Read-only git status / diff summary

* **HEAD:** `abc07efff9928a2e17dedd221f51edb068e5faa6`
* **`git status --porcelain` (abridged):**

  ```
   D simulation_lab/mathSim/FINAL_UTD_MARL_VIABILITY_DECISION/FINAL_RESEARCH_DECISION.md
  ?? analysis/S_CHANNEL_ENVIRONMENTAL_ACCESSIBILITY_AUDIT/
  ?? analysis/S_CHANNEL_REFERENCE_AUDIT/
  ?? simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/
  ```

* **`git diff --stat` (tracked, unstaged):** `FINAL_RESEARCH_DECISION.md | 138 --------`
  (a pre-existing deletion not made in this workstream).
* **No frozen source was modified.** `java_faithful_substrate.py`, `faithful_marl_env.py`,
  `ppo_architecture.py` hashes match §3.1; `PHASE_AGENT_INTEGRATION_SPEC.md` (Stage B Rev 2.1)
  matches §3.2. The whole `UTD_MARL_RESEARCH_RESUMPTION/` tree (all Stage C work) is untracked.
* **No destructive git operation was performed.** No commit, checkout, reset, or clean.

---

## 5. Confirmatory vs exploratory boundary (unchanged)

Confirmatory family: `{H1, H3a, H3b}` with fixed `m_TV = δ_a = δ_b = 0.05`, family-wise
`α = 0.05`, Holm–Bonferroni. Everything from the calibration (variability only) and any
state-conditional analysis is **non-confirmatory / exploratory**. No confirmatory outcome has
been examined at this stage. Stage D causal-utility questions remain out of scope.
