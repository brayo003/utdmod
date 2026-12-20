# ADDENDUM — Succession timestep and latency observations (2026-12-16)

**Status**: Confirmed source observations. Impact **not yet quantified**. This addendum does not
rewrite or replace any original audit conclusion; it records two findings that the original audit
did not report and that bear on `ECOLOGICAL_REACHABILITY_REPORT.md` §5.

**Scope**: read-only inspection of `defect-correction-baseline` @ `316fbff`. No production code,
coefficients, or thresholds were changed.

---

## A-1 — The recovery-latency predicate is inert in production

**Confirmed source observation.**

- `SuccessionModel.recoveryQualified()` (`SuccessionModel.java:250`), `recoveryLatencyTicks()`
  (`:231-235`) and `disturbanceFreeTicks()` (`:238-243`) are defined.
- There are **zero call sites** in `src/main`. The only non-definition reference in the repository
  is a comment in `src/test/java/com/utdmod/ecology/LocalEcologyStateDisturbanceTickTest.java:9`.
- The recovery branch in `SuccessionModel.update()` (`:408-425`) gates recovery only on
  `q = clamp(1 - H/H_q, 0, 1)`. `lastDisturbanceTick` is written by `degrade()` (`:486`) and
  persisted (`SuccessionState.java:266,307`), but is never read on the recovery path.

**Design provenance.** This is not an unexplained omission. The design archive already records the
patch as inert and recommends retiring it:

- `analysis/AWE_LIVE_VALIDATION/ECOLOGICAL_REDESIGN_2026-12/ECOLOGICAL_ARCHITECTURE_REDESIGN.md:73-74`
  — "`recoveryQualified()` ... has **zero** production call sites; the recovery-latency patch is
  inert. It is not deployed as-is."
- `DESIGN_CLOSURE_CORRECTIONS.md:126,1594,1634` — recommends CP-8 (retire the inert latency patch);
  "the `q(H)` gate replaces it."
- `ECOLOGICAL_DYNAMICS_DERIVATION.md:102,420` — recovery begins when H falls below H_q, within the
  `q(H)` design, "not after an artificial latency".

**Consequence for the audit.** `ECOLOGICAL_REACHABILITY_REPORT.md` §5 describes the latency gate as
"the primary mechanism separating sustained and light disturbance". Production does not execute that
gate. This is a correction to the audit's model description, not evidence of a new production
regression. Whether the H-only gate is sufficient is the open reachability question.

**Impact**: unquantified pending the deterministic simulation.

---

## A-2 — The timestep expression has two possible interpretations

**Confirmed source observation.**

- `NOMINAL_DT = 0.8` (`SuccessionModel.java:320`).
- `dt = NOMINAL_DT` and, when `dtTicks > 0`, `dt = NOMINAL_DT * (dtTicks / 4.0)`
  (`SuccessionModel.java:368-377`).
- At Minecraft's 20 TPS, 4 ticks = 0.2 s. The expression therefore maps 1 tick to 0.2 s, i.e. it
  assumes 5 TPS, four times the physical rate.
- The region ladder is round-robin: one region per `REGION_STEP = 4` ticks
  (`RegionEcologyManager.java:49,1667-1673`), so a given region is revisited every `4 × regionCount`
  ticks. Both the physical interval and the computed `dt` scale with that count, so the 4:1
  relationship is preserved.

**Why 0.2 s is not established as the intended correction.** The design archive defines the local
step as `dt = 0.8 s` (design; observed mean `0.7925 s`) — see
`FINAL_DESIGN_DECISIONS.md:775-780`. There are therefore two distinct readings:

1. **Elapsed-physical-time reading**: `NOMINAL_DT` is meant to be seconds of real elapsed time. Then
   4 ticks must be 0.2 s, and the current expression over-decays H by 4×. The observed `0.7925 s`
   would correspond to ~16 ticks (≈4 regions), for which the expression computes `3.2 s`, not
   `0.8 s`.
2. **Scaled-model-step reading**: `0.8 s` is a deliberate model timestep per region step,
   independent of wall-clock ticks. Then the current value is intended, and changing it to 0.2 s
   would be a model change, not a defect correction.

The deterministic simulation must expose the consequences of both readings before either is chosen.

**Impact**: unquantified pending the simulation.

---

*See `ADDENDUM_2026-12-16_SIMULATION_RESULTS.md` for the quantification once produced.*
