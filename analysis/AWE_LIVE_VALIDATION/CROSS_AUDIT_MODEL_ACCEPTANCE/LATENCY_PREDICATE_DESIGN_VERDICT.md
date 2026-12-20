# LATENCY_PREDICATE_DESIGN_VERDICT

**Question:** what is the status and design verdict on
`SuccessionModel.recoveryQualified()` / recovery-latency gate?  
**Owner decision:** **B** (retire/cleanup vs wire) in `OWNER_DECISION_REGISTER.md`.  
**No production code was changed.**

---

## 1. Source and history facts

**SOURCE FACT.** In `SuccessionModel.java`:

- `RECOVERY_LATENCY_BASE_TICKS = 300L` (`:222`).
- `RECOVERY_LATENCY_TICKS_PER_PROGRESS = 250.0` (`:224`).
- `recoveryLatencyTicks(double degradationProgress)` (`:231-235`) returns
  `300 + round(sanitize(D)*250)`.
- `disturbanceFreeTicks(SuccessionState, long tick)` (`:238-243`) returns
  `max(0, tick - lastDisturbanceTick)`.
- `recoveryQualified(SuccessionState, long tick)` (`:250-255`) returns true if null/D<=0 or
  `disturbanceFreeTicks >= recoveryLatencyTicks(D)`.
- `update()` (`:408-425`) gates recovery only on `q = clamp(1 - H/H_Q, 0, 1)` and **never calls**
  `recoveryQualified`, `recoveryLatencyTicks` on state, or `disturbanceFreeTicks`.
- `lastDisturbanceTick` is set in `degrade()` (`:486`) and persisted in NBT
  (`SuccessionState.java:266,307`), but never read on the recovery path.

**CONFIRMED.** `git grep recoveryQualified -- src/main` has no call site; the only other reference
is a test comment. Commit history (`ADDENDUM_2026-12-16_LATENCY_INTENT_TRACE.md`) shows the
predicate was introduced already inert in commit `93ae4cc` (2026-12-05) and was never wired in
any committed tree. This is not a regression from a previously working feature.

**SOURCE FACT — tests/comments create false assurance.**

- `SuccessionModelTest.java` comments say a 1301-tick gap "satisfies the recovery latency gate"
  and compute values from `RECOVERY_LATENCY_*`, but assertions pass because the H gate happens to
  be open at that gap; they cannot distinguish wired from unwired latency.
- `LocalEcologyStateDisturbanceTickTest.java:9` comment says `lastDisturbanceTick` drives
  `recoveryQualified`; the test only checks field round-trip.
- Class comments near `SuccessionModel.java:191-219` describe latency as the correction that
  separates sustained from light disturbance, contradicting the active code path.

**DESIGN STATEMENT — documented intent.** The design archive explicitly records the predicate as
inert and recommends retiring it:

- `ECOLOGICAL_ARCHITECTURE_REDESIGN.md:73-74`: `recoveryQualified()` has zero production call
  sites; the recovery-latency patch is inert; not deployed as-is.
- `DESIGN_CLOSURE_CORRECTIONS.md:126,1594,1634`: CP-8 "retire the inert latency patch and fix
  stale docs"; item 1 recommends retire; item 14 says "Retire it; the q(H) gate replaces it."
- `ECOLOGICAL_DYNAMICS_DERIVATION.md:102,420`: q(H) replaces the inert patch; recovery begins
  when H falls below H_q, not after an artificial latency.
- `IMPLEMENTATION_AND_VALIDATION_PLAN.md:41,139-144`: defect entry certifying zero call sites;
  CP-8 says delete or fully wire.
- `FINAL_DESIGN_DECISIONS.md:488-491,1180,1193-1195,1219`: discusses retain vs retire; if
  retained, CP-6 (persistence fix) becomes mandatory.

**NO OWNER RATIFICATION FOUND.** No file in `OWNER_DECISION_RESOLUTION/` or
`OWNER_AUTHORIZATION.md` located in the reviewed material mentions CP-8/latency. Retirement is
therefore the documented **design recommendation**, not an owner-ratified production decision.

**SOURCE FACT — `recoveryQualified` is also not referenced by any production observer.** The
Transition telemetry enum is separate; no call path uses latency for branch selection.

---

## 2. What happens if the predicate is wired (diagnostic only)

These are **REPRODUCED** diagnostic counterfactuals (`CUR+LAT`, `PHY+LAT` in
`simulation/configs/configurations.tsv`), not recommendations for production. Wiring changes
behavior beyond recovery start: it blocks recovery between disturbance events, so it changes
degradation accumulation as well.

| Probe | CUR (unwired, production) | CUR+LAT (wired diagnostic) | PHY (unwired) | PHY+LAT (wired diagnostic) |
|---|---|---|---|---|
| Core 0.14/s, 600 s on/1800 quiet: tEarly (s) | 78.6 | 64.4 | 71.6 | 64.4 |
| Core tFractured (s) | 221.6 | 207.2 | 214.4 | 207.2 |
| Core H@stop | 0.5077 | 0.5077 | 0.7871 | 0.7871 |
| Core recovery onset (s) | 12.0 | 65.0 | 87.0 | 87.0 |
| Core tHealthy (s) | 17.0 | 70.0 | 92.0 | 92.0 |
| Onset threshold D1 (600 s) | 0.106743 | 0.059578 | 0.026834 | 0.026834 |
| Onset threshold D4 | 0.107023 | 0.059613 | 0.051667 | 0.051667 |
| Sustained 0.10/s, 3600 s final stage | HEALTHY | FRACTURED | FRACTURED | FRACTURED |
| Sustained 0.05/s, 3600 s final stage | HEALTHY | HEALTHY | FRACTURED | FRACTURED |
| D1 quiet start: recovery onset (s) | 0.2 | 27.6 | 0.2 | 27.6 |
| D4 quiet start: recovery onset (s) | 0.2 | 65.0 | 0.2 | 65.0 |
| HIGH_H quiet start onset (s) | 22.2 | 40.0 | 88.4 | 88.4 |
| Single 10-tree impulse recovery onset (s) | 25.2 | 29.8 | 100.8 | 100.8 |
| Intermittent 60/60 0.14/s maxD | 0.8516 | 1.1398 | 4.0 | 4.0 |

**Key observations (INFERENCE from reproduced results):**

1. **Latency wiring is not a pure recovery delay.** It lowers the onset threshold from ~0.1067
   to ~0.0596 trees/s for production `dt` because it suppresses recovery between events, so
   disturbance energy accumulates more. It makes sustained light cutting more damaging.
2. **It is masked under physical `dt`.** `PHY+LAT` onset thresholds equal `PHY` and equilibrium
   results mostly equal `PHY` because slower H decay already suppresses recovery at those rates;
   latency adds little once H stays above H_q.
3. **It delays recovery start after cessation** relative to production (e.g. core onset 65 s vs
   12 s; D1 quiet start 27.6 s vs 0.2 s), consistent with its documented intent.
4. **It does not restore a single unified model.** `CUR+LAT` and `PHY+LAT` differ at 0.10/s
   (CUR+LAT FRACTURED, PHY+LAT FRACTURED; one same) but differ elsewhere in timing; the two
   decisions (dt and latency) interact and must be made explicitly.

**Important correction to any "wiring latency fixes low-rate" claim:** it changes low-rate
accumulation, but it is a different model from the documented CP-8 q(H)-only model and from the
retired-patch design. It cannot be sold as a defect fix without an owner model decision. It also
would require a production persistence/contract review (`lastDisturbanceTick` lifecycle, tests,
comments), as the design archive notes (CP-6 mandatory if retained).

---

## 3. Verdict

| Statement | Classification |
|---|---|
| Predicate has zero production call sites | **CONFIRMED** |
| Predicate was never wired in committed history | **CONFIRMED** (repository history) |
| Original audit described latency as active primary recovery gate | **CONTRADICTED** (source/behavior) |
| Design archive recommends retiring predicate (CP-8) and uses q(H) | **DESIGN STATEMENT** |
| Owner ratified CP-8 retirement | **UNRESOLVED — no ratification record located** |
| Tests/comments falsely imply active latency | **CONFIRMED** |
| Wiring changes degradation and recovery | **REPRODUCED** (diagnostic) |
| Production should wire latency now | **NOT SUPPORTED / OWNER DECISION REQUIRED** |
| Production should delete dead predicate/docs now | **NOT PERFORMED — part of Decision B; no production changes in this audit** |

### Recommended framing for owner Decision B

- **Option B1 — Retire/cleanup (matches design archive recommendation):** remove or clearly
  mark the dead predicate and stale comments/tests; document q(H) as the sole recovery gate.
  This is a cleanup/consistency change, not a behavior change; it requires owner ratification
  because design records show no sign-off.
- **Option B2 — Wire latency:** treat latency as active model policy; implement state-tick
  persistence/lifecycle and update tests/acceptance; explicitly accept that low-rate behavior
  changes (more accumulation, delayed recovery). This is a model behavior change, not a defect
  fix.
- **Option B3 — Leave as-is temporarily:** retain dead code and stale docs but record them as
  known acceptance debt; no production change. Only acceptable if explicitly documented and
  bounded.

**Evidence required before any fix:** owner choice; if B1, test-suite/doc cleanup and verification
no behavioral change (full recurrence equivalence plus 1,659-test suite); if B2, persistence tests
for `lastDisturbanceTick` across unload/restart, lifecycle at first update, updated expectations
for low-rate and recovery timing, and a controlled live campaign. `PHY` latency wiring diagnostics
must not be cited as acceptance unless Decision A selects physical time.
