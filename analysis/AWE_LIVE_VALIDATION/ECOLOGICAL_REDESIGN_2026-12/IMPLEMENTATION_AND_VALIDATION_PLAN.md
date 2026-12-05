# Implementation and Validation Plan — Ecological Redesign

Status: **PLAN** (read-only; no source, coefficient, threshold, JAR, or Git state changed)
Recorded: 2026-12-04
Companion documents:
`ECOLOGICAL_ARCHITECTURE_REDESIGN.md`, `ECOLOGICAL_DYNAMICS_DERIVATION.md`,
`S3B_REACHABILITY_ANALYSIS.md`, `DISTURBANCE_ACCOUNTING_AUDIT.md`,
`WEATHER_THRESHOLD_ANALYSIS.md`.

Evidence tags: `[SOURCE]`, `[DERIVATION]`, `[OBSERVATION]`, `[DESIGN]`.

---

## 1. Baseline verdict

`[OBSERVATION]` Deployed baseline:

| Item | Value |
|---|---|
| JAR SHA-256 | `60873519aa1c04c5c63f4baf2dc82c82f1728cb45d4df59ea6235bdeeb80946e` |
| Build | `20261130_173305` |
| Recorded commit | `6a997755b235f5bd84590bc8d583b8cd8560973e` (`dirty=true`) |
| Branch / HEAD | `defect-correction-baseline` / `a63713efcdd286e643ed9a331043da7b9556f75f` |
| Working tree | 30 modified tracked + 17 untracked (preserved; not touched) |

`[DERIVATION]` **Deployed baseline: NOT READY.**

Reasons, each independently established:

1. **S3-B pathway is practically unreachable.** Operative break-even is `0.653 trees/s`, observed
   `0.14 trees/s`; `P(D≥3)≈0` over 12,290 s. The prior `1.354` is the large-burst asymptote, not a
   general threshold (`S3B_REACHABILITY_ANALYSIS.md`).
2. **Stability ratchets.** `S_e ← S_e + increment·0.08` with no target drives `S_e→1` during quiet
   and suppresses future degradation; live `0.0667 ≈ 0.1667·(1−0.6·0.9989)` confirms armouring.
3. **Disturbance accounting loses events.** Region-membership dependence, missing claim drain,
   silent 256-chunk LRU eviction, unbounded per-chunk lists, cross-path counter loss, split/merge
   loss, and `lastDisturbanceTick` drops on copy/NBT (`DISTURBANCE_ACCOUNTING_AUDIT.md`).
4. **Weather is a global mean, not regional.** One world flag; stability stop 0.80 unreachable;
   C0 latches at 99.2% wet; thunder activation/transport fail by orders of magnitude; S3-F not
   passed (`WEATHER_THRESHOLD_ANALYSIS.md`).
5. **Recovery-latency patch is inert.** `recoveryQualified()` has zero production call sites,
   drops local `lastDisturbanceTick`, mixes clocks, and has no behavioural tests. It must not be
   deployed as-is.

`[DESIGN]` **Proposed redesign: READY WITH UNRESOLVED QUESTIONS**, contingent on the change
packages and acceptance tests below.

---

## 2. Change packages

Each package is independently reviewable and revertible. "Files" lists the production files the
package touches; no file is edited by this document.

### CP-1 — Bounded resilience (replace additive stability ratchet)

| Field | Content |
|---|---|
| **Defect** | `SuccessionModel.recover` adds `increment·STABILITY_RESTORE_RATE` with no target (`:425`); `S_e` ratchets to 1.0 and suppresses degradation. |
| **Correction** | Relax `S_e` toward a bounded substrate-derived `S*` (eq. 3.8 of the derivation). |
| **Files** | `SuccessionModel.java` (`recover`, new `relaxStability`), `SuccessionState.java` (no schema change). |
| **Justification** | A resilience variable must be bounded and reversible; an additive accumulator is not a resilience model. |
| **Regression risks** | Existing `SuccessionModelTest.stabilityResistsDegradation` expects monotone stability; the new law may settle below 1.0. Test must assert the target, not monotonicity. |
| **Tests** | `stabilityRelaxesToBoundedTarget`, `quietPeriodDoesNotRatchetAboveTarget`, `disturbanceLowersTargetAndState`, `stabilityStaysInUnitInterval` over 1e6 random steps. |
| **Acceptance** | `S_e ∈ [0,1]` for all inputs; no monotone increase without a positive `S*`; a quiet period converges to `S*` within `5τ_S`. |

### CP-2 — History-gated first-order repair (replace fixed recovery drain)

| Field | Content |
|---|---|
| **Defect** | Fixed `recover` drain `0.25·support·P` is larger than the per-tree gain, so `T≥2` periodic delivery cannot accumulate; recovery latency is inert. |
| **Correction** | Leaky history `H` (eq. 3.1), gate `q=clamp(1−H/H_q,0,1)` (eq. 3.4), repair `D←D−κ_D q P D Δt` (eq. 3.6). |
| **Files** | `SuccessionModel.java`, `SuccessionState.java` (reuse `groundDisturbance` as `H`), `RegionEcologyManager.java` (pass `Δt` and substrate). |
| **Justification** | Repair must be proportional to the remaining scar and suppressed while pressure persists; this is the minimal change that makes repeated events accumulate and quiet periods recover. |
| **Regression risks** | Changes the meaning of `groundDisturbance`; telemetry and visual treatment read it. Keep a read-only `H` view and preserve `groundDisturbance` clamps. |
| **Tests** | `isolatedTreePeakBelowThreshold`, `repeatedDeliveryReachesSevere`, `periodicT2DoesNotAccumulate` (documents the deployed defect and the fixed behaviour), `quietRecoveryReachesZero`, `recoveryBeginsWhenHBelowHq`. |
| **Acceptance** | One average tree peak `D≤0.20`; 22 trees at `0.14/s` reach `D≥3` in the design simulation; quiet recovery to `D<0.05` within 3,000 ticks from `D≈3`. |

### CP-3 — Substrate coupling contract (`χ`, `P_max`, `S*`)

| Field | Content |
|---|---|
| **Defect** | Substrate enters only as one `recoverySupport` scalar; A/M/D/E have no direct ecological role. |
| **Correction** | Implement eqs. 2.1–2.3 with bounded modifiers; read `A`, `M`, `fieldDepth`, `E`, `S_sub` from the existing `RegionalSubstrateState`/`SubstrateState`. |
| **Files** | `SuccessionModel.java` (new `SubstrateModifiers` value object), `RegionEcologyManager.java` (sample substrate once per region step), `ParameterSet.java` (new constants, defaults off/neutral until calibrated). |
| **Justification** | The redesign requires substrate → ecology edges; E must remain distinct from D and must not be produced by ecology. |
| **Regression risks** | Coupling changes the tuned outcomes; the loop must stay contractive. Add a feature flag defaulting to the neutral modifiers (`χ=1`, `P_max=P0`, `S*=s0`) so the uncoupled path is bit-exact. |
| **Tests** | `modifiersAreBounded`, `neutralSubstrateReproducesBaseline`, `higherMemoryRaisesCapacity`, `higherExtentLowersCapacity`, `extentIsNotProducedByEcology`, `couplingLoopGainBelowOne`. |
| **Acceptance** | With neutral substrate, output equals the CP-2 path exactly; modifiers in `[0.5,1.5]`/`[0,1]`; no ecology→E write. |

### CP-4 — Exactly-once disturbance bus

| Field | Content |
|---|---|
| **Defect** | D-1…D-14 (`DISTURBANCE_ACCOUNTING_AUDIT.md`). |
| **Correction** | `DisturbancePacket` with `sequence`, `world`, `chunk`, `worldTick`, `type`, `energy`; bounded coalescing queue; `consumedThroughSequence`; claim hook. |
| **Files** | New `com.utdmod.ecology.DisturbanceBus`, `RegionEcologyManager.java` (accept/consume/drain), `RegionManager.java` (claim hook), `RegionPersistentState.java` (persist high-water + pending). |
| **Justification** | One event must be applied exactly once to both the regional and local ladders; the current two-path design cannot guarantee this. |
| **Regression risks** | New persisted state (high-water) is a schema addition; bound sizes must be conservative; performance per chunk. |
| **Tests** | The full table in `DISTURBANCE_ACCOUNTING_AUDIT.md` §5, run against production classes. |
| **Acceptance** | All accounting tests green; no silent overflow; replay idempotent; dimension isolation. |

### CP-5 — Claim-time drain and split/merge transfer

| Field | Content |
|---|---|
| **Defect** | D-2, D-11, D-12. |
| **Correction** | `onChunksClaimed(world, chunks)` after `publishRegions`; extensive sum / intensive area-weighted mean / `lastDisturbanceTick=max` / `lowTensionTicks=max`. |
| **Files** | `RegionManager.java`, `RegionEcologyManager.java`. |
| **Justification** | Pending events must survive the claim boundary; a merged region must inherit the ecology it is supposed to represent. |
| **Regression risks** | Merge semantics can double-count if both predecessors are drained; the sequence guard prevents it. Split must not duplicate counters. |
| **Tests** | `claimDrainsPendingOnce`, `mergeSumsCounters`, `mergeWeightsIntensiveByArea`, `splitPreservesLocalUnits`, `retiredIdentityNotReused`, `firstObservationAfterMergeUsesInheritedCounters`. |
| **Acceptance** | No pending event older than one refresh remains after a claim; merged counters equal the sum; intensive fields equal the weighted mean. |

### CP-6 — Local persistence of `lastDisturbanceTick`

| Field | Content |
|---|---|
| **Defect** | D-9, D-10: `LocalEcologyState.copy()` and `fromNbt()` omit `lastDisturbanceTick`. |
| **Correction** | Copy/set the field explicitly in both methods; add a round-trip test. |
| **Files** | `LocalEcologyState.java`. |
| **Justification** | Recency is part of the ecological state; dropping it changes recovery eligibility and telemetry. |
| **Regression risks** | Old saves lack the key; `SuccessionState.fromNbt` already treats it as optional. |
| **Tests** | `copyPreservesLastDisturbanceTick`, `nbtRoundTripPreservesLastDisturbanceTick`, `legacyNbtDefaultsToZero`. |
| **Acceptance** | Round-trip equality; legacy save loads with 0. |

### CP-7 — Weather release and regional arbitration

| Field | Content |
|---|---|
| **Defect** | Global mean-stress controller; stability stop 0.80 unreachable; C0 latches; no regional requests. |
| **Correction** | Per-region request + evidence-weighted quorum + dwell/cooldown; explicit stress-only or rescaled-stability release; keep start 0.38/0.72. |
| **Files** | `RegionalWeatherCoordinator.java`, new `RegionalWeatherRequest`/`WeatherArbiter`, `TensionServerTick.java` (call site unchanged), `ExperimentLogger` (per-region decision log). |
| **Justification** | A world-level flag can only be actuated from regional evidence; a single global mean cannot attribute or release. |
| **Regression risks** | Vanilla `doWeatherCycle` interference; chattering if dwell/cooldown omitted; per-region cost. |
| **Tests** | `decideMatchesSourcePredicate` (replay C0), `c1ChattersWithoutDwell`, `c3HighStartHasTwoTransitions`, `arbiterQuorumReleasesWhenMajorityQuiet`, `cooldownBlocksFlipFlop`, `vanillaOverrideDetected`. |
| **Acceptance** | No config both latches and chatters; transitions bounded (e.g. < 20 per 12,000 samples) with dwell; start thresholds unchanged; per-region log present. |

### CP-8 — Retire the inert latency patch and fix stale docs

| Field | Content |
|---|---|
| **Defect** | `recoveryQualified()` zero call sites; patch mixes session/world clocks; `EQUATIONS.md:128-155` says `E_sat=500` linear, contradicting `K=10000` saturating exponential. |
| **Correction** | Delete or fully wire the latency patch as part of CP-2; update `EQUATIONS.md` to the code truth. |
| **Files** | `SuccessionModel.java`, `docs/architecture_audit/EQUATIONS.md`. |
| **Justification** | Dead code and stale equations cause exactly the kind of mis-citation this audit had to correct. |
| **Regression risks** | None if the patch is deleted; wiring it would change recovery timing. |
| **Tests** | `noDeadRecoverySymbols` (static check), doc consistency check. |
| **Acceptance** | No inert recovery symbol; docs match `SubstrateState.java:268-279`. |

---

## 3. Validation suite

`[DESIGN]` The suite must run against **production Java classes**. Mock-only tests are insufficient.
Use the existing Gradle/JUnit setup (`src/test/java`), plus the existing headless harnesses.

### 3.1 Production-class unit tests

| Class | Focus |
|---|---|
| `SuccessionModelTest` | Existing threshold/transition tests plus CP-1/CP-2 invariants. |
| New `SubstrateCoupledSuccessionTest` | `SuccessionModel.update` with a real `SubstrateModifiers` built from `SubstrateState`; assert isolated/repeated/recovery/boundedness. |
| New `DisturbanceBusTest` | Accept/coalesce/overflow/sequence/replay against `DisturbanceBus` and `RegionEcologyManager` package-private seams. |
| `RegionPersistentStateSuccessionTest` / `...LocalEcologyTest` | NBT round-trip including `lastDisturbanceTick`; legacy migration. |
| New `RegionSplitMergeEcologyTest` | Merge/split transfer rules using `RegionManager` + `RegionEcologyManager` caches. |
| `RegionalWeatherCoordinatorTest` | `decide()` replay of C0–C5; arbiter quorum; cooldown. |
| `SubstrateStateTest` | E accrual unchanged; `extentK=10000` saturating exponential. |

### 3.2 Invariant / property tests

- **Boundedness**: 1,000,000 randomized steps over the full input domain; assert
  `H∈[0,1]`, `D∈[0,4]`, `R∈[0,4]`, `P∈[0,1]`, `S_e∈[0,1]`.
- **Determinism**: same seed/input → bit-identical state.
- **Neutrality**: with neutral substrate and `U=0`, the CP-2 path equals the uncoupled baseline.
- **No ecology→E**: instrument `SubstrateState.addPhysicalExtent` call count during ecological
  steps; assert 0.
- **Exactly-once**: replay a packet stream twice; assert identical final counters.

### 3.3 Integration / harness

`[DESIGN]` Run the existing headless harness (`analysis/AWE_LIVE_VALIDATION/runtime/...`) against
the implementation branch, not a mock. The harness must exercise:
- a claimed and an unclaimed chunk,
- a split and a merge,
- a restart (NBT round-trip),
- the weather replay with vanilla cycling frozen.

Do **not** launch Minecraft as part of this read-only audit; the harness run is a follow-up
implementation activity.

### 3.4 Regression gates

| Gate | Threshold |
|---|---|
| Existing test suite | 100% green |
| `SuccessionModel` thresholds | unchanged (`1/2/3` degradation, `1/2/3` recovery) |
| `DisturbanceInterpreter` weights | unchanged |
| Weather start thresholds | unchanged (`0.38/0.72`) |
| E accrual | unchanged (`K=10000`) |
| Tick budget | no new per-tick allocation on the quiet path; bus work bounded |

---

## 4. Decision table

Verdicts: **READY** (implement as specified), **READY WITH UNRESOLVED QUESTIONS** (implement behind a
flag and calibrate), **NOT READY** (do not deploy).

| ID | Change | Defect | Correction | Files | Justification | Regression risk | Tests | Acceptance | Verdict |
|---|---|---|---|---|---|---|---|---|---|
| CP-1 | Bounded resilience | Additive ratchet to 1.0 | Relax to `S*` | `SuccessionModel`, `SuccessionState` | Resilience must be bounded/reversible | Existing monotonicity test | 4 tests | `S_e∈[0,1]`, converges to `S*` | **READY** |
| CP-2 | History-gated repair | `g<d`, `T≥2` cannot accumulate | `H`, `q`, first-order repair | `SuccessionModel`, `SuccessionState`, `RegionEcologyManager` | Repair ∝ scar, suppressed under pressure | `groundDisturbance` semantics | 5 tests | isolated ≤0.20; 22 trees reach 3 | **READY WITH UNRESOLVED QUESTIONS** (calibration) |
| CP-3 | Substrate coupling | One scalar support | `χ`, `P_max`, `S*` | `SuccessionModel`, `RegionEcologyManager`, `ParameterSet` | Required substrate→ecology edges | Tuning shift; loop gain | 6 tests | neutral = baseline; bounded | **READY WITH UNRESOLVED QUESTIONS** (calibration) |
| CP-4 | Exactly-once bus | D-1…D-14 | Packet + sequence + bounds | `DisturbanceBus`, `RegionEcologyManager`, `RegionManager`, `RegionPersistentState` | One event, one application | New persisted state; perf | 13 tests | all green; no silent loss | **READY** (design), implementation pending |
| CP-5 | Claim + split/merge | D-2, D-11, D-12 | Claim hook; transfer rules | `RegionManager`, `RegionEcologyManager` | Pending survives claim; merge inherits ecology | Double-count on merge | 6 tests | no stale pending; sum/weighted mean | **READY** |
| CP-6 | Local NBT recency | D-9, D-10 | Copy/set `lastDisturbanceTick` | `LocalEcologyState` | Recency is state | Old saves lack key | 3 tests | round-trip equality | **READY** |
| CP-7 | Weather release + arbitration | Global mean; stop unreachable | Per-region quorum + dwell/cooldown | `RegionalWeatherCoordinator`, new arbiter | World flag needs regional evidence | Vanilla override; chatter | 6 tests | transitions bounded; start unchanged | **READY WITH UNRESOLVED QUESTIONS** (release signal) |
| CP-8 | Retire inert patch / docs | Dead code, stale `E_sat` | Delete/wire; update docs | `SuccessionModel`, `EQUATIONS.md` | Prevent mis-citation | None if deleted | static + doc | no inert symbol; docs match code | **READY** |

---

## 5. GitHub status

`[OBSERVATION]` The connected repository is `brayo003/utdmod`. The GitHub API returned HTTP 200
with **zero issues** and **zero pull requests**; `gh` is not installed. There is therefore no
existing issue/PR to link, and no in-flight GitHub work to preserve. The SXC-IGC theory repository
was **not** assumed to be the mod repository.

If the owner expects an issue for this audit, create one in `brayo003/utdmod` after review; do not
assume the theory repo.

---

## 6. Sequencing

`[DESIGN]`

1. **CP-6** (one-line persistence fix) and **CP-8** (dead code/docs) — lowest risk, unblocks
   trustworthy telemetry.
2. **CP-4 + CP-5** (bus, claim, split/merge) — accounting must be correct before calibration.
3. **CP-1** (bounded resilience) — independent of the bus, but affects the same tests.
4. **CP-2** (history-gated repair) — the core dynamics; calibrate against the fixed accounting.
5. **CP-3** (substrate coupling) — enable behind the neutral flag, then calibrate.
6. **CP-7** (weather) — last, because it depends on stable substrate observables.

Each step must keep the existing suite green and must not change the deployed JAR until the owner
authorizes a build.

---

## 7. Unresolved questions

`[DESIGN]`
1. **Calibration**: `κ_u`, `κ_h`, `H_q` are design values, not fitted to the live event mix.
2. **`groundDisturbance` semantics**: reusing it as `H` changes its visible meaning; confirm the
   owner accepts it or add a separate field (schema cost).
3. **`R` ladder**: retain as a separate variable or derive from `D`/`P`? Retained for compatibility.
4. **`SuccessionProcess` cover/soil**: the redesign leaves the second ladder unchanged; the two can
   still diverge. Define the relationship before claiming a unified ecology.
5. **Weather release signal**: stress-only vs rescaled stability; the replay and session report
   disagree on stability level.
6. **Regional weather actuation**: Minecraft is world-level; confirm the owner accepts
   "world flag arbitrated from regional evidence" as the scope.
7. **E and ecology**: should physical removal also raise `H`? Currently E only lowers capacity, to
   keep E distinct and the loop contractive.

---

## 8. Final verdict

`[DERIVATION]`

- **Deployed baseline: NOT READY.** The S3-B pathway is practically unreachable, stability
  ratchets, disturbance accounting loses events, and weather is a global mean with an unreachable
  stability stop.
- **Proposed redesign: READY WITH UNRESOLVED QUESTIONS.** The architecture, equations, boundedness,
  and A–H properties are specified and design-simulated; the accounting bus and split/merge rules
  are specified; the weather arbitration is specified. Implementation and calibration remain.
- **No gate is claimed passed.** S3-B and S3-F remain unproven; no threshold was lowered to force
  either.

---

## 9. References

- `ECOLOGICAL_ARCHITECTURE_REDESIGN.md`
- `ECOLOGICAL_DYNAMICS_DERIVATION.md`
- `S3B_REACHABILITY_ANALYSIS.md`
- `DISTURBANCE_ACCOUNTING_AUDIT.md`
- `WEATHER_THRESHOLD_ANALYSIS.md`
- `src/main/java/com/utdmod/ecology/SuccessionModel.java`
- `src/main/java/com/utdmod/ecology/SuccessionState.java`
- `src/main/java/com/utdmod/ecology/LocalEcologyState.java`
- `src/main/java/com/utdmod/ecology/RegionEcologyManager.java`
- `src/main/java/com/utdmod/core/RegionManager.java`
- `src/main/java/com/utdmod/core/RegionPersistentState.java`
- `src/main/java/com/utdmod/interpretation/RegionalWeatherCoordinator.java`
- `docs/architecture_audit/EQUATIONS.md`
- `analysis/AWE_LIVE_VALIDATION/SESSIONS/session-00/S3B_DIAGNOSIS_RUN1.md`
- `analysis/AWE_LIVE_VALIDATION/SESSIONS/session-01/S3F_WEATHER_ATTRIBUTION.md`
