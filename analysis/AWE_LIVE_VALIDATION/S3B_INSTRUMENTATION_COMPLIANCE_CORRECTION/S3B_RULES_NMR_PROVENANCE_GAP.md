# S3-B Instrumentation Compliance Correction — Rules N/M/R Provenance Gap

Spec §11 requires: *verify the reported gap against the repository and available evidence; do not
reconstruct, invent or retroactively approve the missing specification; do not change the
implementation of Rules N/M/R; report what source implementation exists, what evidence supports its
intended semantics, and which claims cannot be independently checked without the missing original
specification.*

Status: **AUTHORITATIVE RULES N/M/R SPECIFICATION NOT LOCATED — confirmed as an evidence gap.**
No independent verification against an original owner approval is claimed anywhere in this package.

---

## 1. Verification performed this session

| Check | Command / method | Result |
|---|---|---|
| Any file named like the spec | `find . -iname "*RECOVERY_SEMANTICS*" -o -iname "*SPEC*"` (excluding `build/`) | **No match** for a Rules N/M/R spec |
| Any reference to the spec filename | `grep -rln "S3B_RECOVERY_SEMANTICS_CORRECTION_SPEC" .` | **No match** |
| `demo/slim/completed/` | directory listing | contains architectural *guidance/proposal* documents, **not** the N/M/R spec |
| Prior gap record | `S3B_INSTRUMENTATION_IMPLEMENTATION/S3B_RULES_NMR_TRACEABILITY.md` | already records "AUTHORITATIVE SPECIFICATION NOT LOCATED", 48-record traceability table |
| Rules still uncommitted | working tree dirty; Rules N/M/R corrections remain uncommitted, as previously authorized | consistent with prior reports |

The gap reported by the earlier implementation package is **reproduced**: no standalone
owner-approved specification document describing Rules N/M/R exists in the repository. The rules
exist only as (a) source code + comments and (b) focused tests.

---

## 2. What source implementation currently exists (read-only inspection)

Rules N/M/R are implemented. Exact loci confirmed this session:

| Rule | Concern | Implementation locus (current tree) |
|---|---|---|
| **N** | Neighbour pressure is **spread-only**; suppressed in the uniformly-degraded / equal-severity interior so a uniform clearing is not self-sustaining. | [SuccessionModel.java](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/ecology/SuccessionModel.java#L276-L295) (gate, comment "spread-only rule (owner-approved S3-B semantics)"; "suppresses the neighbour term in exactly that equality case"); consumed at [RegionEcologyManager.java](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/ecology/RegionEcologyManager.java#L1522-L1524). |
| **M** | Only the **active (fresh)** disturbance drives the succession ladder; decaying local memory is retained for selection but excluded from the ladder. | [LocalEcologyState.java](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/ecology/LocalEcologyState.java#L22-L23) (`freshDisturbance` field L46, `freshDisturbance()` L100, `consumeFreshDisturbance()` L112-L114); consumed at [RegionEcologyManager.java](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/ecology/RegionEcologyManager.java#L1553-L1554) (`activeDisturbance = freshDisturbance + gatedPressure`). |
| **R** | Succession-action routing uses the unit's **authoritative local** succession state, not the blended effective stage. | [RegionEcologyManager.java](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/ecology/RegionEcologyManager.java#L1918-L1919) (doc) and [RegionEcologyManager.java](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/ecology/RegionEcologyManager.java#L1953-L1955) (`if (succession.isRecovering() || effectiveStage.isRecovery())` routing). |

Instrumentation **observes** the values these rules consume (`own_severity`,
`neighbour_mean_severity`, `neighbour_pressure_before_gate`, `neighbour_pressure_after_gate`,
`fresh_disturbance_consumed`, `decaying_memory`, `active_disturbance`) and never participates in a
gate, comparison, routing decision or reset.

---

## 3. What evidence supports the intended semantics (verifiable records only)

- **Source comments** that describe the intended rule behaviour and, for Rule N, explicitly name it
  the "owner-approved S3-B semantics" that "supersedes the earlier Addendum-C contrast rule"
  (SuccessionModel.java L277-L293).
- **Focused tests** that encode the intended behaviour:
  - [S3BRecoveryCorrectionTest.java](file:///home/lenovo/Git/new_world/src/test/java/com/utdmod/ecology/S3BRecoveryCorrectionTest.java) — 20 tests (Rule N spread-only term; Rule M fresh-only
    ladder; Rule R routing by local state).
  - [RegionEcologyVisualWiringTest.java](file:///home/lenovo/Git/new_world/src/test/java/com/utdmod/ecology/RegionEcologyVisualWiringTest.java) — 5 tests (Rule R router consults local stage index).
- **Prior audit artifacts** recording that the spec is absent and that the rules were read from
  source only: the earlier `S3B_RULES_NMR_TRACEABILITY.md` (48 records) and the S3-B diagnostic
  pre-flight/report.
- **Owner-authorization references** (`OWNER_AUTHORIZATION.md`, `DEFECT_REPORT.md` Addenda A/C,
  `FINAL_REPORT.md` §4, `PROVENANCE.md`) which reference an owner approval **by reference only** and
  do **not** contain a standalone N/M/R specification.

---

## 4. Claims that cannot be independently checked without the missing specification

1. **Intent fidelity.** That the implemented spread-only gate, the fresh-only ladder input and the
   local-state routing **match the owner's original written intent** — only that they match the
   comments and focused tests.
2. **The equality-case suppression.** That suppressing neighbour pressure in the *equal-severity*
   case (not just the strictly-healthier case) was part of the original approval, rather than a
   later interpretation. It is stated only in a source comment.
3. **Rule N × Rule M interaction.** Whether the owner intended Rule N's gated neighbour pressure to
   be able to synthesise an "active" (fresh) disturbance term that Rule M then treats as ladder
   input. This interaction is described in prior analysis but is not backed by a located spec.
4. **Numeric intent.** Any originally specified bounds/thresholds for the gate are unverifiable;
   the code is the sole source of the actual values.
5. **Scope of "owner-approved".** Which exact rule wording was approved, versus implemented
   opportunistically during the correction.

None of the above is reconstructed or asserted as fact in this package.

---

## 5. Compliance with §11 constraints

| §11 constraint | Compliance |
|---|---|
| Do not reconstruct, invent or retroactively approve the missing spec | **Met** — §1-§4 document only; no specification text is supplied. |
| Do not change the implementation of Rules N/M/R | **Met** — this correction is instrumentation-only. `SuccessionModel.java` (owner of the Rule N gate) is **not** in the changed-file set; Rules N/M/R source is unchanged. |
| Record the gap | **Met** — this document, plus reference to the earlier 48-record traceability table. |

---

## 6. Verdict

The authoritative Rules N/M/R specification remains **ABSENT**. The gap reported by the earlier
implementation package is **confirmed** against the repository. The implementation exists and is
observable; its fidelity to the original written approval **cannot be independently verified**. No
reconstruction, invention, re-approval or semantic change was performed. **Provenance gap stands.**
