# S_REFERENCE_AUDIT_FINAL_REPORT.md

**UTD-MARL — S-Channel Reference Specification, Controlled Testing and Implementation Parity Audit**
Audit location: `analysis/S_CHANNEL_REFERENCE_AUDIT/` · All work read-only · No Minecraft launch ·
No production equation/coefficient/threshold changed · No telemetry regenerated · No Git mutation.

Companion artefacts:
`S_REFERENCE_SPECIFICATION.md` · `S_REFERENCE_EQUATIONS.md` · `S_FAILURE_ANALYSIS.md` ·
`JAVA_PYTHON_PARITY_REPORT.md` · `S_UTD_MARL_IMPLICATIONS.md` · harness `harness/S_REFERENCE_TESTS.py` ·
results `results/S_REFERENCE_RESULTS.json`, `results/S_REFERENCE_SUMMARY.md`, `results/trajectories/*.csv`.

---

## 1. Executive conclusion

**S is mathematically capable of forming, but it did not form in the campaign because the
required qualification regime never occurred in ordinary gameplay.**

- A faithful offline harness built from the frozen production equations raises **S from 0.5 to
  0.623** under a sustained qualifying input (Test B). The mechanism is not inert.
- In **7862** archived telemetry samples, the four-condition stability predicate held
  **0.00 %** of the time; `stability_timer_seconds` was **0** in every sample; S never rose
  above neutral and was driven *below* neutral (to 0.0) by burst-rate damage.
- Root cause: **Category 3 (environmental accessibility)**, with a **Category 2
  (qualification-restriction)** contribution and a **Category 5 (evidence)** caveat.
  **No Category 1 or Category 4 defect in Java.**
- The Python MARL environment is **not numerically equivalent** to Java (D up to ≈3× larger;
  S init 0.0 vs 0.5; memory threshold 0.02 vs 0.012), so MARL S-behaviour is not transferable
  to production.

## 2. Reconstructed theoretical specification (A)

S = the substrate's **structural resistance**: a slow, organisation-gated integrity that
builds only while the field is organised and calm, is **damaged** by bursty input, and
**attenuates** external forcing of A. Neutral = 0.5 (Java). Full statement in
`S_REFERENCE_SPECIFICATION.md`. Three categories (theory / implementation / empirical) were
kept separate; two contradictions were recorded, not resolved:

1. neutral-state disagreement across implementations (0.5 vs 0.0);
2. theory narrative ("grows over sessions after M and D established") vs implementation
   (requires a **continuous** 120 s stability window) — the **central ambiguity**.

## 3. Source and parameter provenance

- Authoritative S equations: `FieldDerivative.java` lines 241–256; gates/timers/ordering:
  `SubstrateState.java` lines 262–358; constants: `ParameterSet.java`.
- Every S constant is **implementation-defined** — **no derivation document was found**
  (§11 of the spec is marked **[INCOMPLETE]** for S-threshold provenance).
- Deprecated `sDecayRate / sGrowthTimescale / sDamageTimescale / sDamageThreshold` remain in
  `ParameterSet.java` but are **unused** in current Java dS (the legacy Python still used them).
- Running-JAR provenance is **incomplete**: `git_commit=a63713ef`, `git_dirty=true`,
  `class_fingerprint_comparison=COMPARISON_NOT_POSSIBLE`, `provenance_complete=false`
  (jar `c62004a8…`, build `20261204_142751`).

## 4. Controlled test results (harness, original equations)

| Test | Scenario | Result | Verdict |
|------|----------|--------|---------|
| A | Neutral, no input, 2000 steps | S = 0.5 exactly, max dev 0.0 | **PASS** (neutral-stable) |
| B | Sustained qualifying input `ext=0.012/step`, 9000 steps | first `stable` @ tick 2787; gate>0 @ 3267; S>0.5 @ 3269; **S_max 0.6228**; burst 0.012 | **S FORMED** |
| C | Intermittent `[0.05×100, 0.0×100]×40` | 77 timer resets; max `stab_timer` 8.5 s; gate 0; S never >0.5 | **S INERT** |
| D | Excessive burst `ext=0.25` | burst 0.25; `stable` 0 %; build 0; S driven to 0 | **SUPPRESSED BY BURST** |
| E | Warm 0.05 → inactivity | warm drove S to 0.0; in cool S rose only to 0.0335 | M/D alone don't build; transient only |
| F | Recovery from S=1, no input | gap closed exponentially, matches 1.16e-5/step | **PASS** |
| G | Telemetry reconstruction | see §5 | conjunction 0.00 % |
| H | Boundaries | A ≥ 0.08 inclusive; M ≥ 0.03, D ≥ 0.05 inclusive; burst < 0.04 **strict**; ramp 0 until 120 s then linear to 300 s | no discontinuity / no unreachable branch |

Machine-readable: `results/S_REFERENCE_RESULTS.json`.

## 5. Existing telemetry reconstruction (Test G, read-only)

- 9 archived runs; only **2** carry `substrate_snapshot` data plus one 4-sample idle tail;
  the other 6 registered no diagnostic chunks (**missing evidence, recorded not zeroed**).
- Sustained-mining run: `A_max 0.706`, `A_mean 0.063`, `M_max 0.570`, `D_max 0.247`,
  `burst_max 0.183`, `ext_max 0.812`, **`stab_timer_max 0.0`**, **S ∈ [0.0, 0.5]**.
- Conjunction coincidence **0.00 %**; per-condition: A≥0.08 21.9 %, M≥0.03 74.5 %,
  D≥0.05 18.0 %, burst<0.04 83.6 %.
- Idle tail: A≈0, M≈0.51, D≈0.32, **S 0.039–0.067** (below neutral, slowly recovering).
- **Missing from telemetry:** per-step discrete impulse; transient coherence/stability gates.

## 6. Identified failure mechanism

S builds only if `(0.08 ≤ A ≤ 1.0) ∧ (M ≥ 0.03) ∧ (D ≥ 0.05) ∧ (burstEwma < 0.04)` holds
**continuously for 120 s**. Ordinary discrete mining breaks this three ways: (i) A is
transient and decays in seconds; (ii) dense mining raises A and burst together, and the burst
threshold (0.04) is below the single-break impulse (0.042); (iii) D lags A. The recorded zero
timer is therefore **expected behaviour**, and does **not** prove S cannot form.

## 7. Java–Python parity results

- S *formula, gates, ramps, burst EWMA, recenter*: **Equivalent**.
- Inputs to the gate (**M, D, B**) and S **neutral state**: **Behaviourally different**
  (D Java 0.89 vs Python 2.63; M 1.71 vs 1.89; B 0.79 vs 1.12; S init 0.5 vs 0.0;
  memory threshold 0.012 vs 0.02).
- Apparent S bit-parity in the controlled run is an artefact of an **inactive gate**.
- Verdict: **behaviourally different as a system**, though the S equations themselves match.
  Full inventory in `JAVA_PYTHON_PARITY_REPORT.md`.

## 8. UTD-MARL implications

Q1 S can form (yes). Q2 Python env can form S but at a divergent operating point. Q3 the
six-action env has **not been shown** to provide qualifying input. Q4 telemetry shows ordinary
activity did **not** satisfy the conditions. Q5 failure is **environmental** (dominated),
with a qualification-restriction contribution. Q6/Q7 S-mediated **cross-agent** influence is
**NOT VERIFIED** and remains unsupported. Detail in `S_UTD_MARL_IMPLICATIONS.md`.

## 9. Remaining uncertainties

1. Running-JAR constants cannot be proven bit-identical to the audited source (dirty tree,
   class-fingerprint comparison impossible).
2. The true per-step impulse train was not recorded → the conjunction break is inferred from
   gate conditions, not replayed step-by-step.
3. Whether *any* bounded discrete action schedule can hold A ≥ 0.08 with burst < 0.04
   continuously is **UNRESOLVED**.
4. No derivation exists for the S build/damage/threshold constants.
5. NBT persistence details of the timers were not re-verified (AWE-3/A16 anomaly unresolved).

## 10. Recommended next engineering decision

The evidence distinguishes the available options as follows:

| Option | Verdict |
|--------|---------|
| No correction required | **No** — the Python env diverges and the gate regime is unproducible in play |
| Java implementation correction required | **No** — no Category 4 defect found; S computes as specified |
| Python implementation correction required | **YES (parity classes)** — reconcile D/B heads, `memoryFormationThreshold`, S neutral; or formally document the divergence in every result |
| Both implementations require correction | **No** — Java needs none at the equation level |
| Mathematical model requires owner-level review | **YES** — the qualification-vs-narrative mismatch and the burst(0.04) < impulse(0.042) antagonism are design questions for the owner, **not** harness-fixable |
| Insufficient evidence to authorize any correction | **Partial** — per-step impulse and full provenance are missing, so a *threshold change* is **not** authorized on current evidence |

**Recommended composite decision:**

1. **Do NOT change any S equation or threshold** on current evidence.
2. **Owner-level review** of the S qualification design: the 120 s-continuous requirement and
   the burst threshold sitting below the minimum break impulse. This is a *study/decision*
   item, not an implementation fix.
3. **Python MARL correction (parity only):** align the env's D/B heads, memory threshold and S
   neutral with Java, or gate all MARL S-conclusions behind the documented divergence.
4. **Do not implement any of the above in this task** (per §1.4/§1.5 and §8).

> The central objective is met: an independently reproducible S reference now exists. We know
> what correct behaviour looks like before correcting either implementation.

---

*End of S_REFERENCE_AUDIT_FINAL_REPORT.md*
