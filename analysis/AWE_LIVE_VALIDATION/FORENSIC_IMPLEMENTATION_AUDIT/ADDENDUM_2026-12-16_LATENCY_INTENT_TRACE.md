# ADDENDUM — Recovery-latency predicate intent trace (2026-12-16)

**Question**: `SuccessionModel.recoveryQualified()` has zero production call sites. Was the predicate
ever wired, and was its removal/retirement intentional?

**Answer**: It was **never wired in any committed tree**. It was introduced already-inert in commit
`93ae4cc`, and the design archive explicitly recommends retiring it (CP-8) because the `q(H)` gate
is the intended replacement. No owner-ratification record for that retirement was found in the
audit files reviewed. The repository still contains the dead predicate and tests/comments that
describe it as active.

Source inspected at `defect-correction-baseline` @ `316fbff`.

---

## 1. Commit history

| Evidence | Result |
|---|---|
| `git log --all --oneline -S recoveryQualified -- src` | One commit: `93ae4cc` (2026-12-05) |
| `git log --all --oneline -S RECOVERY_LATENCY_BASE_TICKS -- src` | One commit: `93ae4cc` |
| `git log --all --oneline -S recoveryLatencyTicks -- src` | One commit: `93ae4cc` |
| `git grep recoveryQualified 93ae4cc^ -- src` | Absent in parent |
| `git grep recoveryQualified 93ae4cc -- src` | Only the definition (`SuccessionModel.java:250`) and a test comment |
| `git grep recoveryQualified HEAD -- src` | Same two hits; no call site |

The predicate was not removed after being used. It arrived in the same commit that added the
`q(H)` recurrence and was never invoked by `update()` in any commit. `lastDisturbanceTick` is
written by `degrade()` (`SuccessionModel.java:486`) and persisted, but no production path reads it.

## 2. Design-archive record

| Document | Statement |
|---|---|
| `ECOLOGICAL_ARCHITECTURE_REDESIGN.md:73-74` | "`recoveryQualified()` ... has **zero** production call sites; the recovery-latency patch is inert. It is not deployed as-is." |
| `DESIGN_CLOSURE_CORRECTIONS.md:126` | Recovery-latency patch: "zero production call sites". |
| `DESIGN_CLOSURE_CORRECTIONS.md:1594` | Item 1: "**CP-8 retire the inert latency patch and fix stale docs**". |
| `DESIGN_CLOSURE_CORRECTIONS.md:1634` | Item 14 Latency patch: "Retire it (CP-8) or wire it and fix persistence (CP-6)" → recommendation: "Retire it; the `q(H)` gate replaces it." |
| `ECOLOGICAL_DYNAMICS_DERIVATION.md:102,420` | The `q(H)` gate replaces the inert patch; recovery begins when H falls below H_q "not after an artificial latency". |
| `IMPLEMENTATION_AND_VALIDATION_PLAN.md:41,139-144` | Defect entry: `recoveryQualified()` zero call sites; CP-8 correction: "Delete or fully wire the latency patch". |
| `FINAL_DESIGN_DECISIONS.md:488-491,1180,1193-1195,1219` | Discusses retaining vs retiring (O-10, CP-8); "If the owner instead retains the latency patch, CP-6 becomes mandatory." |

**Ratification status**: `FINAL_DESIGN_DECISIONS.md:1197` says not to start the production build
until the owner ratifies the §7 decisions. No file in `OWNER_DECISION_RESOLUTION/` or
`OWNER_AUTHORIZATION.md` mentions latency or CP-8. So retirement is the documented design
recommendation, but no explicit owner sign-off on it was located in the audit material reviewed.

## 3. Tests

- No test calls `SuccessionModel.recoveryQualified()`. The only references in `src/test` are comments:
  - `LocalEcologyStateDisturbanceTickTest.java:9` — says `lastDisturbanceTick` "drives
    `recoveryQualified`"; the test only checks `copy()`/`fromNbt()` round-trip the field.
  - `SuccessionModelTest.java:215-219,412-416` — comments say a `tick=1301` gap "satisfies the
    recovery latency gate" and compute the gate from `RECOVERY_LATENCY_*`.
- Those `SuccessionModelTest` assertions pass because `update()` only checks `q(H)`. At a 1300-tick
  gap the H gate is already open, so the tests cannot distinguish wired from unwired latency. They
  give false assurance that the latency gate is enforced.

## 4. Related convention exposed by the tests

`SuccessionModelTest.java:212-219,228` treats **4 ticks as 0.8 s** ("one full region step (0.8 s)
per call", `step += 4`). At Minecraft's 20 TPS, 4 ticks is 0.2 s. This is the same 5 TPS assumption
as `NOMINAL_DT = 0.8` with `dt = NOMINAL_DT * (dtTicks / 4)`. It is direct evidence that the
test/design convention conflates 4 ticks with 0.8 s; see `ADDENDUM_2026-12-16_SUCCESSION_FINDINGS.md`
§A-2.

## 5. Conclusion

- **Confirmed**: the predicate is dead code in every commit; it was never a regression from a
  previously working gate.
- **Documented intent**: retire it (CP-8) and rely on `q(H)`. The H gate is the intended recovery
  gate, and the simulation shows it is the one production executes.
- **Not established**: explicit owner ratification of CP-8, and physical removal from the tree.
- **Consequence**: wiring the predicate in would change the model (see simulation §8-§10: it blocks
  between-event recovery at low rates and delays post-cut recovery to ~65 s at 0.14/s). It must not
  be wired as a "defect fix" without the owner's model decision.
