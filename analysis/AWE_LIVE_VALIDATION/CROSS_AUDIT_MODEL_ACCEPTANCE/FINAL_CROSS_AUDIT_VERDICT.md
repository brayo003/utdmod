# FINAL_CROSS_AUDIT_VERDICT

**Audit date:** 2026-12-16/17  
**Audited baseline:** `defect-correction-baseline` @ `316fbffda474d90546cb9016e69de7b84278f557`  
**Production change status:** none. No source, equation, coefficient, threshold, config default,
deployed JAR, campaign world, or original audit report was modified; no commit/push was made.  
**Reproduction:** `simulation/run.sh` → `34792 update calls, 0 failures`; all tables in this
report are independently reproduced from `simulation/results/` and validation outputs.

---

## 1. Executive answer

The earlier forensic audit is **substantially correct on its core implementation findings**:

- the branch-diff orientation correction is correct;
- all forestry events carry weight `1.0` and `0.12` applies only to mining;
- `DisturbanceBus` is fully implemented, durable, and supports pre-region pending/replay;
- `DIRT_PATH` is protected, and the `DIRT`/`COARSE_DIRT` road-versus-ecology conflict is real and
  live-confirmed by S3-G.

It is **not correct as a complete succession-model acceptance verdict**. The most important
revision is that the recovery-latency predicate is **dead code with zero production call sites**,
was never wired in committed history, and cannot be described as the active primary recovery
mechanism. The audit's "everything else works as designed / only the actuator arbitration is a
real defect" position is therefore overstated: the timestep semantics are dimensionally ambiguous
and behaviorally decisive, and low-rate reachability depends on that ambiguity.

**Overall classification:** **SUPPORTED in substantial part; CONTRADICTED as a complete model
acceptance claim; OWNER DECISION REQUIRED for the remaining model/policy questions.**

---

## 2. Required answers

### 2.1 Is the earlier audit substantially correct?

**Yes for the implementation/provenance corrections listed above; no for the succession-model
characterization.** The earlier audit correctly identified the major external-analysis errors and
the actuator conflict. It incorrectly described the latency predicate as active and implied the
succession model was fully working as designed. The correct reconciliation is:

| Earlier conclusion | Status |
|---|---|
| Branch diff direction; 314 files ahead of `main` | **CONFIRMED** |
| Forestry weight `1.0`; mining `0.12` | **CONFIRMED** |
| `DisturbanceBus` implemented, pending/replay correct | **CONFIRMED** |
| `DIRT_PATH` protected; DIRT/COARSE_DIRT ping-pong | **CONFIRMED** (source + S3-G live evidence) |
| Recovery latency is active and primary separator | **CONTRADICTED** (dead code, never wired) |
| Succession model is internally fine / only live-validation gap | **REQUIRES REVISION** (timestep and latency semantics open; low-rate boundary needs owner decision) |
| Campaign JARs all pre-date current HEAD | **SUPPORTED for initial Run 1; CONTRADICTED as blanket claim** (December 5 continuation batch used `c62004a8…7605`) |
| Weather thresholds not defective; S3-F workload insufficient | **SUPPORTED** for S3-F; weather transition causality **UNRESOLVED / NOT TESTED** |
| Mob conditioning is configuration, not missing code | **CONFIRMED source / NOT TESTED live** (disabled in deployed config) |
| Actuator arbitration needs owner policy | **OWNER DECISION REQUIRED** |

### 2.2 Which conclusions remain valid and which require revision?

**Remain valid:** branch-diff direction, forestry/mining weight distinction, DisturbanceBus
implementation and durability, pre-region pending/replay, `DIRT_PATH` protection, the
DIRT/COARSE_DIRT conflict, S3-G FAIL, weather-threshold non-defect for S3-F, mob conditioning
disabled, and the need for an owner decision on actuator arbitration.

**Require revision or qualification:** the latency predicate description; the claim that
succession behavior "all works as designed"; the provenance generalisation from initial Run 1 to
all campaign evidence; the claim that only the actuator arbitration is a "real technical defect";
and any implication that the live campaign has already validated succession progression.

### 2.3 Is the model internally consistent?

**Recurrence arithmetic: yes.** The independent transcription matches the real
`SuccessionModel.update` bit-exact across 34,792 update calls and 0 failures, including all
branches, clamping, hysteresis, NBT round-trip, completion paths, dt edge cases, and non-finite
input cases. `DEGRADE=16738`, `RECOVER=2244`, `HOLD=15806`, `MATURE=3`, `NULL_STATE=1` exercised.
The recurrence, `q(H)` gate, degradation/recovery updates, stage ladders, and D-authoritative
completion are internally consistent with their source constants.

**Model semantics: no, not fully.**
1. `dt = 0.8 * dtTicks/4` yields `0.2 * dtTicks`, exactly **4× physical elapsed time**
   (`dtTicks/20`) at 20 TPS. The design archive, tests, and comments treat 4 ticks as 0.8 s,
   while physical 4 ticks is 0.2 s. This is not adequately specified.
2. The recovery-latency predicate is present but dead; comments/tests imply it is active. That is
   an internal documentation/code-state inconsistency.
3. `SuccessionModel.java:426-429` is unreachable (condition is the exact complement of the
   preceding `else if`); minor but real.
4. Non-finite/negative disturbance inputs have observable but unintended-looking sanitisation
   behavior (e.g. `NaN` resets H to 0; `+Inf` raises H to `a` without degradation; negative
   disturbance lowers H without degradation). The recurrence reproduces this exactly; whether it
   is acceptable is unresolved.
5. Low-rate outcomes are not a single fixed model behavior independent of the above choices.

### 2.4 Is the timestep adequately specified?

**No — CONTRADICTED.** The formula is dimensionally inconsistent with physical time at 20 TPS and
admits two competing interpretations:

- **elapsed-physical-time**: `dt` should be `dtTicks/20`; current formula is 4× too large; this
  would make physical-time (`PHY`) behavior the reference;
- **scaled-model-step**: the current `0.8` model step is intended; then the 4× physical
  discrepancy must be explicitly documented and reconciled with the design archive's observed
  mean `0.7925 s` and test convention.

`0.2 s` is **not established** as the intended correction. At cadence 16 ticks (0.8 s physical),
production computes `3.2 s`; at cadence 4 ticks it computes `0.8 s` for `0.2 s` physical. The
behavioral differences are decisive (D1 threshold 0.106743 vs 0.026834 trees/s; sustained 0.10/s
HEALTHY vs FRACTURED; recovery onset 12 s vs 87 s), so this is not cosmetic. **Decision A is
required.**

### 2.5 Does low-rate behavior match intent?

**UNRESOLVED — OWNER DECISION REQUIRED (Decisions A and C).**

- Current production (`CUR`): at 0.10 trees/s, 600 s on/1800 quiet, never reaches
  `EARLY_DISTURBANCE`; `maxD = 0.1167`. Sustained 3600 s at 0.05/0.10 stays HEALTHY. At 0.14 it
  reaches FRACTURED at 221.6 s and recovers to HEALTHY in 17 s.
- Physical `dt` (`PHY`): sustained 0.05/0.10/0.14/0.50 all become FRACTURED; D1–D4 thresholds are
  `0.026834 / 0.031667 / 0.041667 / 0.051667` trees/s.
- Diagnostic latency wiring (`CUR+LAT`): thresholds ~0.0596; 0.10 sustained becomes FRACTURED;
  0.05 stays HEALTHY. This is a model change, not a pure recovery delay.
- Starting state and event spacing matter: `HIGH_H` delays CUR onset to 22.2 s; 60/60 intermittent
  at 0.14 is HEALTHY in CUR but FRACTURED in PHY; 84 trees concentrated in bursts are capped by
  `MAX_PER_STEP=2.0` and can produce lower peak D than dispersed input.

The numerical evidence is **CONFIRMED / REPRODUCED**, but whether the current low-rate blind spot
is intended selective-logging absorption or a defect cannot be resolved without owner selection of
the timestep/latency baseline and an acceptance statement. The campaign has **no controlled
low-rate succession run**, so live intent is **NOT TESTED**.

### 2.6 Which decisions require owner approval?

Exactly four, recorded in `OWNER_DECISION_REGISTER.md`:

- **Decision A — succession timestep semantics** (elapsed-physical-time vs scaled model step vs
  explicit alternative). **OWNER DECISION REQUIRED.**
- **Decision B — latency predicate** (retire/cleanup per design recommendation vs wire as model
  policy vs retain as documented debt). **OWNER DECISION REQUIRED.**
- **Decision C — low-rate disturbance acceptance** (accept current behavior under chosen A/B,
  require a model change, or gather further evidence first). **OWNER DECISION REQUIRED.**
- **Decision D — actuator arbitration policy** for DIRT/COARSE_DIRT (durable-wear claim,
  time-based handoff, suppress road wear during ecology recovery, or another explicit policy).
  **OWNER DECISION REQUIRED.**

### 2.7 Exact remaining defects

1. **Timestep dimensional inconsistency/ambiguity (confirmed).** `dt = 0.8*(dtTicks/4)` is 4×
   physical elapsed at 20 TPS; design/tests/comments assume 4 ticks = 0.8 s. No documented
   resolution. This affects H decay, recovery timing, low-rate reachability, and equilibrium.
2. **Dead latency predicate and stale documentation/tests (confirmed).** `recoveryQualified`,
   `recoveryLatencyTicks`, `disturbanceFreeTicks` have zero production call sites; never wired;
   design archive recommends CP-8 retire; no owner ratification found; comments/tests falsely
   imply active latency. `lastDisturbanceTick` is persisted but unread on recovery.
3. **Low-rate reachability blind spot (reproduced; classification owner-dependent).** Current
   production does not reach EARLY at ≤0.10 trees/s in the tested protocol and stays HEALTHY at
   0.05/0.10 sustained for 3600 s; physical-time/latency-wired variants accumulate. Whether this
   is a defect is **OWNER DECISION REQUIRED** under A/C.
4. **Actuator arbitration gap (confirmed live).** `DIRT_PATH` is protected, but `DIRT` and
   `COARSE_DIRT` are not arbitrated between ecological restoration and road wear. S3-G: 40
   positions toggled by both systems, max 9 flips; campaign FAIL. **OWNER DECISION D.**
5. **Unreachable branch (confirmed, minor).** `SuccessionModel.java:426-429` can never execute;
   cleanup candidate, not a behavior defect.
6. **Non-finite/negative input semantics (confirmed behavior; unresolved policy).** `NaN`
   disturbance resets H to 0 and applies no degradation; `+Inf` raises H; negative disturbance
   lowers H without degradation; non-finite support sanitizes to 0/HOLD. Robustness semantics need
   an explicit policy if external callers can produce these values.
7. **Provenance/documentation mixed record (confirmed).** Initial Run 1 used older JAR hashes
   (`ac118d7e…`, `545616…`); December 5 continuation used `c62004a8…7605`. The audit report's
   blanket "campaign JARs pre-date HEAD" must be qualified. No historical tree was mutated.
8. **Unvalidated live/campaign surfaces (not code defects by themselves).** Weather transition
   causality is unresolved (S3-K world already raining; zero transitions/effect not isolable;
   per-chunk weather actuator skipped), mob conditioning is not live-tested (config disabled),
   and succession has no controlled live rate protocol. Campaign statuses remain unchanged
   (FAIL S3-B/S3-C/S3-G; PARTIAL S3-H/S3-J/S4-A/S4-B/S4-F/S4-G; INCONCLUSIVE S3-F/S4-D; BLOCKED
   S3-K/S5-E/S5-F/S5-G; NOT EXERCISED S3-L/S4-E/S6-A/B/C/D).

### 2.8 Evidence required before any production fix

No production fix is authorized by this audit. Before any fix:

1. **Owner decisions A–D recorded**, with explicit selection and rationale; unresolved items must
   not be silently changed in code.
2. **For Decision A:** chosen `dt` semantics, mapping from ticks/cadence to model seconds,
   updating of comments/tests/design records, cadence 4/8/16/64 acceptance expectations, and
   impact review of any behavior/calibration change. If A1/A3 changes behavior, recalibration
   requires separate approval; this audit did not tune.
3. **For Decision B:** if retire, proof of no behavioral change plus full test-suite and
   doc/test cleanup; if wire, `lastDisturbanceTick` lifecycle/persistence tests across
   unload/reload/restart, first-update behavior, updated low-rate/recovery acceptance, and a
   controlled live campaign. Do not wire latency as an unreviewed "fix".
4. **For Decision C:** fixed acceptance protocol (rates including ≤0.05/0.10/0.14; duration;
   cadence; support; starting states) established before measurement; independent simulator and
   full 1,659-test suite re-run; controlled live succession evidence.
5. **For Decision D:** selected policy and thresholds; position→`SpatialTrafficLedger` cell
   mapping contract; deterministic headless S3-G replay covering DIRT/COARSE_DIRT/GRASS_BLOCK/
   DIRT_PATH and both orders; live 5000-tick S3-G replay proving no toggling while structure
   safety/no-exception pass; full regression suite and performance check.
6. **Provenance prerequisite:** record the exact JAR/source baseline used for any fix and
   post-fix campaign, and do not reuse the initial Run 1 hash claim as if it covered the December 5
   continuation batch.
7. **Change-control prerequisite:** no JAR replacement or campaign-world mutation until the above
   evidence is accepted; preserve original audit reports and campaign artifacts untouched.

---

## 3. Evidence map

| Claim area | Primary evidence |
|---|---|
| Baseline/provenance | `SOURCE_BASELINE_AND_PROVENANCE.md`; `git` state; JAR hashes; Run 1 and Dec 5 provenance files |
| Prior report reconciliation | `FORENSIC_AUDIT_RECONCILIATION.md`; original audit reports/addenda |
| Recurrence and validation | `SUCCESSION_MODEL_ACCEPTANCE_REVIEW.md`; `simulation/validation/VALIDATION_REPORT.md` (34,792 calls, 0 failures) |
| Timestep and cadence | `TIMESTEP_DIMENSIONAL_ANALYSIS.md`; `simulation/results/SUMMARY.md` §5; raw `run_results.csv` |
| Low-rate thresholds/equilibria | `LOW_RATE_DISTURBANCE_REPRODUCTION.md`; `onset_thresholds.csv`; `run_results.csv` |
| Latency intent and wired counterfactuals | `LATENCY_PREDICATE_DESIGN_VERDICT.md`; `ADDENDUM_2026-12-16_LATENCY_INTENT_TRACE.md`; `variant_self_checks.csv` |
| Actuator conflict | `ACTUATOR_ARBITRATION_REVIEW.md`; S3-G report/RAW; `TerrainMutationSafety.java` |
| Owner decisions | `OWNER_DECISION_REGISTER.md` |
| Reproduction | `simulation/REPRODUCE.md`, `simulation/run.sh`, `simulation/configs/`, `simulation/results/`, `simulation/validation/` |

---

## 4. Final verdict

**The implementation is real, committed, and internally reproducible; the earlier audit's core
source corrections are sound. The model's remaining acceptance status is not clean:** the timestep
is not adequately specified, the documented latency gate is dead code, low-rate behavior is
interpretation-dependent and lacks owner acceptance/live evidence, and the confirmed DIRT/
COARSE_DIRT actuator conflict remains open. These are not grounds for an immediate production
fix. They are grounds for owner decisions A–D, followed by the evidence and regression work
specified above.

No production changes were made. No original audit report was altered. No campaign status was
upgraded.
