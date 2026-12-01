# PHASE 6 RUNTIME VALIDATION PLAN

**Status:** planned, **not executed**. Minecraft was not launched in Phase 6. No CLASS D world
mutation and no ecology activation occurred.

This document specifies the live-runtime procedures required to confirm the Phase 6 corrections and
to resolve the runtime-dependent findings. It is a procedure set for an explicitly authorized
operator; it is not evidence that the procedures were run.

---

## 0. Authorization and safety gate

Do **not** begin any section until all of the following are true:

1. The repository owner explicitly authorizes a Minecraft launch for this purpose.
2. The build is from a known commit and the embedded provenance manifest is present.
3. The session is run with a disposable world or a backed-up world. Region identity, telemetry and
   ecology-history keys are being observed; no destructive world edit is intended.
4. `RegionEcologyManager` registration remains disabled unless a separate ecology authorization is
   granted (§9).
5. Sessions are run one at a time; no parallel Gradle invocations.

Every session must record: commit, contract manifest SHA-256, world seed, bot type/seed, start/end
time, and the mod configuration hash.

---

## 1. Common evidence checklist

For every authorized session, retain the whole `logs/utd_experiments/<run_id>/` directory:

| Artifact | Used to verify |
|---|---|
| `run_start.jsonl` (first line) | provenance, config, parameter hash |
| `build.txt` | commit/version fallback |
| `manifest.txt` | session identity |
| `field_summaries.jsonl` | region identity, peaks, per-region metrics |
| `region_summary.csv` | `region_identity` column, region states |
| `actuator_counts.csv`, `summary.json` | invocation/success accounting |
| `cover_sheet.txt` | label semantics |
| raw event JSONL | lifecycle, player enter/exit, ecology events |
| session log | uncaught exceptions, failed refresh, actuator errors |

A session is **invalid** for a claim if the relevant artifact was not produced or the server crashed
before orderly shutdown. Missing data is reported as missing, never as zero.

---

## 2. Region identity across refresh (P1-1) — required

**Question:** does one physical region keep one `identityId` across refreshes while `region_id`
remains 1..N?

**Preconditions:** authorized session; a region that grows, splits or merges. The historical live
world produced exactly this: region 1 changing size and a transient region 2.

**Procedure**

1. Start a normal session; load enough chunks over time to force at least 3 region refreshes with a
   change in component membership.
2. From `field_summaries.jsonl`, extract for each refresh:
   `tick`, every entry's `region_id`, `region_identity`, `chunk_count`, centroid, `state`.
3. Build the identity → tick series. Independently reconstruct physical components from chunk
   membership if chunk-level snapshots are available.
4. Confirm lifecycle event stream:
   - a surviving component emits **no** `REGION_CREATED`/`REGION_DESTROYED`;
   - a genuinely new component emits exactly one `CREATED`;
   - a merge emits `MERGED` naming the absorbed and surviving identities;
   - a split allocates a new identity to the new component and keeps the original on the retained
     component.
5. Repeat once on a second world load/session to confirm the counter restarts cleanly.

**Pass criteria**

- `region_id` set is 1..N at every refresh.
- No identity is reused within a session.
- No spurious create/destroy pair on an unchanged component.
- `region_identity` present in every region entry in JSON and CSV.
- No new exception from `RegionEcologyManager` or player-event code.

**Fail / rollback:** if identities churn, capture the two consecutive refresh records and stop;
revert the keying change only, keeping the additive field inert.

---

## 3. Actuator accounting (P1-3) — required

**Question:** does one actuation produce one invocation/success count?

**Procedure**

1. Run a session that triggers at least one actuator repeatedly (crystallisation/resource
   regeneration is the historical example).
2. Count distinct `actuator_invocation` rows per actuator in the raw JSONL.
3. Compare with `summary.json` `total_actuator_invocations` and per-actuator entries in
   `actuator_counts.csv`.
4. Count `actuator_decision` rows separately and confirm they are **not** added to the totals.
5. Confirm a world-scoped decision (`chunk == null`) still increments once.

**Pass criteria**

- `summary.total_actuator_invocations == distinct invocation rows`.
- `summary.total_actuator_successes == distinct successful invocation rows`.
- No factor-of-two relationship between placement records and successes.
- Detail rows remain present.

**Historical note:** do not retroactively "fix" the old session. Report the old count as
double-counted.

---

## 4. Provenance exports (P1-4) — required

**Procedure**

1. Confirm `build/resources/main/utd_build_provenance.properties` exists and contains `git.commit`
   and `utd.version`.
2. Start and stop a session normally.
3. Read `run_start.jsonl`, `build.txt`, `manifest.txt`.

**Pass criteria**

- `run_start.git_commit` is a 40-hex SHA and equals `run_start.provenance.build.git_commit`.
- `build.txt` / `manifest.txt` `git_commit` equals the same value.
- `utd_version` matches the manifest.
- If the manifest is intentionally absent in a dev run, all surfaces consistently report
  `unknown`/`dev` and the report says so.

---

## 5. Cover-sheet semantics (P1-5) — required

**Procedure**

1. Run a session long enough to produce multiple field summaries and at least one region turnover.
2. Parse `cover_sheet.txt` lines:
   - "Regions formed (cumulative)"
   - "Regions active at end"
   - "Average activation (final snapshot)"
   - "Peak activation (session)"
   - "Peak readiness (session)"
   - "Maximum depth (session)"
3. Recompute each from `field_summaries.jsonl` and `region_summary.csv`.

**Pass criteria**

- Cumulative formations ≥ active-at-end regions.
- Session peaks equal the maximum observed in the summaries (within the documented sampling cadence;
  the cover sheet samples at field-summary cadence, so a between-sample spike is not expected to be
  captured — state this explicitly).
- Final-snapshot mean matches the final summary's mean.
- Labels and values agree; no "peak" label carries a final-snapshot value.

---

## 6. Memory config connectivity (P1-2) — optional, controlled

**Purpose:** confirm the fixed mapping is observable, not merely present in source.

**Procedure**

1. CLASS B-style controlled session (override enabled, `substrateGameplayTuningEnabled=true`) with a
   deliberately large `substrateMemoryDecay` (e.g. 10× default) and otherwise default settings.
2. Apply a short memory-forming activity burst, then rest.
3. Observe Memory decay in `field_summaries.jsonl` / substrate snapshots.
4. Repeat with default decay in a separate session of the same schedule.

**Pass criteria**

- The high-decay session decays faster by roughly the configured ratio at comparable `A`/`D`.
- Parameter hash differs only by the intended override; no other coefficient changes.
- The run is labelled CLASS B and never mixed with CLASS A evidence.

**Caution:** this is a tuning-observability test, not a license to change defaults.

---

## 7. S-formation reachability in live play (P2-2) — required for any future tuning

**Question:** under ordinary, non-bursty, sustained activity, do `A ∈ [0.08, 1.0]`, `M ≥ 0.03`,
`D ≥ 0.05`, `burstEwma < 0.04` hold for 120 s?

**Procedure**

1. Use a pre-registered activity script: sustained mining or sustained walking/sprinting in a
   confined area, with no teleporting and no artificial impulse injection.
2. Record raw substrate snapshots for the target chunks at the existing cadence.
3. Recompute from raw fields, not only from summary decisions:
   - stability qualification duration,
   - `A`, `M`, `D`, `burstEwma` at each step,
   - `S` trajectory and stability gate.
4. Report the maximum contiguous qualifying duration and which condition failed first.

**Pass criteria for "live-reachable"**

- A contiguous ≥120 s interval satisfies all four conditions, and `S` rises above neutral in the
  same interval with a closed ledger.

**Outcome handling**

- If reachable: P2-2 is a distribution/gameplay question, not a gate defect. No default change
  without separate authorization.
- If unreachable across several realistic activity regimes: the tuning candidate is confirmed; a
  threshold/default change still requires explicit authorization and a pre-registered target.

**Do not** lower `sStable*` thresholds or `sBurstRateThreshold` to force a pass.

---

## 8. Path eligibility and world mutation (P2-6) — required for any future tuning

**Question:** does sustained asymmetric live movement reach `corridorStrength ≥ 1e-6`, and if so does
the actuator actually mutate the world?

**Procedure**

1. Pre-register a route that produces sustained directional walking (and a sprint variant), avoiding
   symmetry and stationary periods.
2. Capture per-evaluation records with `corridor_strength`, `road_formation_tendency`, intent,
   eligibility, and the full substrate inputs.
3. Independently verify any claimed world mutation by block-diff against a pre-run snapshot of the
   route volume. Eligibility is **not** mutation.
4. Attribute mutation to the specific actuator by tick and chunk; do not attribute mixed
   mining/forestry/movement sessions to one cause.

**Pass criteria**

- `max corridorStrength ≥ 1e-6` during sustained asymmetric movement.
- At least one eligible evaluation.
- Any block change is verified by diff and matches the actuator's logged placement coordinates.

**Guardrails**

- Do not lower `CORRIDOR_STRENGTH_THRESHOLD` or `ROAD_FORMATION_THRESHOLD`.
- Historical Phase 6 evaluations: 75,677, 0 eligible, max CS `3.288e-07`, max road `0.001541`,
  intents only `WANDER`/`EXPLORE`. This is the baseline the new session must beat.

---

## 9. Forestry attribution (P2-7) — required for forestry-specific claims

**Procedure**

1. Run an isolated forestry segment: mature-tree harvesting only, no mining, no path walking in the
   observation volume.
2. Capture perturbations, substrate response, and any world mutation.
3. Repeat with mining-only and movement-only segments of comparable duration.

**Pass criteria**

- Forestry-only effects are distinguishable from the other two segments by chunk and tick.
- No mutation is attributed to forestry without a matching forestry perturbation and actuator log.

**Note:** the historical session mixed all three; Phase 6 does not reclassify it.

---

## 10. Ecology activation (P2-8) — blocked

No procedure is authorized in Phase 6. Region ecology registration remains disabled. Any future
test must be separately authorized, use a disposable world, and pre-register the exact mutations and
the abort condition. Until then, region telemetry and consumers are observed read-only.

---

## 11. Long-horizon dynamics (P2-5) — optional future study

To resolve the F11/F12 open question:

- at least 10,000 s simulated horizon,
- multi-cell geometry,
- symmetric forward/back schedules,
- pre-registered hysteresis criterion (loop area / state separation), not a post-hoc visual claim.

No production change is planned regardless of outcome until a design decision is recorded.

---

## 12. Exit criteria for Phase 6 runtime validation

Phase 6 production corrections are considered runtime-confirmed only when:

- §2, §3, §4, §5 pass on an authorized session;
- evidence is archived under `phase6/` without modifying historical Phase 1–5 artifacts;
- any failed check is reported as failed, with raw records, and the affected claim is downgraded;
- no defaults, thresholds or ecology activation were changed to obtain a pass.
