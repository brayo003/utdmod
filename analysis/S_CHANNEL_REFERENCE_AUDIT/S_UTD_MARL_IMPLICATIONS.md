# S_UTD_MARL_IMPLICATIONS.md

Implications of the S-channel findings for the existing UTD-MARL research. The MARL
environment was **not** modified. The distinction between **S formation** and
**S-mediated cross-agent influence** is preserved throughout.

---

## Q1. Can the current substrate mathematically produce S?

**Yes.** UNIT-HARNESS Test B: under a sustained qualifying input (`external = 0.012/step`,
which keeps burst = 0.012 < 0.04), the Java production equations raised S from 0.5 to a
plateau of **0.623**. Neutral stability (Test A) and exact recenter (Test F) also pass.
The mechanism is *capable* of producing S; it is not mathematically inert.

## Q2. Can the existing Python MARL implementation produce S?

**Yes, in principle — but via a different operating point.** The Python env carries the same
S formula and gates, so it can build S when its gate fires. However, because Python's D (and
M, B) diverge from Java (D up to ≈3× larger), the env reaches the S-relevant regime under
different inputs. **It cannot be used as evidence that the *production\* substrate forms S.**
(Parity report §3.)

## Q3. Does the six-action environment provide inputs capable of satisfying the documented S conditions?

**Not demonstrated.** The S stability window requires `A ≥ 0.08` held **continuously for
120 s** while `burst < 0.04`. A single discrete break contributes an impulse ≥ 0.042, which
sits **above** the 0.04 burst threshold. In UNIT-HARNESS Test C an alternating regime never
advanced the stability timer beyond 8.5 s. Whether some *bounded* action schedule could hold
`A ≥ 0.08` with `burst < 0.04` continuously is **UNRESOLVED** (the harness shows a *smooth*
≈0.012/step input would qualify, but a smooth input is not obviously producible by discrete
break/harvest actions).

## Q4. Does the existing telemetry show that ordinary environmental activity satisfied those conditions?

**No.** LIVE OBSERVED: over 7862 recorded samples the four-condition conjunction held
**0.00 %** of the time; `stability_timer_seconds` was 0 in every sample; S never exceeded
neutral and was driven *below* neutral (to 0.0) by burst-rate damage.

## Q5. Is the failure mathematical, environmental, implementation-related, or unresolved?

**Predominantly environmental (Category 3)**, with a **qualification-restriction
contribution (Category 2)** and a residual **evidence-insufficiency caveat (Category 5)**.
**Not** mathematical (Category 1) and **not** a Java implementation defect (Category 4). See
`S_FAILURE_ANALYSIS.md`.

## Q6. Does S formation have demonstrated consequences for other agents?

**No, not demonstrated for cross-agent influence.** The only mechanism by which S affects
anything is its feedback into A (`effectiveExternal = external·(1 − 0.6·S)`), which is
*local* to the same unit. No existing experiment isolates an S-mediated effect on a
*neighbouring* agent. The recorded S never rose above neutral, so there was no active S
feedback to observe. **S-mediated cross-agent influence is NOT VERIFIED.**

## Q7. Which claims about cross-agent influence remain supported by existing experiments?

Only claims that **do not depend on S**:
- Advection/diffusion coupling of A/M through the spatial transport term (independent of S).
- The AWE-3 endogenous-coupling path is present but **disabled by default**.

Claims that **require S as an intermediary** (e.g. "durable structural resistance propagates
and buffers neighbouring agents") remain **UNSUPPORTED** by existing evidence — they were
never exercised because S never formed.

---

## Critical separation (as required)

- A successful **S-formation** test (Q1, Test B) does **not** prove S produces useful
  **cross-agent effects** (Q6/Q7 remain unproven).
- The **failure to demonstrate cross-agent effects** does **not** prove S cannot form — Q1
  shows it can.

---

## Consequences for the MARL research programme

1. **Do not tune S toward the agents.** The audit explicitly forbids making S easier to form.
2. **Fix the reference first.** Before any MARL claim about S, the Python env's D/B heads and
   S neutral must be reconciled to Java (or the divergence documented as part of every result).
3. **Re-scope any "S-mediated cooperation" hypothesis.** Given Q3–Q7, such hypotheses are
   currently **unfalsifiable** with the existing environment and evidence.
4. **The prior "S unreachable" summary requires refinement, not contradiction:** under a
   *continuous sub-threshold* input S does form (Test B), but under *discrete gameplay* it
   does not. The blocker is the input regime, not the equation.

---

*End of S_UTD_MARL_IMPLICATIONS.md*
