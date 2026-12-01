# S3-B Observational Instrumentation — Rules N/M/R Traceability

Task directive (§4): *Before implementation, locate the authoritative owner-approved specification
for Rules N/M/R.* If it cannot be located, record the missing specification as an evidence gap and
produce a source-to-reported-approval traceability table using only verifiable records.

Status: **AUTHORITATIVE SPECIFICATION NOT LOCATED — recorded as an evidence gap.** No independent
verification against an original approval is claimed.

---

## 1. Finding

The authoritative owner-approved specification for Rules N/M/R
(`S3B_RECOVERY_SEMANTICS_CORRECTION_SPEC.md` or equivalent) is **ABSENT** from the repository. No
dedicated specification document describing Rules N/M/R exists anywhere on disk. The rules exist only
as:

- (a) **code comments** in `src/main/java/com/utdmod/ecology/SuccessionModel.java` and
  `src/main/java/com/utdmod/ecology/RegionEcologyManager.java`, and
- (b) the focused test class `src/test/java/com/utdmod/ecology/S3BRecoveryCorrectionTest.java`.

This absence is itself already documented as an evidence gap in at least two prior audit artifacts
(see rows 22–23 below), both stating the spec is "NOT LOCATED" and "not reconstructed from memory".

### 1.1 Rule definitions as implemented (for traceability only — not a substitute for a spec)

| Rule | Concern (as stated in §4) | Implementation locus |
|---|---|---|
| **N** | Neighbour pressure is spread-only; suppressed in equal-severity or uniform degraded interiors. | `SuccessionModel.transitionZoneNeighbourPressure` / gate at `SuccessionModel.java` L276–295; consumed at `RegionEcologyManager.java` L1494–1495 |
| **M** | Fresh (active) disturbance is separated from decaying disturbance memory. | `LocalEcologyState` fresh accumulator (`consumeFreshDisturbance`), consumed at `RegionEcologyManager.java` local ladder step |
| **R** | Succession action routing uses authoritative local succession state, not blended effective stages. | `RegionEcologyManager.java` L1868–1873 (Rule R routing), L1892 |

These three statements are reproduced **only** to anchor the traceability table; they are not an
owner-approved specification and must not be treated as one.

---

## 2. Traceability table (verifiable records only)

Every verifiable record referencing Rule(s) N/M/R, with file, line(s) and a short quote. "Src" =
principal implementation locus; "Test" = focused test; "Doc" = analysis/evidence record.

| # | File | Line(s) | Kind | Quote |
|---|---|---|---|---|
| 1 | `src/test/java/com/utdmod/ecology/S3BRecoveryCorrectionTest.java` | 16 | Test | "Focused regression tests for the owner-approved S3-B recovery correction." |
| 2 | `src/test/java/com/utdmod/ecology/S3BRecoveryCorrectionTest.java` | 26 | Test | "Neighbour disturbance is a spread-only active term (Rule N)." |
| 3 | `src/test/java/com/utdmod/ecology/S3BRecoveryCorrectionTest.java` | 27–28 | Test | "Only active (fresh) disturbance drives the succession ladder; decaying local memory cannot pin it (Rule M)." |
| 4 | `src/test/java/com/utdmod/ecology/S3BRecoveryCorrectionTest.java` | 29 | Test | "Restoration routing follows the unit's genuine local recovery state (Rule R)." |
| 5 | `src/test/java/com/utdmod/ecology/S3BRecoveryCorrectionTest.java` | 136 | Test | "// S3-B Rule N: transition-zone neighbour pressure is a spread-only active term." |
| 6 | `src/test/java/com/utdmod/ecology/S3BRecoveryCorrectionTest.java` | 145 | Test | "// is preserved. Only the neighbour term changes: a unit's own disturbance (Rule M fresh energy)" |
| 7 | `src/test/java/com/utdmod/ecology/S3BRecoveryCorrectionTest.java` | 231 | Test | "// Rule N: uniformly degraded neighbours export no inward pressure for this unit." |
| 8 | `src/test/java/com/utdmod/ecology/S3BRecoveryCorrectionTest.java` | 257 | Test | "// S3-B Rule M: only active (fresh) disturbance drives the succession ladder." |
| 9 | `src/test/java/com/utdmod/ecology/S3BRecoveryCorrectionTest.java` | 300 | Test | "// Next step: no fresh event, and (Rule N) no neighbour spread in a uniform interior." |
| 10 | `src/test/java/com/utdmod/ecology/S3BRecoveryCorrectionTest.java` | 311 | Test | "// S3-B Rule R: restoration routing follows genuine local recovery." |
| 11 | `src/test/java/com/utdmod/ecology/S3BRecoveryCorrectionTest.java` | 322 | Test | "// degradation family. Rule R requires routing by the unit's OWN succession state, which is" |
| 12 | `src/test/java/com/utdmod/ecology/S3BRecoveryCorrectionTest.java` | 334 | Test | "Rule R: the authoritative local state is recovery-family, so routing must favour recovery" |
| 13 | `src/main/java/com/utdmod/ecology/SuccessionModel.java` | 277–278 | Src | "Transition-zone neighbour-pressure gate — spread-only rule (owner-approved S3-B semantics; this intentionally supersedes the earlier Addendum-C contrast rule)." |
| 14 | `src/main/java/com/utdmod/ecology/RegionEcologyManager.java` | 1494–1495 | Src | "// Bounded neighbour disturbance pressure, gated by the spread-only transition-zone // rule (owner-approved S3-B semantics): neighbour pressure propagates degradation only" |
| 15 | `src/main/java/com/utdmod/ecology/RegionEcologyManager.java` | 1868–1873 | Src | "Rule R: a unit whose own succession state is recovery-family is always treated as recovering" |
| 16 | `src/main/java/com/utdmod/ecology/RegionEcologyManager.java` | 1892 | Src | "// Rule R: the authoritative local succession state decides recovery routing." |
| 17 | `src/test/java/com/utdmod/ecology/RegionEcologyVisualWiringTest.java` | 62 | Test | "// Rule R (S3-B): the router must not let a blended degradation-family effective stage" |
| 18 | `src/test/java/com/utdmod/ecology/RegionEcologyVisualWiringTest.java` | 68 | Test | "Rule R: the router must consult the authoritative local succession state" |
| 19 | `src/test/java/com/utdmod/ecology/RegionEcologyVisualWiringTest.java` | 70 | Test | "Rule R: routing by the local state must use the local stage index, not only the blend" |
| 20 | `src/test/java/com/utdmod/ecology/S3BInstrumentationTelemetryTest.java` | 257 | Test | "double after = 0.0; // uniformly degraded interior suppresses the neighbour term (Rule N)" |
| 21 | `analysis/AWE_LIVE_VALIDATION/S3B_INSTRUMENTED_DIAGNOSTIC/S3B_DIAGNOSTIC_PREFLIGHT.md` | 21 | Doc | "The owner-approved Rules N/M/R corrections remain uncommitted on a dirty tree, exactly as authorized previously." |
| 22 | `analysis/AWE_LIVE_VALIDATION/S3B_INSTRUMENTED_DIAGNOSTIC/S3B_DIAGNOSTIC_PREFLIGHT.md` | 101 | Doc | "Rules N/M/R specification: NOT LOCATED. No S3B_RECOVERY_SEMANTICS_CORRECTION_SPEC.md (or equivalent) exists in the repository" |
| 23 | `analysis/AWE_LIVE_VALIDATION/S3B_INSTRUMENTED_DIAGNOSTIC/S3B_INSTRUMENTED_DIAGNOSTIC_REPORT.md` | 35 | Doc | "Rules N/M/R specification | NOT LOCATED -- evidence gap. … not reconstructed from memory." |
| 24 | `analysis/AWE_LIVE_VALIDATION/S3B_INSTRUMENTED_DIAGNOSTIC/S3B_DIAGNOSTIC_COVERAGE_MATRIX.md` | 64 | Doc | "Spread-only gate output not logged." |
| 25 | `analysis/AWE_LIVE_VALIDATION/S3B_INSTRUMENTED_DIAGNOSTIC/S3B_DIAGNOSTIC_ROOT_CAUSE.md` | 48 | Doc | "Rule N's spread-only gate is a SOURCE FACT, but the raw/gated pressure values per unit were never recorded" |
| 26 | `analysis/AWE_LIVE_VALIDATION/S3B_INSTRUMENTED_DIAGNOSTIC/S3B_DIAGNOSTIC_ROOT_CAUSE.md` | 93 | Doc | "…(a reset change, a neighbour-pressure change and a restoration-gate change have different … effects … on Rules N/M/R)." |
| 27 | `analysis/AWE_LIVE_VALIDATION/S3B_INSTRUMENTED_DIAGNOSTIC/S3B_DIAGNOSTIC_PROPOSED_INSTRUMENTATION.md` | 128 | Doc | "No change to Rule N/M/R semantics." |
| 28 | `analysis/AWE_LIVE_VALIDATION/S3B_INSTRUMENTED_DIAGNOSTIC/S3B_INSTRUMENTED_DIAGNOSTIC_REPORT.md` | 137 | Doc | "…transitionZoneNeighbourPressure (Rule N, spread-only) supplies energy to a unit that recovers below its still-degraded neighbourhood mean." |
| 29 | `analysis/AWE_LIVE_VALIDATION/S3B_POST_IMPL_LIVE/S3B_POSTLIVE_ROOT_CAUSE_ANALYSIS.md` | 4–5 | Doc | "Subject: Why local succession recovery (Rules N/M/R build) did not produce the …" |
| 30 | `analysis/AWE_LIVE_VALIDATION/S3B_POST_IMPL_LIVE/S3B_POSTLIVE_ROOT_CAUSE_ANALYSIS.md` | 53 | Doc | "Under Rule N's spread-only gate, a unit that becomes strictly healthier …" |
| 31 | `analysis/AWE_LIVE_VALIDATION/S3B_POST_IMPL_LIVE/S3B_POSTLIVE_ROOT_CAUSE_ANALYSIS.md` | 269 | Doc | "Rule N re-acquires neighbour pressure on a recovering unit (Contributing factor)." |
| 32 | `analysis/AWE_LIVE_VALIDATION/S3B_POST_IMPL_LIVE/S3B_POSTLIVE_ROOT_CAUSE_ANALYSIS.md` | 390 | Doc | "Active (fresh) disturbance" |
| 33 | `analysis/AWE_LIVE_VALIDATION/S3B_POST_IMPL_LIVE/S3B_POSTLIVE_ROOT_CAUSE_ANALYSIS.md` | 391 | Doc | "Neighbour-pressure contribution (Rule N)" |
| 34 | `analysis/AWE_LIVE_VALIDATION/S3B_POST_IMPL_LIVE/S3B_POSTLIVE_ROOT_CAUSE_ANALYSIS.md` | 406 | Doc | "## 6. Rules N / M / R implementation audit" |
| 35 | `analysis/AWE_LIVE_VALIDATION/S3B_POST_IMPL_LIVE/S3B_POSTLIVE_ROOT_CAUSE_ANALYSIS.md` | 413 | Doc | "### Rule N -- spread-only neighbour pressure" |
| 36 | `analysis/AWE_LIVE_VALIDATION/S3B_POST_IMPL_LIVE/S3B_POSTLIVE_ROOT_CAUSE_ANALYSIS.md` | 429 | Doc | "### Rule M -- active (fresh) disturbance only drives the ladder" |
| 37 | `analysis/AWE_LIVE_VALIDATION/S3B_POST_IMPL_LIVE/S3B_POSTLIVE_ROOT_CAUSE_ANALYSIS.md` | 445–449 | Doc | "Interaction note (Rule N x Rule M): … Rule N can synthesise an 'active disturbance' that Rule M then treats as fresh." |
| 38 | `analysis/AWE_LIVE_VALIDATION/S3B_POST_IMPL_LIVE/S3B_POSTLIVE_ROOT_CAUSE_ANALYSIS.md` | 452 | Doc | "### Rule R -- routing by authoritative local succession state" |
| 39 | `analysis/AWE_LIVE_VALIDATION/S3B_POST_IMPL_LIVE/S3B_POSTLIVE_ROOT_CAUSE_ANALYSIS.md` | 467 | Doc | "Summary (section 6): Rules N/M/R are source-level implemented and their focused tests pass." |
| 40 | `analysis/AWE_LIVE_VALIDATION/S3B_INSTRUMENTATION_IMPLEMENTATION/S3B_INSTRUMENTATION_DESIGN.md` | 145 | Doc | "The instrumentation is isolated from Rules N/M/R decision semantics: it observes the values those rules consume but never participates in a decision." |
| 41 | `analysis/AWE_LIVE_VALIDATION/STAGE3/S3B_POST_IMPLEMENTATION_LIVE_VALIDATION.md` | 5 | Doc | "newly verified implementation (Rules N, M, R)" |
| 42 | `analysis/AWE_LIVE_VALIDATION/STAGE3/S3B_POST_IMPLEMENTATION_LIVE_VALIDATION.md` | 10 | Doc | "owner-approved N/M/R corrections are uncommitted, as authorized" |
| 43 | `analysis/AWE_LIVE_VALIDATION/STAGE3/S3B_POST_IMPLEMENTATION_LIVE_VALIDATION.md` | 82 | Doc | "uniformly-degraded interior (126 contiguous FRACTURED units) to exercise Rule N." |
| 44 | `analysis/AWE_LIVE_VALIDATION/STAGE3/S3B_POST_IMPLEMENTATION_LIVE_VALIDATION.md` | 171–172 | Doc | "…The fresh-decay (Rule M) and spread-only (Rule N) intermediates therefore could not be logged per unit" |
| 45 | `analysis/AWE_LIVE_VALIDATION/STAGE3/S3B_POST_IMPLEMENTATION_LIVE_VALIDATION.md` | 312 | Doc | "The implementation (Rules N, M, R) does improve the local succession state" |
| 46 | `check.txt` | 102 | Doc | "Confirm that the target contains a sufficiently extensive uniformly degraded interior to exercise Rule N." |
| 47 | `check.txt` | 1771 | Doc | "… neighbour pressure gating (transitionZoneNeighbourPressure / Rule N) …" |
| 48 | `check.txt` | 3388 | Doc | "… 126 FRACTURED units … a uniform degraded interior to exercise Rule N." |

---

## 3. Owner-authorization evidence (what exists)

| Artifact | Line(s) | What it states | Contains an N/M/R specification? |
|---|---|---|---|
| `analysis/AWE_LIVE_VALIDATION/OWNER_AUTHORIZATION.md` | — | Authorizes the live validation campaign (Run 1): launching Minecraft, driving in-world actions. | **No** |
| `analysis/AWE_LIVE_VALIDATION/DEFECT_REPORT.md` | Addendum A (L397) | "correction applied (owner-approved)" | **No** (references approval, not the spec) |
| `analysis/AWE_LIVE_VALIDATION/DEFECT_REPORT.md` | Addendum C (L539–571) | transition-zone rule "owner authorized" | **No** |
| `analysis/AWE_LIVE_VALIDATION/FINAL_REPORT.md` | §4 (L77) | "Owner-approved corrections and their verification" | **No** |
| `analysis/AWE_LIVE_VALIDATION/PROVENANCE.md` | L8, 16, 36–38 | "Two owner-approved corrections, both uncommitted in the same working tree." | **No** |

Reported owner approval of Rules N/M/R therefore exists **by reference only**; no standalone
specification document was located.

---

## 4. Compliance with the §4 directives

| §4 directive | Compliance |
|---|---|
| 1. Record the missing specification as an evidence gap | **Done** — §1 above and cross-referenced rows 22–23. |
| 2. Produce a source-to-reported-approval traceability table using only verifiable records | **Done** — §2 (48 records) and §3. |
| 3. Do not claim independent verification against the original approval | **Done** — no such claim is made anywhere in this package. |
| 4. Do not reinterpret or modify Rules N/M/R | **Done** — rules were read from source/comments/tests only; nothing was reinterpreted or changed. |
| 5. Continue only if the instrumentation patch can be strictly isolated from those semantics | **Done** — see §5. |

---

## 5. Isolation of the instrumentation from Rules N/M/R semantics

The §4 precondition for continuing is satisfied: the instrumentation is strictly isolated from the
N/M/R decision semantics.

- `src/main/java/com/utdmod/ecology/SuccessionModel.java` — the file that owns Rule N (the
  spread-only transition-zone gate) and the recovery-progress reset — is **not modified** by this
  task. It is absent from the changed-input set in
  `S3B_INSTRUMENTATION_BUILD_PROVENANCE.md` §3.
- The instrumentation **observes** the values the rules consume
  (`own_severity`, `neighbour_mean_severity`, `neighbour_pressure_before_gate`,
  `neighbour_pressure_after_gate`, `fresh_disturbance_consumed`, `decaying_memory`,
  `active_disturbance`) but never participates in a gate, a comparison, a routing decision or a
  reset (see `S3B_INSTRUMENTATION_DESIGN.md` §1, §4.1).
- No proposed instrumentation point required changing a semantic method's decision logic; no §11
  stop condition was triggered.

---

## 6. Verdict

The authoritative Rules N/M/R specification is **ABSENT** and is recorded here as an **evidence
gap** per §4. A 48-record source-to-reported-approval traceability table is provided using only
verifiable records. No claim of independent verification against an original approval is made. The
instrumentation patch is strictly isolated from the N/M/R semantics, so the task was correctly
continued under §4 item 5.
