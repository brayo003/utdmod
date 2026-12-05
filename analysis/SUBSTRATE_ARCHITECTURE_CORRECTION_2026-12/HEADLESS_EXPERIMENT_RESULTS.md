# HEADLESS EXPERIMENT RESULTS

All experiments run against the production Java implementation post-correction
(working tree: `defect-correction-baseline`, implementation over `a63713e`).
Reproduction commands in `HEADLESS_EXPERIMENT_PROTOCOL.md`. Raw data in
`data/phase2/`, `data/phase3/`, `data/phase7/`.

---

## V-7.1 Five-field dynamical verification — **PASS**

`Phase7FieldVerification.v7_1` (data: `v7_1_five_field_trajectory.csv`).

Configuration: single isolated chunk, production `ParameterSet`, sustained
0.5 bps mining for 30 in-game days, then 30 quiet days.

Measured:

| Quantity | Value |
|---|---|
| Sustained mining: A | ≈ 0.040 (steady from day 1) |
| M | 0.31 (day 1) → 0.769 (asymptote) |
| D | 0.49 (day 1) → 1.092 (asymptote) |
| E | 0.25 (day 0) → 1.000 (saturated ~day 1: 18,000 blocks total) |
| Quiet: M | 0.28 (day 1) → 0.000 by day ~12 |
| Quiet: D | settles at **0.769 = E-coupled equilibrium**, constant through day 60 |
| S, B | S = 0.5 neutral under chronic disturbance; B tracks (0.58 → 0.21 → 0.209) |

Acceptance results: M forms under realistic sustained disturbance (D-1 fixed);
M decays to 0 at rest while **D retains 0.769 ≥ 60 days** (D-3 fixed: D
outlasts M by construction of the E-coupled ledger); all fields finite and
bounded; E ≤ 1.

Long-duration stability (`v7_1_longDurationZeroInputStability`): 200 in-game
days of zero input after a seeded history — no NaN, no drift, D held at the
E equilibrium. **PASS**.

Note: the E-coupled D equilibrium is `1.25·E/(1 + 0.3125·E)` ≈ 0.77 for E = 1
(the growthFactor self-limit), not 1.25: recorded as a design note; deepHistory
saturates at 0.77, above the woody gate (0.55) and every ecological gate.

## V-7.2 Functional dynamical memory — **PASS**

`Phase7FieldVerification.v7_2` (data: `v7_2_functional_memory.csv`).

Configuration: two chunks, identical future input (walking-level 0.015/step,
30 in-game days). Chunk H: 400-block excavation history (E = 0.8). Chunk P:
pristine (E = 0).

Measured at day 10 (identical inputs continuing):

| | M | D |
|---|---|---|
| Historical | 1.354 | 1.212 |
| Pristine | 1.219 | 0.852 |

The different histories produce measurably different future responses in both
M (+0.135, via D-retention and susceptibility coupling) and D (+0.36, via the
extent ledger). This is **functional dynamical memory in the strict sense**:
identical future inputs, different state histories, different observed output.
The response difference is field evolution + state persistence; endogenous
self-organization was not separately claimed (see V-7.3).

## V-7.3 Bistability and hysteresis — **bistability: ABSENT; hysteresis: INCONCLUSIVE**

`Phase7BistabilitySweep` (data: `v7_3_bistability_sweep.csv`).

Configuration: isolated chunk, input sweep 0 → 0.055/step and back, 20
in-game days per level; plus initial-condition probe (M = 0 vs M = 1.5) at
0.011/step.

Measured:

- Equilibrium branches are single-valued: up-sweep and down-sweep equilibria
  agree at 9 of 11 levels; the two lowest levels show ≤ 7 % gaps
  (0.011: 1.2181 up vs 1.1335 down; 0.0055: 0.5742 vs 0.5349), consistent with
  slow B/D relaxation (20 days/level is not full B equilibration), not
  alternative attractors.
- At zero input, the down-sweep (high) branch decays to M = 0.000000,
  D = 0.000006: **no zero-input alternative attractor exists**.
- Initial-condition probe: M = 0 and M = 1.5 seeds converge to the same
  attractor (M ≈ 1.218, D ≈ 0.851, A = 0.080) within 10 in-game days.

Conclusion: genuine bistability is **not present** under the production local
equations in the tested regime; the small up/down gaps are consistent with
slow relaxation (transient lag), so hysteresis is **INCONCLUSIVE** (would need
much longer per-level equilibration and/or the coupled spatial system).
Not forced through parameter changes, per directive.

## V-7.4 Disturbance and extent verification — **PASS**

`Phase7FieldVerification.v7_4` (data: `v7_4_extent_distinguishability.csv`).

Measured (production E ledger):

| Scenario | blocks | E | peak A | D at 7 d |
|---|---|---|---|---|
| small | 20 | 0.040 | 0.010 | 0.048 |
| medium | 200 | 0.400 | 0.102 | 0.398 |
| large | 400 | 0.800 | 0.201 | 0.666 |
| fast (100 b / 50 s) | 100 | 0.200 | 0.0896 | 0.220 |
| slow (100 b / 1000 s) | 100 | 0.200 | 0.0054 | 0.221 |
| 4×50 b (repeated) | 200 | 0.400 | — | — |
| 1×200 b (single pulse) | 200 | 0.400 | — | — |

Acceptance results: E distinguishes 20/200/400-block excavations linearly
(0.04/0.40/0.80); same volume at different rates gives **identical E**
(bit-equal) while peak activation differs 16× (rate lives in A/M, volume in
E); same total volume via repeated vs single events gives identical E; D at
7 days ranks with E; the 7-day M trace is ≈ 0 in all cases (recovery does not
rely on stale M). **PASS** on every protocol case (§3.3 cases 1–7).

## V-7.5 Persistence verification — **PASS**

`Phase7PersistenceAndEcologyVerification.v7_5_*`.

1. **NBT round-trip** (`v7_5_nbtRoundTripPreservesExtentAndFields`): A, M, D,
   B, S **and E = 0.62** all round-trip bit-exactly through
   `writeNbt`/`fromNbt` (contract v5). **PASS**.
2. **v4 → v5 migration** (`v7_5_v4RecordMigratesWithFullBudget`): a v4 record
   (no `sExtent`, stale 10-hour-old wall-clock `lastAccessMs`) loads with
   E = 0, D preserved, and the world-time stamp backfilled to load-time —
   the chunk survives pruning immediately after restart. **PASS**.
3. **World-time TTL** (`v7_5_worldTimeTtl`): arbitrary shutdown duration
   prunes nothing (world time frozen); 2.5 in-game days of absence retains;
   3 days + 1 tick prunes; state gone. **PASS** (D-7 fixed).
4. **High-tension guard** (`v7_5_highTensionGuardInWorldTime`): a
   high-tension chunk survives 5 in-game days, is reclaimed at 13 (12-day
   guard). Storage lifecycle stays bounded. **PASS**.

## V-7.6 Ecological verification — **PASS**

`Phase7PersistenceAndEcologyVerification.v7_6`
(data: `v7_6_ecological_scenarios.csv`). Substrate histories driven by
production dynamics, interpretation by the production engine, decision by
the production `VegetationEstablishment.decide`.

| Scenario | deepHistory | actNorm | authorized | establishes |
|---|---|---|---|---|
| undisturbed pristine | 0.000 | 0.000 | false | NONE |
| recently disturbed (active mining) | 0.079 | 0.159 | false | NONE |
| historically disturbed, calm (2 d) | 0.461 | 0.000 | **true** | **SHORT_GRASS** |
| same, barren local vegetation | 0.461 | 0.000 | true | NONE (safeguard) |
| high D, M decayed (15 d quiet) | 0.545 | 0.000 | **true** | **SHORT_GRASS** |
| high M, low D | 0.050 | 0.000 | false | NONE |
| repeated disturbance during recovery | 0.47 | 0.16 | **false** | NONE |

Every acceptance criterion holds: D authorizes (undisturbed and M-only sites
rejected), calmness gates current disturbance (D-9), historically-disturbed
calm sites recover even with M fully decayed (D-2 fixed — the previously
impossible recovery path), local vegetation safeguards intact, re-disturbance
suspends establishment. **PASS** on all ten protocol scenarios (three via
the boundary matrix above; spatial-extent and recovery-progression variants
covered by V-7.4/V-7.1 trajectories).

## V-7.7 Cross-system regression — **PASS (with 2 pre-existing, unrelated failures)**

See `REGRESSION_RESULTS.md`.

## Phase 2 / 3 pre-implementation experiments

Already reported in `PHASE2_MEMORY_FORMATION_AND_DECAY.md` and
`PHASES_3_5_DESIGN_DECISIONS.md`; CSVs in `data/phase2/`, `data/phase3/`.
Classification: EXP-2.1..2.5 PASS (measurement), EXP-3.1 PASS (measurement,
motivated the E-ledger design), EXP-3.2 PASS (prototype distinguishability,
confirmed on production in V-7.4).

## Not exercised headlessly

- `ChunkTensionData.addPhysicalExtent → consumePendingExtent → integrateCopy`
  full wiring (requires a live `ServerWorld` for the integration epoch);
  unit-level and NBT-level verified, wiring verified by inspection and
  compile. Listed in `REMAINING_FAILURES_AND_LIMITATIONS.md`.
- Live Minecraft validation of actuator block writes (was already
  runtime-only per the existing test suite contract).
