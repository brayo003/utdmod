# Phase 4 Final Scientific Report

**Scope:** headless production-reference validation of the Unified Tension Dynamics
(UTD) substrate model, families F01–F14.

**Authorization:** Phase 4 authorizes CLASS A families F01–F13 (production equations,
production defaults, canonical execution semantics) and CLASS B family F14 (explicitly
declared parameter variation only). CLASS C exploratory, CLASS D runtime-dependent,
production equation/default changes, and prediction-forcing changes are not authorized
and are not claimed here. CLASS A and CLASS B evidence is kept strictly separate in
every section below.

**Date:** 2026-11-14. **Baseline manifest SHA-256:**
`4b3e5be4085d8c827df968517787416d08e38a6ddd2c37f603b271690ac2b2a8`.

---

## Consolidated item 1 — Authorization, scope and class separation

Phase 4 was executed only within the authorized envelope.

- **CLASS A (F01–F13).** All 147 CLASS A runs use the production derivative, production transport, production
  aggregation and production defaults. No parameter overrides are recorded for any
  CLASS A run (`classA_no_override = 153/153` in the
  provenance table; the three `CLASS_A_BASELINE` rows belong to F14 and carry no
  override either).
- **CLASS B (F14).** The only CLASS B arm declares a single override,
  `v2ActivationDecay=0.018`. It records its parameter hash, default hash, override
  string, unchanged-parameter set, initial-state hash and schedule hash.
- **CLASS C / CLASS D.** No exploratory or runtime-dependent experiment was run. Live
  Minecraft, Fabric, world save/load, block mutation, path wear and in-game region
  diagnostics are not claimed and remain **BLOCKED/CLASS D**.

The two evidence classes are never merged. F14 never appears as a production-default
result, and no CLASS A family cites the F14 override.

## Consolidated item 2 — Baseline freeze and provenance integrity

The immutable baseline was frozen before any F01–F14 run and remains read-only.
It records all 13 mandatory items: git revision and porcelain status, `build.gradle`
hash, production contract hash, 30 production source hashes and verification,
reference source and tree hashes, parameter snapshot and default parameter hash,
framework versions, F01–F14 specification hashes, Phase 1/2 golden hashes, Phase 3
fixture and report hashes, and runtime/runner environments.

- Baseline manifest verifies **19/19** files when checked from inside `baseline/`.
- Production contract: `2f1ce0ed639a0d921ca08792f447d4d7e5c3bc83ac5ce9d611c096ada5e58725`
  (**30/30** sources match).
- Reference source: `73af3e9f596ea296347ae284d400759181759ed8e586e26be2d2f216a4907227`.
- Default parameter hash:
  `19c3e762c6807329891f37787b27dba0ca225f9fa139fe23f0073c575036ec97`.
- Root `build.gradle` SHA-256:
  `f7529a013e337a14337186e584864496562aa9621041e668bf258d1e8cdb9e50` (unchanged).
- Phase 3 was rechecked into `phase4/manifests/phase3_recheck/` without modifying any
  Phase 3 artifact: region 13 fixtures/441 comparisons, path 16/631, persistence
  12/97, actuator 4/71, event 10/311, framework 14/179 — all zero failures.

Every run carries contract hash, reference source hash, parameter hash, initial-state
hash, schedule hash and output hashes. Provenance checks pass for all 153/153
runs: `contract_ok=153`, `hashes_present=153`,
`classB_has_override=153`,
`classA_no_override=153`.

**Documented provenance caveat:** F09 and F10 are deterministic fixture suites whose
fixture directory defines both the initial state and the schedule. They record a single
fixture-directory SHA-256 in place of separate initial-state and schedule hashes. This
is a substitution, not a hidden gap, and is stated in both family reports. F10 also
required a temporary symlinked repository root because the Phase 3 harness hard-codes
a `threshold_matrix.csv` path; the workaround is recorded as `execution.note` and
modified no Phase 3 artifact.

## Consolidated item 3 — Execution inventory and run integrity

- **153 runs**, **61 arm groups**, **14 families**, **0 failures**,
  **153 unique run IDs**. Every run is `status=OK`.
- Class split: 147 CLASS A, 3
  labelled CLASS A baseline (F14), 3 CLASS B.
- Each run preserves config, initial state, schedule, parameter snapshot, contract
  hash, reference source hash, runtime info, raw trajectory, analysis, output hashes
  and verification results in its own uniquely named directory. No run was overwritten.
- `manifests/run_index.csv` is the machine-readable registry; `analysis/metrics_all.csv`
  holds all 1109 metric rows; `analysis/acceptance.csv` holds 56 acceptance
  rows; `analysis/family_verdicts.csv` holds the 14 family verdicts.

## Consolidated item 4 — Replication and determinism

Replication followed each family's frozen specification, with at least one full repeat
for deterministic byte comparison.

- 50 of 61 arm groups are **BYTE_IDENTICAL**
  across their replicates.
- 11 arm groups are **SINGLE_RUN** (one replicate only)
  and therefore have no replicate comparison; they are labelled as such and are never
  presented as independent evidence of determinism.
- Seeds are `none`: the reference model is deterministic, so replicate agreement is a
  determinism property, not independent sampling.
- No measurement from one trajectory is treated as an independent replicate anywhere
  in the analysis.

## Consolidated item 5 — Per-family verdict matrix

| Family | Verdict | Failure classification | Basis |
|---|---|---|---|
| `F01` | **CONDITIONAL_RESULT** | INCONCLUSIVE | Decomposition, threshold damage and recentering validated; the S-build branch is never exercised and the 600-tick horizon is a fraction of the recenter half-life. |
| `F02` | **PASS** | — | Monotone magnitude response, clamp hold and monotone decay all satisfied. |
| `F03` | **PASS** | — | Gate timing, monotone decay and neighbour diffusion all satisfied. |
| `F04` | **CONDITIONAL_RESULT** | SCIENTIFIC_FAILURE | Boundedness, erosion and zero-input quiescence hold; growth under continuous exposure is non-monotone and saturation at the production maximum is not reached. |
| `F05` | **CONDITIONAL_RESULT** | INCONCLUSIVE | Regional coupling and distance decay validated with an M/D perturbation; the loaded-boundary contrast was not tested. |
| `F06` | **PASS** | — | Direction, mirror symmetry and persisted unloaded-state semantics all satisfied. |
| `F07` | **PASS** | — | Only sourced channels move, modal-disabled is zero, filter response is monotone and exposure lags intensity. |
| `F08` | **PASS** | — | Local and global tension identities hold to machine precision. |
| `F09` | **PASS** | — | Production and reference region aggregation agree on every fixture field; world diagnostics remain outside scope. |
| `F10` | **PASS** | — | Production decision layer and reference model agree on every fixture and threshold case; world mutation remains CLASS D. |
| `F11` | **CONDITIONAL_RESULT** | INCONCLUSIVE | Zero-input norms decrease monotonically and perturbations decay, but no fixed point is reached within either horizon and the driven arm is a bounded periodic response. |
| `F12` | **INCONCLUSIVE** | INCONCLUSIVE | A reproducible ramp loop exists, but it collapses at the matched final condition and during relaxation; dwell time is far shorter than the slow state, so true bistability is neither demonstrated nor excluded. |
| `F13` | **CONDITIONAL_RESULT** | SCIENTIFIC_FAILURE | Tension decays monotonically and input raises the residual, but M and D are transiently non-monotone and the horizon is far shorter than the D half-life. |
| `F14` | **INCONCLUSIVE** | EXPERIMENT_DESIGN_FAILURE | The declared CLASS B parameter is stored but not consumed by the derivative path, so the experiment has zero numerical effect and cannot test sensitivity. |

**Totals:** 7 PASS / 5 CONDITIONAL_RESULT / 2 INCONCLUSIVE at family level; at
criterion level 40 PASS, 2 FAIL,
10 INCONCLUSIVE, 4
NOT_TESTED (of 56 criteria).

## Consolidated item 6 — CLASS A: resistance (F01) and activation (F02)

**F01 — CONDITIONAL / INCONCLUSIVE.** The `S` ledger closes to `2.22e-16`. Above-threshold
impulse damage is confirmed: the smallest loss-bearing impulse is `0.06117`, just above
the `0.060` threshold, and no at-or-below-threshold event caused loss. Clustered mining
loses `1.8293` versus `0.5050` for the same ten events spread out (difference `1.3242`).
Passive recentering matches the production rate `1.157407e-05`/step to `1.16e-5`
relative error (half-life `14971.8 s`). **Unvalidated:** the `S` build branch, because
the production 120 s stability gate is never reached (canonical timer peaks at
`2.5 s`); and recovery to neutral, because the 600-tick horizon is `0.0020` of the
recenter half-life.

**F02 — PASS.** Activation peaks order monotonically with impulse magnitude
(`0.04979` stone < `0.05315` diamond < `0.05819` ancient). The clamp holds: an impulse
of `10.0` only reaches `0.78262`, while `100.0` hits exactly `4.0` with zero breaches —
so the `10.0` arm is a negative control, not a clamp test. Decay is monotone with
half-life `10.37 s` (`r² = 0.9993`). A persisted unloaded cell stays at `A = 0.0`
while loaded neighbours receive activation.

## Consolidated item 7 — CLASS A: memory (F03) and depth (F04)

**F03 — PASS.** First memory appears at timer `10.25 s`, matching the production `10 s`
gate; a single pulse produces no memory. Memory diffuses to neighbours in the correct
order (centre `0.13755`, cardinal `0.02356`, diagonal `0.01428`). Decay is monotone
with half-life `451.0 s` (`r² = 1.0000`, clean initial-memory fit) and `277.1 s` in the
long window, both far slower than activation (ratio `43.49`). The intensity-dependence
clause of H4 is not tested.

**F04 — CONDITIONAL / SCIENTIFIC_FAILURE.** Depth is bounded (never above `3.0`, never
at the `4.0` clamp) and erodes monotonically with half-life `1444 s`
(`r² = 1.0000`). But sustained exposure from `D=0` produces a reproducible overshoot:
peak `0.008608`, steady `0.005639`, overshoot `0.002969`, with 217 non-monotone steps
out of 1200. The pre-registered monotone-growth criterion therefore fails. The `D=1.9`
saturation arm collapses to `0.00564` rather than filling toward the production
maximum, so saturation is neither demonstrated nor reachable in this input regime.
Depth diffusion was not isolated; the observed spatial spread is confounded with the
mining footprint.

## Consolidated item 8 — CLASS A: baseline/regional (F05) and transport (F06)

**F05 — CONDITIONAL / INCONCLUSIVE.** The regional target consumes persistent `M`/`D`/
fragility only: a B-only `+0.5` centre perturbation produces `regional_target = 0.0`
everywhere while `B` merely decays locally (`0.60 → 0.0802` at centre). The correct
regional test (persistent `M=0.5`, `D=0.3` centre) raises `B` by `+0.20561` at the
centre, `+0.005515` at a cardinal neighbour and `+1.09e-6` at the corner
(`corner/adjacent = 1.97e-4`). **Unvalidated:** boundary attenuation, because every arm
loads the full 5×5 grid.

**F06 — PASS.** Transport is down-gradient (source `x=2` receives `−0.011714`, adjacent
`+0.008743`, ends `+0.000497`), exactly mirror-symmetric (`0.0` difference), and
stronger on the steeper side (`+0.011376` vs `+0.004084`). The three-way boundary
comparison is decisive: cell-3 step-1 activation is `0.243745` (end absent),
`0.217174` (persisted zero state) and `0.222745` (persisted unloaded `A=0.2`), so
unloaded cells are never treated as zero state. The regional target also shifts across
these conditions, which is coupling, not transport creation.

## Consolidated item 9 — CLASS A: aspects (F07) and tension (F08)

**F07 — PASS.** Exactly four sourced channels move: industrial `0.76236`, entropic
`0.090909`, arcane `0.038462`, biological `0.047619`; thermal and hydrological are
exactly `0`. The no-aspect arm shows industrial `0.74752` from `MINING_STONE` alone
(event-derived EXTRACTIVE, not cross-aspect leakage). Modal-disabled is identically
zero. Exposure lags intensity by 20 ticks (`1.0 s`), and the industrial filter decays
monotonically after the last input. The production filter time constants are not
numerically recovered.

**F08 — PASS.** Local tension matches the production weighted formula to `9.71e-17`,
the global mean matches the loaded-cell mean to `8.33e-17`, local `T` stays in
`[0,1]` with zero out-of-range records, and the loaded set never changes. A single
hotspot raises the mean with the expected dilution (`hotspot/mean = 1.204`); the
loaded-count proportionality was not swept.

## Consolidated item 10 — CLASS A: region lifecycle (F09) and path decisions (F10)

**F09 — PASS (headless aggregation only).** Production and independent reference region
aggregation agree on **441/441** compared fields across 13 lifecycle fixtures and 21
refreshes with maximum absolute difference `0.0`. Formation is 4-connected (diagonal
cells stay separate), merge/split/disappearance/reformation transitions match, and
inheritance is overlap-based. Only `DORMANT` and `FRACTURED` states are exercised.
Minecraft region diagnostics, player feedback and world behaviour remain CLASS D.

**F10 — PASS (decision layer only).** Production and reference decision layers agree on
**631/631** comparisons — 583 fixture fields from 16 path fixtures plus 48 threshold
cases, max absolute difference `0.0`. Eligibility follows the production thresholds,
`CREATE_ROAD` respects activation and persistence gates, direction is cardinal and
follows the strongest corridor, and cooldowns/existing paths suppress repeated
mutation. Actual block mutation, path wear and live placement remain **BLOCKED/CLASS D**
and are not claimed.

## Consolidated item 11 — Stability and recovery (F11, F12, F13)

**F11 — CONDITIONAL / INCONCLUSIVE.** Zero-input change norms fall monotonically
(`1.749e-2 → 2.308e-4` in 100 s; `5.30e-5` after 1200 s, fitted half-life `406.6 s`),
and a uniform `+1e-4` activation perturbation decays to `1.27e-8`. But no fixed point
is reached within either horizon, and the sustained arm is a bounded forced response
(final norm `5.47e-3` canonical, `8.30e-3` long, with ~25 % non-monotone steps) that is
neither a settled point nor a classified limit cycle.

**F12 — INCONCLUSIVE.** A large reproducible ramp loop exists (`S` separation `0.5`,
tension `0.05694`, depth `0.01430`), but it collapses at the matched final condition:
residual fractions are `A = 1.77e-34`, `M = 0.0367`, `D = 0.3241`, `S = 0.00117`,
`T = 0.02485`. Depth separation decreases monotonically but is still `32 %` of the
ramp value after 1195 s. The 4.5 s dwell is `0.00218` of the `2064.5 s` D half-life, so
the level curves are transient, not equilibrium branches. The alt-init pair converges,
favouring transient/path dependence over true multiple equilibria; true bistability,
transient hysteresis and a slow numerical transient cannot be separated at this
dwell/horizon.

**F13 — CONDITIONAL / SCIENTIFIC_FAILURE.** Tension decays monotonically with zero
violations, and ongoing input produces a higher reproducible residual (`+3.0e-3`
canonical, `+6.78e-3` long tension; all fields positive). But memory has 10 and depth
103 monotonicity violations without input; depth rises by `0.01397` before eroding.
The canonical 100 s horizon is only `0.0484` of the accepted D half-life `2064.5 s`
(`r² = 0.9974`); even the long arm covers only `0.58` of a half-life, so recovery to
neutral is not demonstrated.

## Consolidated item 12 — CLASS B: F14 parameter sensitivity

**F14 — INCONCLUSIVE / EXPERIMENT_DESIGN_FAILURE (CLASS B only).** The single declared
override `v2ActivationDecay=0.018` has exactly **zero** numerical effect: all 65
numeric trajectory columns are identical over 1089 aligned records; the trajectory
files differ only in the embedded metadata columns `experiment_id`, `class` and
`parameter_hash`. `v2ActivationDecay` is stored, copied and hashed by `ParameterSet`
but is not read by `FieldDerivation`/`SubstrateTransport`, so the override changes the
parameter hash without changing the dynamics. Only one factor was declared, so neither
one-factor sensitivity nor multi-factor composition is identifiable. This is a design
failure of the experiment, **not** evidence that the parameter is irrelevant in
production or in future code. CLASS B results are not merged with CLASS A evidence.

## Consolidated item 13 — Acceptance and failure-classification synthesis

Of 56 pre-registered criteria: **40 PASS**,
**2 FAIL**, **10 INCONCLUSIVE**,
**4 NOT_TESTED**.

Classified failures and shortfalls:

- **SCIENTIFIC_FAILURE (2):** F04 monotone depth growth under continuous exposure;
  F13 monotone M/D decay without input. Both are reproducible production-dynamics
  results, not numerical or implementation defects.
- **EXPERIMENT_DESIGN_FAILURE (1 family, 3 criteria):** F14 — declared parameter is
  dynamically inert and only one factor exists.
- **INCONCLUSIVE (family/criteria):** F01 build branch unreachable; F05 boundary
  untested; F11 no fixed point / no limit-cycle discrimination; F12 unresolved slow
  depth transient and undersized dwell; F13 horizon too short; F04 saturation
  unresolved.
- **CONDITIONAL_RESULT:** F01, F04, F05, F11, F13 — some criteria pass, others are
  untested or inconclusive.
- **No NUMERICAL_FAILURE, IMPLEMENTATION_FAILURE or PROVENANCE_FAILURE was found.**
  The ledger residuals, identity residuals and replication checks are all at machine
  precision, and every provenance check passes.
- **CLASS D exclusions** (F09 world diagnostics, F10 block mutation/path wear) are
  recorded as excluded, not failed.

## Consolidated item 14 — Limitations, blocked items and completion declaration

**Limitations.**

1. All experiments are headless. No Minecraft world, Fabric runtime, save file, block
   mutation, path wear, player feedback or in-game diagnostic is tested. Real
   save-file I/O remains unverified; only the NBT codec is verified.
2. CLASS A uses production defaults only; no parameter sensitivity, threshold search
   or default change is authorized. F14 is the sole single-factor CLASS B arm and is
   dynamically inert.
3. Several mechanisms are reachable only outside the canonical horizons: the F01 gate,
   F11 fixed points and F13 full recovery all need hours, not the specified 100 s
   horizons. Horizon extensions (F01/F03/F11/F12/F13) are documented and do not change
   parameters.
4. F04 growth/saturation and F13 M/D monotonicity are genuine falsifications of the
   pre-registered hypotheses for the tested schedules. They were not rescued by
   changing equations or defaults.
5. F05 boundary attenuation, F07 filter time constants and F08 loaded-count
   proportionality are not measured.
6. F09/F10 use fixture-level hashes; F10 used a temporary symlinked root for a
   hard-coded Phase 3 path.
7. The 5×5 and 3×3 grids are small; spatial scaling, 2-D diagonals and chunk-load
   transitions are outside scope.

**Preservation.** The working tree retains its 251 porcelain entries and all user
deletions/modifications, untracked `ActionBarQueue.java`, historical simulators and
reports, and Phase 1–3 fixtures/outputs. No `git reset`, `clean`, `checkout`, `restore`
or `stash` was used, no history was rewritten, and `git add -A` was not used. No
production source, equation or default was modified; the only tracked change is the
pre-existing root `build.gradle` state recorded in the baseline. All Phase 4 outputs
live under `simulation_lab/reference/phase4/`.

**Completion declaration.** Phase 4 is complete within its authorized envelope: the
baseline remains valid and read-only; F01–F13 and F14 are executed, analysed and
reported; provenance, replication, determinism, acceptance and failure classification
are complete; all 15 reports exist; no production change occurred; CLASS A and CLASS B
remain separate; preservation is verified; and CLASS D claims are excluded. The
scientific result is a **partial validation**: the arithmetic, identity, determinism
and aggregation layers are validated to machine precision, while several dynamical
hypotheses are falsified (F04, F13), unresolved (F11, F12), or unreachable under the
canonical conditions (F01, F05). Source implementation, production parity, determinism
and fixture success are distinct from, and do not substitute for, these scientific
findings.
