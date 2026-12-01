# S3-B Diagnostic — Root-Cause Ledger

**Authorization:** "S3-B Instrumented Recovery Diagnostic — Execution Authorization" (§5, §7, §8, §10)
**Experiment ID:** `S3B-DIAG-1` — **NOT STARTED (BLOCKED)**
**Build:** `utdmod-1.4.0-road-ecology.jar` SHA-256 `61a47d98…`; commit `6a997755…`
**Diagnostic verdict:** **BLOCKED** (see `S3B_INSTRUMENTED_DIAGNOSTIC_REPORT.md`)

> §1 of the authorization: *"Do not assume any one of these is the root cause before collecting evidence."* This ledger therefore classifies each candidate mechanism by **evidence class** and does **not** assert a root cause. Direct runtime isolation requires the instrumentation in `S3B_DIAGNOSTIC_PROPOSED_INSTRUMENTATION.md`, which this authorization does not permit.

**Evidence classes used below**

- **OBSERVED** — a direct runtime fact from the prior live run's persisted records.
- **SOURCE FACT** — read directly from the production source at the pinned commit.
- **INFERRED** — a conclusion drawn from sampled signatures; not per-update observed.
- **CALCULATED** — an arithmetic consequence of source constants and observed counters.
- **UNRESOLVED** — cannot be determined without the required instrumentation.

---

## 1. Candidate mechanisms §1.1–§1.7

| §1 mechanism | Status | Evidence | What is missing |
|---|---|---|---|
| **1. Recovery progress interrupted/reset by degradation** | **INFERRED (strong)** | Persisted units at `regen≈0.9, rec=0.000` (OBSERVED signatures) are consistent with `recover()` raising both, then `degrade()` resetting `rec`. SOURCE FACT: `degrade()` sets `recoveryProgress=0.0`; `update()` picks `degrade()` when `energy>0`. | Per-update reset flag and branch reason (§5.1) — **not recorded**. |
| **2. Ground-restoration branch eligibility & action selection** | **UNRESOLVED** | SOURCE FACT: restoration runs via `TerrainMutationSafety.restoreGroundToGrass` at `applyRecoveryStage`/`applyGrowing`/`applyRecovery`. | Whether it was evaluated/eligible/selected/attempted per update (§5.4) — **not recorded**. |
| **3. Recovery-support & regeneration availability** | **PARTIAL** | OBSERVED: recovering units reach `regen=1.000`. | The `recoverySupport` value and gate outcomes (§5.3) — **not recorded**. |
| **4. Fresh disturbance & neighbour-pressure contributions** | **UNRESOLVED** | SOURCE FACT: `transitionZoneNeighbourPressure` is spread-only (fires when `own < mean`). | Fresh vs decaying vs raw/gated neighbour pressure per update (§5.2) — **not recorded**. |
| **5. AWE-5 vegetation actuator rejection** | **PARTIAL** | OBSERVED: target invocations returned `THRESHOLD_NOT_MET`; ecology `vegetationCondition` ≈0.0895 vs `MIN_VEGETATION_CONDITION = 0.35` (SOURCE FACT). | Which **gate** produced each rejection (§5.5) — **not recorded** (all gates collapse to one code). |
| **6. Target-chunk scheduler selection frequency & timing** | **UNRESOLVED** | CALCULATED: cadence implies ≈1 update/target per ~317 ticks. | Actual per-selection tick/region/chunk (§5.6) — **not recorded**. |
| **7. Persistence of attempted terrain changes** | **ANSWERABLE, not exercised** | Persisted census + reload verification exist (`s3_surface_census.py`). | A run to exercise it (not started). |

---

## 2. §8 answer ledger

Each answer is scoped to what the *existing baseline evidence* supports. The diagnostic itself did not run.

**Q1. Did recovery progress increase on target units?**
**INFERRED: yes, slowly.** Persisted target unit advanced `rec 0.000 → 0.1267 → 0.2984` across the three sampled snapshots. The **per-update** increase is **UNRESOLVED** (§5.1 not recorded).

**Q2. Was it subsequently reset by degradation?**
**INFERRED: yes, for some units.** Units persisting at `regen≈0.9, rec=0.000` cannot be explained by progression alone; `degrade()` resetting `rec` is the consistent explanation (SOURCE FACT for the reset; INFERRED for its occurrence). Direct per-update confirmation is **UNRESOLVED**.

**Q3. What exact disturbance contribution caused each degradation update?**
**UNRESOLVED.** Requires §5.2 decomposition (fresh, decaying memory, neighbour pre/post gating, active energy) — not recorded. Cannot be calculated from aggregates.

**Q4. Did neighbour pressure remain positive in uniform degraded interiors?**
**UNRESOLVED.** Rule N's spread-only gate is a SOURCE FACT, but the raw/gated pressure values per unit were never recorded (§5.2). Whether interiors stayed at zero pressure after gating is **not** directly verified at runtime.

**Q5. Was local recovery support actually positive, and when?**
**UNRESOLVED.** The `recoverySupport` value and its gates were never recorded (§5.3). Per §5.3, a regional `REGION_RECOVERING`/stress-zero event is **not** admissible as evidence of local support.

**Q6. Was regeneration potential sufficient to permit restoration?**
**INFERRED: regeneration is not the limiter.** Recovering units reach `regen=1.000` (OBSERVED). Whether the *ground-restoration* gate then admits restoration is **UNRESOLVED** (§5.4). Sufficiency per update is **not** observed.

**Q7. Was the ground-restoration branch evaluated?**
**UNRESOLVED.** §5.4 not recorded.

**Q8. If evaluated, why did it fail to produce persistent terrain changes?**
**UNRESOLVED.** §5.4 not recorded. The vegetation-actuator rejection (Q9) is a **separate** mechanism and, per §5.4, must not be read as evidence about the ground path.

**Q9. Did AWE-5 reject vegetation establishment, and which exact gate caused each rejection?**
**PARTIAL.** Rejection is OBSERVED (`THRESHOLD_NOT_MET` on target invocations). The **specific gate** is **UNRESOLVED**: `EcologicalVegetationActuator.actuate()` collapses all gate failures into a single outcome code (SOURCE FACT), so the log cannot distinguish, e.g., the vegetation-condition gate from the substrate-authorisation or cooldown gates.

**Q10. How many actual target-chunk updates occurred, and at which ticks?**
**UNRESOLVED.** §5.6 not recorded. Only the aggregate `local_succession_updates` counter exists; §5.6 forbids substituting cadence arithmetic for actual selection records.

**Q11. Did terrain changes persist after save/reload?**
**ANSWERABLE (not exercised).** The persisted terrain census (including post-reload) is recorded by `s3_surface_census.py`. No run was started, so no fresh measurement was taken; the prior run's persisted census stands.

**Q12. Did the control region remain unchanged?**
**ANSWERABLE (not exercised).** Same harness. The prior run's control (`(-12,-11)`) was byte-identical t0→final (OBSERVED). No fresh measurement was taken.

---

## 3. Candidate semantic defect (§7 / Section 13.2)

**Status: candidate only — NOT established.**

**1. Observed behaviour (baseline).** Across ≈16,717 ticks of observation on the preserved defective state, the target chunk surface moved only `−1 coarse_dirt / +1 grass_block` (OBSERVED), while the local target unit advanced `rec 0.00 → 0.30` (OBSERVED, sampled).

**2. Expected behaviour.** Per the S3-B acceptance criteria (unchanged), recovery should begin within 2,000 ticks and produce staged ground-before-cover restoration in the target chunk.

**3. Exact source path and relevant code.**
- `src/main/java/com/utdmod/ecology/SuccessionModel.java` — `update(...)` selects `degrade()` when `energy > 0.0`; `degrade()` sets `setRecoveryProgress(0.0)`; `recover()` is the only raiser of `regenerationPotential`; `transitionZoneNeighbourPressure(...)` is spread-only (`own < mean`).
- `src/main/java/com/utdmod/ecology/RegionEcologyManager.java` — `stepLocalEcology(...)`; ground-restoration call sites `applyRecoveryStage`/`applyGrowing`/`applyRecovery` gating through `TerrainMutationSafety.restoreGroundToGrass`; `selectChunks(...)`.
- `src/main/java/com/utdmod/field/EcologicalVegetationActuator.java` — `actuate()` collapses gate failures to `THRESHOLD_NOT_MET`.

**4. Runtime evidence supporting the finding.** Persisted local-unit signatures (`regen≈0.9, rec=0.000` alongside units at `rec≈0.30`), the target's `vegetationCondition≈0.0895` vs `0.35`, and the near-static surface census. **This is sampled evidence, not per-update evidence.**

**5. Minimal proposed correction.** *Not proposed here.* A correction cannot be responsibly specified until the branch/reset behaviour is directly observed per update (mechanism 1) and the ground-restoration path is observed (mechanism 2). Proposing a coefficient/equation change now would violate §4 and §3.

**6. Possible side effects.** Indeterminate without per-update evidence (a reset change, a neighbour-pressure change and a restoration-gate change have different, potentially conflicting effects on stability and on Rules N/M/R).

**7. Tests required to validate any correction.** Would build on `S3BRecoveryCorrectionTest.java` plus new per-update assertions; **not** implementable until the instrumentation exists.

**8. Specific owner decision required.** See `S3B_INSTRUMENTED_DIAGNOSTIC_REPORT.md` §10 (approve instrumentation / re-scope / close).

Per §7: a semantic defect is **not** fixed here, and this diagnostic **stops** without proposing a source change.

---

## 4. What would convert UNRESOLVED → OBSERVED

Every UNRESOLVED item above is UNRESOLVED for exactly one reason: the required quantity is computed but **never emitted**. Emitting it (observationally, without behaviour change) is the minimal patch in `S3B_DIAGNOSTIC_PROPOSED_INSTRUMENTATION.md`. With that patch, a single run of the same duration would resolve Q3–Q5 and Q7–Q10 as **OBSERVED** facts and would confirm or refute the Q1/Q2/Q6 inferences directly.
