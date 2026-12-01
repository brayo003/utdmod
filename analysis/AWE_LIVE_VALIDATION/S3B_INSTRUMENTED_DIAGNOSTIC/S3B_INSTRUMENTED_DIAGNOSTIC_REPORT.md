# S3-B — Instrumented Recovery Diagnostic: Execution Report

**Authorization:** "S3-B Instrumented Recovery Diagnostic — Execution Authorization" (owner, 2026-11-24)
**Stage:** 3 (Physical world effects) — S3-B
**Nature:** Diagnostic experiment (explicitly **not** an implementation task)
**Build under investigation:** `utdmod-1.4.0-road-ecology.jar`, SHA-256 `61a47d9836dbbc95fe207164903ba78e9b125e83722f35385c97554acd85f52d`, build `20261124_124410`
**Commit baseline:** `6a997755b235f5bd84590bc8d583b8cd8560973e` (branch `main`, dirty tree)
**Experiment ID:** `S3B-DIAG-1` — **ALLOCATED / NOT STARTED**
**Date:** 2026-11-24 (EAT)
**Authority boundary:** §11 — one diagnostic only; no corrections, no second run, no later stages, no deployment, no commits.
**Diagnostic verdict (§10):** **BLOCKED — the diagnostic could not be executed within authorization.**
**S3-B surface-recovery verdict:** **remains FAIL.** This report does **not** relabel the previous failure.

> This report is additive. It does not replace or rescore `STAGE3/S3B_POST_IMPLEMENTATION_LIVE_VALIDATION.md` (FAIL) or `S3B_POST_IMPL_LIVE/S3B_POSTLIVE_ROOT_CAUSE_ANALYSIS.md`. It does not modify `S3B_FINAL_REVIEW/`. All prior evidence and verdicts stand.

---

## 1. Outcome in one paragraph

I executed the mandatory preflight (§3), verified the JAR/source/git/world identities, and traced the production call paths for every mechanism §5 asks to instrument. The result is decisive and was reached **without launching Minecraft and without modifying any world, source, configuration or Git state**: the deployed build **does not emit any of the per-update telemetry §5.1–§5.4 and §5.6 require**, and §5 states that *if additional instrumentation requires source modification, do not implement it under this authorization; stop and report the exact instrumentation gap and proposed minimal instrumentation patch for separate approval.* Because the required instrumentation does not exist and cannot be added under this authorization, the diagnostic **could not be executed within authorization** → verdict **BLOCKED**. The instrumentation gap, the field-by-field coverage (no field filled with zero, every missing field explained), and the proposed minimal patch are delivered for separate approval.

---

## 2. Preflight results (§3)

Full detail in `S3B_DIAGNOSTIC_PREFLIGHT.md`. Summary:

| §3 preflight item | Result |
|---|---|
| Git state | branch `main`; HEAD `6a997755…`; 623 status entries; 2 stashes (`stash@{0}`, `stash@{1}`) untouched. **No Git mutation performed.** |
| Deployed JAR SHA-256 | `61a47d9836dbbc95fe207164903ba78e9b125e83722f35385c97554acd85f52d` |
| JAR ↔ source correspondence | Deployed runtime JAR is **byte-identical** (`cmp`) to `build/libs/utdmod-1.4.0-road-ecology.jar`. Embedded provenance: `build.id=20261124_124410`, `git.commit=6a997755…`, `git.branch=main`, `git.dirty=true`, `source.fingerprint=7f86e81b1d87bcf102a6557a3924c7a4955304da0374b488e1fef26d5173dfea`, `source.file.count=403`, `class.hash.stage=runtime_loaded`. Correspondence confirmed; **no mismatch → no stop on §3 provenance grounds.** |
| Reports / implementation inspected | `STAGE3/S3B_POST_IMPLEMENTATION_LIVE_VALIDATION.md` (FAIL), `S3B_POST_IMPL_LIVE/S3B_POSTLIVE_ROOT_CAUSE_ANALYSIS.md`, `S3B_FINAL_REVIEW/` (read-only). |
| Production call paths traced | `SuccessionModel.update/recover/degrade`, `transitionZoneNeighbourPressure`, `RegionEcologyManager.stepLocalEcology`/`selectChunks`, `TerrainMutationSafety.restoreGroundToGrass` call sites, `EcologicalVegetationActuator.actuate`, `ExperimentLogger` emission sites. |
| Rules N/M/R specification | **NOT LOCATED — evidence gap.** No `S3B_RECOVERY_SEMANTICS_CORRECTION_SPEC.md` (or equivalent) exists anywhere in the repository. The rules are referenced only by code comments and by the test class `S3BRecoveryCorrectionTest.java`. Per §3, this gap is documented and **not** reconstructed from memory. (Carried forward from the prior audit's `MISSING_AND_EXCLUDED.md`.) |

**No §3 stop condition fired on identity grounds** (JAR matches, git state as expected, no world touched).

---

## 3. Why the diagnostic is BLOCKED (§5)

### 3.1 §5 is a hard constraint

§5 (verbatim, decisive clause): *"Instrumentation must be observational. Prefer existing telemetry and read-only logging. **If additional instrumentation requires source modification, do not implement it under this authorization. Stop and report the exact instrumentation gap and proposed minimal instrumentation patch for separate approval.**"*

### 3.2 The deployed build does not emit the required records

Enumerated from source and confirmed against a real live run:

- `ExperimentLogger` emits exactly ten event types: `run_start`, `actuator_invocation`, `actuator_decision`, `perturbation_applied`, `integration_step`, `substrate_snapshot`, `interpretation_snapshot`, `perturbation`, `field_summary`, `run_end` (plus `semantic_provenance` from the provenance layer). **None is a per-update succession, disturbance-decomposition, recovery-support, ground-restoration or scheduler-selection record.**
- The live S3-B run `2026-11-24T15-42-46` contains only `actuator_invocation` (126), `substrate_snapshot` (5,358), `run_start` (1) and `semantic_provenance` (1) — i.e. the emission surface is exactly as the source shows.
- `RegionEcologyManager.stepLocalEcology` performs the succession update and emits **no telemetry**; the only runtime effect is a stage-change `UTDEvent`. The selected-chunk list from `selectChunks(...)` is not logged.
- `SuccessionModel.update` computes the recover/degrade branch and the reset, and logs nothing.
- `EcologicalVegetationActuator.actuate()` collapses **all** gate failures into a single `THRESHOLD_NOT_MET` with no per-gate reason, so §5.5's "exact gate responsible" cannot be recovered even from the actuator log.

Therefore §5.1 (branch, reason, reset flag, per-update deltas), §5.2 (all decomposition), §5.3 (support value and gates), §5.4 (ground-restoration evaluation/eligibility/selection/mutation outcome) and §5.6 (target-specific scheduler selection) are **NOT RECORDED** (see `S3B_DIAGNOSTIC_COVERAGE_MATRIX.md`).

### 3.3 The previous run already documented the same gap

`STAGE3/S3B_POST_IMPLEMENTATION_LIVE_VALIDATION.md` §8 and §14.2 record, of the *same* build: *"…per-unit raw/applied neighbour pressure, fresh-vs-historical disturbance energy, or the selected branch/action per unit … could not be logged … no production source was modified to add instrumentation."* And `S3B_POSTLIVE_ROOT_CAUSE_ANALYSIS.md` §8 lists exactly this "additional telemetry required for a future diagnostic (NOT run here)". The new authorization's §5 targets precisely this gap. The gap is real, pre-established, and unresolved.

### 3.4 Why not simply run with existing telemetry

The existing surfaces yield only **sampled point-in-time** succession state, **aggregate** counters, **substrate-field** snapshots and **collapsed** actuator outcomes. §5 forbids aggregating-only records; §5.2 forbids combining contributions before logging; §5.6 forbids substituting cadence arithmetic for actual selection records. A run with the existing telemetry would reproduce the *same* evidence gap — which §6 explicitly forbids: *"The purpose is to explain the failed recovery result, not to repeat the same experiment without better evidence."* Running would consume host resources for no additional diagnostic power, and the host is still recovering from the previous ≈992 MB telemetry run.

### 3.5 The stop is itself the prescribed action

§5 mandates **stop and report the gap + proposed minimal patch**. §10 provides **BLOCKED — the diagnostic could not be executed within authorization** as the exact verdict for this situation. No Minecraft process was launched; no world was copied or opened; no source/config/Git change was made.

---

## 4. §8 analysis — what can and cannot be answered

The diagnostic was not executed, so §8's questions are answered **only** to the extent the *existing baseline evidence* permits, with each answer explicitly labelled **OBSERVED**, **INFERRED** (from sampled signatures), **SOURCE FACT**, or **UNRESOLVED (needs the required instrumentation)**. Full treatment in `S3B_DIAGNOSTIC_ROOT_CAUSE.md`.

| §8 question | Current status | Basis |
|---|---|---|
| Q1 Did recovery progress increase on target units? | **INFERRED / PARTIAL** — yes, `rec 0.00 → 0.30` (sampled snapshots). Per-update increase not observed. | Prior run snapshots |
| Q2 Was it then reset by degradation? | **INFERRED** — units with `regen≈0.9, rec=0.000` imply a reset; not observed per update. | Sampled signatures + source |
| Q3 Exact disturbance contribution causing each degradation | **UNRESOLVED** | §5.2 not recorded |
| Q4 Did neighbour pressure stay positive in uniform degraded interiors? | **UNRESOLVED** | §5.2 not recorded |
| Q5 Was local recovery support actually positive, and when? | **UNRESOLVED** | §5.3 not recorded |
| Q6 Was regeneration potential sufficient to permit restoration? | **INFERRED** — `regen=1.000` on recovering units; sufficiency not observed per update. | Sampled + source |
| Q7 Was the ground-restoration branch evaluated? | **UNRESOLVED** | §5.4 not recorded |
| Q8 Why did ground restoration fail to persist? | **UNRESOLVED** | §5.4 not recorded |
| Q9 Did AWE-5 reject vegetation, and which gate? | **UNRESOLVED (gate)** — rejection recorded (`THRESHOLD_NOT_MET`), but the responsible gate is not distinguishable. | §5.5 partial |
| Q10 How many target-chunk updates occurred, at which ticks? | **UNRESOLVED** | §5.6 not recorded |
| Q11 Did terrain changes persist after save/reload? | **ANSWERABLE** (census harness) — not exercised this diagnostic. | Existing harness |
| Q12 Did the control region remain unchanged? | **ANSWERABLE** (census harness) — not exercised this diagnostic. | Existing harness |

No single claim that "recovery is or is not working" is made. Local succession recovery, ground restoration, vegetation establishment and persisted terrain changes are treated as separate outcomes throughout.

---

## 5. Instrumentation gap (exact)

The following quantities are computed in the deployed build and are **never written to any log, command output or persisted field**. They can only be produced by a source instrumentation change:

1. **Succession branch & reason** — the `energy > 0.0` vs `support > 0.0` decision and its inputs, per local update (`SuccessionModel.update`).
2. **Recovery-reset flag** — whether `degrade()` executed `setRecoveryProgress(0.0)`.
3. **Disturbance decomposition** — fresh consumed, decaying memory, raw neighbour pressure, gated neighbour pressure, active energy passed in (`RegionEcologyManager`/`DormantEvolution`).
4. **Recovery support** — the `recoverySupport` value, low-tension tick count, and support/regen gate pass/fail reasons.
5. **Ground-restoration path** — evaluation, eligibility, selected action, intended transformation, mutation attempt, accept/reject and reason.
6. **Scheduler selection** — the per-step selected region/chunk set and tick (`selectChunks`).
7. **AWE-5 gate identity** — which specific gate produced a rejection.

The minimal, strictly observational patch that would lift the block is specified in `S3B_DIAGNOSTIC_PROPOSED_INSTRUMENTATION.md`. **It has not been implemented.**

---

## 6. Constraint compliance (§4 / §11)

| Constraint | Compliance |
|---|---|
| Use disposable world only; never modify preserved `world_b` | **Complied** — no world opened; `world_b` verified unchanged (`b817a477…`). |
| Never modify the original S3-B evidence package | **Complied** — untouched; this package is a new sibling directory. |
| Never overwrite harness records / experiment IDs | **Complied** — new ID `S3B-DIAG-1`; nothing reused or overwritten. |
| Max 64 loaded regions | **N/A** — no server started (0 regions). |
| No production/shared server | **Complied** — no server started. |
| No 1,024-region campaign / no S3-C / no Run 2–3 | **Complied** — none started. |
| No source/config/coefficient/equation/threshold/rate/acceptance changes | **Complied** — none made. |
| No AWE coupling/actuator changes | **Complied** — none made. |
| No forcing a PASS / no semantic workaround | **Complied** — none. |
| No Git mutation (no commit/push/reset/clean/stash/branch switch) | **Complied** — status count still 623; 2 stashes intact. |
| No delete/rename/overwrite | **Complied** — additive files only. |
| If a semantic defect is found, do not fix it; write a defect report and stop | **Complied** — see §7 below and `S3B_DIAGNOSTIC_ROOT_CAUSE.md`. |

**No §7 stop condition beyond the §5 instrumentation stop was triggered** (no unauthorized source change was required to *detect* the gap; the gap report is the prescribed output).

---

## 7. Semantic-defect status (§7 / Section 13.2)

A **candidate** semantic defect is identified from source-code evidence but is **NOT established as the root cause** (a diagnostic verdict of ROOT CAUSE IDENTIFIED would require the direct runtime evidence this authorization cannot collect):

- **Observed/source fact:** `SuccessionModel.degrade()` sets `recoveryProgress = 0.0`; `SuccessionModel.update` selects `degrade()` whenever `energy > 0.0`, and `transitionZoneNeighbourPressure` (Rule N, spread-only) supplies `energy` to a unit that recovers **below** its still-degraded neighbourhood mean. A unit that improves therefore re-acquires the pressure that degrades it, resetting its recovery.
- **Evidence class:** source-code fact + sampled-signature inference (`regen≈0.9, rec=0.000` units). **Not** per-update runtime-observed.

Because §7 forbids fixing a semantic defect and requires stopping, the **full eight-part defect report is deferred** until the required instrumentation yields direct runtime evidence. The candidate mechanism, its evidence class and the specific owner decision required are recorded in `S3B_DIAGNOSTIC_ROOT_CAUSE.md`.

---

## 8. Deliverables (this package)

`analysis/AWE_LIVE_VALIDATION/S3B_INSTRUMENTED_DIAGNOSTIC/`

| Deliverable | Role |
|---|---|
| `S3B_INSTRUMENTED_DIAGNOSTIC_REPORT.md` | This report (main). |
| `S3B_DIAGNOSTIC_ROOT_CAUSE.md` | Candidate mechanisms + §8 answer ledger, each labelled by evidence class. |
| `S3B_DIAGNOSTIC_COVERAGE_MATRIX.md` | §5 field-by-field RECORDED / NOT RECORDED / NOT APPLICABLE, no zero-filling. |
| `S3B_DIAGNOSTIC_PROPOSED_INSTRUMENTATION.md` | The minimal observational patch (NOT implemented). |
| `S3B_DIAGNOSTIC_PREFLIGHT.md` | Git snapshot, JAR identity/provenance, world identity, invariants, config + intervention log. |
| `S3B_DIAGNOSTIC_TELEMETRY.csv` | Per-update telemetry — **NOT APPLICABLE** (not executed); status line, not zero-filled. |
| `S3B_DIAGNOSTIC_SCHEDULER.csv` | Per-selection records — **NOT APPLICABLE**; status line. |
| `S3B_DIAGNOSTIC_ACTUATOR.csv` | Per-invocation records — **NOT APPLICABLE**; status line. |
| `S3B_DIAGNOSTIC_CENSUS.csv` | Initial/final target+control censuses — **NOT APPLICABLE**; status line. |
| `MANIFEST.sha256` | SHA-256 of every file in this package. |
| `S3B_INSTRUMENTED_DIAGNOSTIC.zip` | Zip archive of the completed package. |

**Server logs / runtime evidence:** **NOT APPLICABLE** — no run. The prior run's server log remains at `runtime/server/logs/S3Bpostlive1_server.log` (read-only, unmodified; SHA-256 `8e51e50367071b62cdcb11d77851dde6e9689e74f4ee7890b85ff70895cb6da1` per the prior report).

---

## 9. Diagnostic verdict (§10)

> **BLOCKED — the diagnostic could not be executed within authorization.**

The single blocking condition is the §5 instrumentation constraint: the deployed build does not emit the required per-update records, and §5 forbids adding instrumentation under this authorization. No other §7 stop condition was triggered.

**This is not an S3-B acceptance PASS. The S3-B surface-recovery verdict remains FAIL** unless the established acceptance criteria are independently demonstrated. Local succession recovery (126 FRACTURED → 79 FRACTURED + 47 EARLY_RECOVERY) does **not** constitute surface restoration and does **not** change the verdict.

---

## 10. Owner decision required

To lift the block, one of the following owner decisions is required (no action taken pending this):

1. **Approve the minimal observational instrumentation** in `S3B_DIAGNOSTIC_PROPOSED_INSTRUMENTATION.md` (replacing the deployed JAR with a rebuilt, instrumented JAR), then authorize one diagnostic run under a new authorization; **or**
2. **Re-scope the diagnostic** to the subset of §8 questions answerable read-only (Q11, Q12), accepting that Q3–Q5 and Q7–Q10 remain unresolved; **or**
3. **Close the diagnostic** and proceed by owner decision on the candidate semantic defect in §7 using the prior evidence.

Per §11, I am stopping here and awaiting explicit owner review.
