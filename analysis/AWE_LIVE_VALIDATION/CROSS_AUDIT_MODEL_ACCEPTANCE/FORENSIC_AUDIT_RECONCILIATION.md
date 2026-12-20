# FORENSIC_AUDIT_RECONCILIATION

**Purpose:** reconcile the earlier `FORENSIC_IMPLEMENTATION_AUDIT` findings against a fresh
baseline check and independent source/simulation evidence.  
**Rule applied:** baseline verified first; prior reports preserved and not rewritten. Every
statement below is classified separately as **SOURCE FACT**, **TEST RESULT**, **LIVE EVIDENCE**,
**DESIGN STATEMENT**, or **INFERENCE**.

---

## 1. Reconciliation summary

| # | Prior audit position | Reconciliation | Classification | Basis |
|---|---|---|---|---|
| 1 | `defect-correction-baseline` is ahead of `main` by 314 source files; external "0 source changes" was reversed | Correct | **CONFIRMED** | `git diff --shortstat main...HEAD -- src` = 314 files, 51,939 insertions, 1,642 deletions |
| 2 | All forestry events carry weight `1.0`; `0.12` is `MINING`, not additional forestry | Correct | **CONFIRMED** | `DisturbanceInterpreter.java:47-52`; `FORESTRY(0,1.0)`, `MINING(1,0.12)`, `REFERENCE=6.0`, `MAX_PER_STEP=2.0` |
| 3 | `DisturbanceBus` is fully implemented, has durable pre-region pending delivery and replay; it was not missing | Correct | **CONFIRMED** | `DisturbanceBus.java`; `RegionEcologyManager.recordHistory/pump/replayPending` source read |
| 4 | `DIRT_PATH` is protected from ecological restoration; the real conflict zone is `DIRT`/`COARSE_DIRT` with no arbitration rule | Correct | **CONFIRMED** | `TerrainMutationSafety.java:97-113,141-143`; road/ecology mutation paths; S3-G campaign evidence |
| 5 | The recovery-latency predicate is "present and functional" and is the primary mechanism separating sustained from light disturbance | **Overstated/incorrect as production description.** The predicate exists but has zero production call sites and was never wired in committed history. Only source comments/tests describe it as active. | **CONTRADICTED** (as active mechanism); definition existence **CONFIRMED** | `SuccessionModel.java:231-255,408-425`; commit history (`93ae4cc` introduced it inert); `ADDENDUM_2026-12-16_LATENCY_INTENT_TRACE.md`; independent audit run |
| 6 | The model is "sophisticated" and its H recurrence / latency gating / D-authoritative completion "all work as designed"; lack of live succession validation is only a live-validation gap | **Partially valid, overstated.** The H recurrence, D-authoritative completion, clamping, hysteresis, and recovery ladder are implemented and internally reproducible. But the timestep is dimensionally ambiguous/mismatched with physical time, the latency predicate is dead code, and production exhibits a low-rate blind spot under the current `dt`. | **SUPPORTED in part / OWNER DECISION REQUIRED for model semantics** | `SuccessionModel.java:315-431,482-540`; `VALIDATION_REPORT.md`; simulation §2–§9 |
| 7 | Succession model is __not__ broken; external reachability failure is attributable to the forestry-weight error | **Qualified.** The external 0.12-weight calculation was wrong and 0.14 trees/s does saturate under production. However, low-rate reachability is materially sensitive to the two `dt` readings and to the dead latency gate. | **SUPPORTED for 0.14 core run / UNRESOLVED for design intent** | Simulation core and threshold bisection |
| 8 | Provenance: initial campaign JARs differ from current build | **Supported for Run 1; contradicted as a blanket statement for the continuation batch.** | **SUPPORTED (qualified)** | `PROVENANCE.md` vs `COMPREHENSIVE_CAMPAIGN_CONTINUATION/SOURCE_AND_ENVIRONMENT.md`; raw S3-H/S3-K evidence; runtime copies hash to `c62004a8…7605` |
| 9 | Weather thresholds are not defective; the S3-F conditions did not reach the evidence gate/stress threshold | **Supported for S3-F, with caveats carried from campaign evidence.** | **SUPPORTED** | S3-F region/chunk `stress=0`; weather report and source review |
| 10 | Weather validation gap remains because S3-K did not isolate a weather transition | **Supported.** | **UNRESOLVED / NOT TESTED as live causal validation** | S3-K: chunk `meanStress ~0.594`, `meanStability ~0.590`, decision `RAIN`, world already raining (`level.dat raining=1`); zero transitions/effect not isolable; per-chunk weather actuator hard-skipped |
| 11 | Mob conditioning is a configuration issue, not missing code | **Supported.** | **CONFIRMED source / NOT TESTED live** | Implementation/tests exist; deployed classpath sets `mob_conditioning_enabled=false`; campaign statuses unchanged |
| 12 | Actuator arbitration requires owner policy before implementation | **Confirmed.** | **OWNER DECISION REQUIRED** | S3-G live evidence (367 causal mutation records, 162 distinct positions, 40 positions modified by both systems, one position changing 9 times); source conflict analysis |
| 13 | Dead/unreachable logic and non-finite input behavior | **New source finding.** The post-branch block at `SuccessionModel.java:426-429` is unreachable because its condition is the exact complement of the preceding `else if` at `:408`. Non-finite/negative disturbance inputs have observable but unintended-looking sanitisation behavior (e.g. `NaN` resets H to 0; `+Inf` raises H to `a`; negative lowers H without degradation). | **CONFIRMED source / UNRESOLVED whether to change** | Source read; `validation/VALIDATION_REPORT.md`; `validation/special_inputs.csv` |

---

## 2. Detailed reconciliation by audit area

### 2.1 Source provenance and branch direction

**SOURCE FACT.** The current audited baseline is
`defect-correction-baseline` @ `316fbffda474d90546cb9016e69de7b84278f557`, 17 commits ahead of
`main` @ `6a997755…` with `314 files changed, 51939 insertions(+), 1642 deletions(-)` in `src`.
The original audit's rejection of "0 changed source files" is correct.

**SOURCE FACT / LIVE EVIDENCE.** Campaign provenance is not monolithic:

- Initial Run 1 (`analysis/AWE_LIVE_VALIDATION/PROVENANCE.md`) records `main` @ `6a997755`,
  dirty working tree, and JAR SHA-256 `ac118d7e…` (rerun 1) / `545616…` (rerun 2).
- The December 5 continuation checkpoint
  (`COMPREHENSIVE_CAMPAIGN_CONTINUATION/SOURCE_AND_ENVIRONMENT.md`) records
  `defect-correction-baseline` @ `a63713e`, dirty working tree, and JAR SHA-256 `c62004a8…7605`
  for the build and both deployed copies.
- Current build and preserved campaign runtime copies all hash to `c62004a8…7605`.
- Raw S3-H/S3-K evidence agrees with the `c62004a8…7605` build.

**INFERENCE.** The forensic report's provenance warning is valid for Run 1 but must not be
generalised to the whole campaign corpus. Any acceptance argument should identify which batch's
evidence it uses and which JAR hash that batch recorded.

### 2.2 Disturbance accounting, weights, and bus

**SOURCE FACT.** `DisturbanceInterpreter.EventType` defines:

| Event type | Weight | Counter index |
|---|---:|---:|
| FORESTRY | 1.00 | 0 |
| MINING | 0.12 | 1 |
| FIRE | 2.00 | 2 |
| CONSTRUCTION | 0.08 | 3 |
| HUNTING | 0.25 | 4 |
| FARMING | 0.08 | 5 |

`REFERENCE = 6.0`, so one forestry event carries normalized energy `1/6 ≈ 0.1667`, and
`MAX_PER_STEP = 2.0` caps energy applied in one update. There is no "first tree 1.0, later trees
0.12" rule.

**SOURCE FACT.** `DisturbanceBus` provides durable per-chunk packets, dimension-aware keys,
sequence-based duplicate suppression, regional/local throughput, accepted/applied/retired/lost
energy accounting, compaction/overflow loss handling, NBT serialization, and `replayPending()`
called from `RegionEcologyManager`. The original audit's finding that the bus is fully implemented
is correct and the external "bus missing" claim is contradicted.

### 2.3 Succession model status

**SOURCE FACT.** `SuccessionModel.update()` implements a single recurrence:

1. `state.setLastSuccessionUpdate(tick)`.
2. `MATURE` stages return `MATURE` unchanged.
3. `hPrev = state.history()`; elapsed `dtTicks = tick - state.historyUpdateTick()`.
4. `dt = NOMINAL_DT` (`0.8`) if `dtTicks <= 0`, else `dt = NOMINAL_DT * (dtTicks / 4.0)`.
5. `b = 1 - exp(-1.5 * disturbance)`; `hInjected = hPrev + (1 - hPrev) * b`;
   `a = exp(-dt / 90.0)`; `hNext = clamp(a * hInjected, 0, 1)`.
6. `q = clamp(1 - hNext / 0.30, 0, 1)`.
7. `energy = sanitize(disturbance, 0, MAX_VALUE, 0)`.
8. If `energy > 0`: degrade, reset recovery progress, return `DEGRADE`.
9. Else if `support > 0 && degradationProgress > 0`: if `q > 0`, recover and return `RECOVER`,
   otherwise return `HOLD`.
10. Otherwise return `HOLD`; the extra block at lines 426–429 is unreachable.

**SOURCE FACT.** `recoveryQualified()` / `recoveryLatencyTicks()` / `disturbanceFreeTicks()` are
defined at `SuccessionModel.java:231-255`, but there are zero calls from `src/main`. The
production recovery branch gates only on `q(H)`. The earlier report's description of the latency
predicate as the primary active gate is therefore contradicted. The design archive explicitly
records the predicate as inert and recommends retiring it (CP-8), with no located owner
ratification.

**TEST RESULT / SOURCE FACT.** Independent simulation validation compares the independent
transcription against the real `SuccessionModel.update` across 34,792 update calls with 0
failures, bit-exact on all double fields and returned `Transition`. Branch coverage includes
`RECOVER=2244`, `DEGRADE=16738`, `HOLD=15806`, `MATURE=3`, `NULL_STATE=1`, plus forced completion
paths, hysteresis, clamping, NBT round-trip, dt edges, non-finite input matrix, and randomized
fuzz. This confirms that the audited recurrence is exactly what the simulation models.

**SOURCE FACT / INFERENCE.** The timestep expression creates a 4× relationship between computed
`dt` and elapsed physical time at 20 TPS:

- physical elapsed for `dtTicks` server ticks = `dtTicks / 20` s;
- computed `dt = 0.8 * dtTicks / 4 = 0.2 * dtTicks` s = 4 × physical elapsed.

Adding 4 ticks of PvP/weather or region visits does not change the direction of this mismatch. The
design archive describes a `0.8 s` step, and the test convention treats 4 ticks as `0.8 s`, while
20 TPS makes 4 ticks `0.2 s`. The choice between "0.8 s is the intended model step" and "0.2 s
must be computed for 4 physical ticks" is unresolved and is Decision A. `0.2 s` is **not**
established as the intended correction by the existing evidence.

### 2.4 Low-rate and recovery behavior

**REPRODUCED.** Independent simulation reproduces the earlier prior-simulator findings and
extends them:

- Production `dt` (`CUR`), 0.14 trees/s for 600 s: reaches `EARLY/DEGRADED/SEVERELY_DEGRADED/FRACTURED`
  at `78.6 / 128.6 / 178.6 / 221.6 s`; `H@stop = 0.507684`; recovery onset `12.0 s`; healthy at
  `17.0 s` after cut stop.
- Physical `dt` (`PHY`): same protocol reaches stages at `71.6 / 121.6 / 171.6 / 214.4 s`;
  `H@stop = 0.787140`; onset `87.0 s`; healthy at `92.0 s`.
- Bisection production onset thresholds: `D1=0.106743`, `D2=0.106816`, `D3=0.106925`,
  `D4=0.107023` trees/s. Physical `dt` thresholds are much lower: `0.026834 / 0.031667 /
  0.041667 / 0.051667`.
- Sustained 3600 s equilibrium: production `CUR` remains `HEALTHY` at 0.05 and 0.10 trees/s
  (`final D ≈ 0.0749 / 0.0667`) and becomes `FRACTURED` at 0.14 and 0.50. `PHY` becomes
  `FRACTURED` at all four rates. `CUR+LAT` becomes `FRACTURED` at 0.10, 0.14, 0.50 but remains
  `HEALTHY` at 0.05.
- Wiring the retired latency predicate changes both low-rate accumulation and post-cut recovery
  timing (e.g. core `CUR+LAT` onset `65 s` vs `CUR` `12 s`; equilibrium boundary near 0.0596
  trees/s for D1–D4).

**Classification.** The numerical facts are **CONFIRMED** and **REPRODUCED**. Whether the
production low-rate blind spot contradicts design intent is **OWNER DECISION REQUIRED** under
Decision A (timestep) and Decision C (low-rate acceptance), and is separately tested in
`LOW_RATE_DISTURBANCE_REPRODUCTION.md`.

### 2.5 Weather and mobs

**LIVE EVIDENCE / SOURCE FACT.**

- S3-F region/chunk reported `stress=0`, so the absence of weather transitions is not evidence
  that weather thresholds are wrong. The earlier audit's "code correct, campaign workload
  insufficient" position is supported for S3-F.
- S3-K chunk telemetry reports `meanStress ≈ 0.594`, `meanStability ≈ 0.590`, decision `RAIN`, and
  `level.dat` already shows `raining=1`. Zero transitions and no isolable effect mean the LIVE
  weather transition/effect remains **UNRESOLVED / NOT TESTED as causal validation**. Per-chunk
  weather actuator is hard-skipped in the code path.
- Mob conditioning is fully implemented in source/tests but the deployed classpath has
  `mob_conditioning_enabled=false`; live mob conditioning remains **NOT TESTED** in the campaign.
  The configuration issue is confirmed; enabling it remains a separate owner/config action, not
  part of this audit's changes.

### 2.6 Campaign matrix status preservation

No campaign result was changed or reinterpreted by this audit. The statuses from the campaign
checkpoint remain:

- **PASS (19):** S1-A/B/C/D, S2-A/B/C/D/E, S3-A/D/E/I, S4-C, S5-A/B/C/D/H.
- **FAIL:** S3-B, S3-C, S3-G.
- **PARTIAL PASS:** S3-H, S3-J, S4-A, S4-B, S4-F, S4-G (as recorded in the campaign ledger).
- **INCONCLUSIVE:** S3-F, S4-D.
- **BLOCKED:** S3-K, S5-E, S5-F, S5-G.
- **NOT EXERCISED:** S3-L, S4-E, S6-A/B/C/D.

**INFERENCE.** The audit verdict must not be read as upgrading any campaign status. The
succession model's internal determinism does not substitute for a live experiment reaching the
required disturbance protocol, and the actuator conflict remains a confirmed live failure.

---

## 3. What the earlier audit got right vs. what requires revision

### Remains valid
- Branch-diff orientation correction (314 files, not 0).
- Forestry event weight correction (all forestry = 1.0; mining = 0.12).
- `DisturbanceBus` existence/durability correction.
- `DIRT_PATH` protection and the `DIRT`/`COARSE_DIRT` arbitration conflict diagnosis.
- Weather-threshold non-defect for S3-F workload; mob conditioning disabled in deployed
  configuration.
- Owner decision required for actuator arbitration; no unilateral production change justified.

### Requires revision or qualification
- The latency predicate is not active in production; it is dead code that was never wired.
- "The succession model all works as designed" is too strong: the `dt` semantics are ambiguous
  and behaviorally decisive, and low-rate reachability is interpretation-dependent.
- Provenance is mixed: initial Run 1 used older JAR hashes, while the December 5 continuation
  batch used `c62004a8…7605`; the forensic report's blanket "campaign JARs predate HEAD" needs
  this qualification.
- The statement that the existing implementation has only the actuator conflict as a "real
  technical defect" should be qualified: the dead latency implementation/stale tests and the
  timestep/latency semantics are open acceptance issues even if no production code is changed
  before the owner decides.

---

## 4. Classification ledger

| Finding | Classification |
|---|---|
| Branch is 314 source files ahead of `main`; external 0-change claim wrong | **CONFIRMED** |
| All forestry events use weight 1.0; 0.12 is mining | **CONFIRMED** |
| `DisturbanceBus` is fully implemented and durable | **CONFIRMED** |
| `DIRT_PATH` protected; DIRT/COARSE_DIRT collision observed in S3-G | **CONFIRMED** |
| Latency predicate active as primary recovery gate | **CONTRADICTED** |
| Latency predicate exists and has zero production call sites | **CONFIRMED** |
| `SuccessionModel` recurrence and clamps reproduced bit-exact | **CONFIRMED / REPRODUCED** |
| 0.14 trees/s production core reaches FRACTURED and recovers | **REPRODUCED** |
| Production low-rate blind spot at ≤0.10 trees/s under current `dt` | **REPRODUCED** |
| Physical `dt` lowers onset thresholds and changes equilibrium | **REPRODUCED** |
| Wiring latency changes degradation and recovery behavior | **REPRODUCED** (diagnostic only) |
| Timestep is adequately specified / 0.2 s is intended correction | **UNRESOLVED — OWNER DECISION REQUIRED** |
| Low-rate behavior matches intended design | **OWNER DECISION REQUIRED** |
| Weather transition live causality | **UNRESOLVED / NOT TESTED** |
| Mob conditioning live behavior | **NOT TESTED** (config disabled) |
| Actuator arbitration policy | **OWNER DECISION REQUIRED** |
| Prior audit reports modified | **CONTRADICTED** (they remain untouched) |
