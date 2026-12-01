# A8 — Differential verification report

Programme: POST_G_COMPLETION_PROGRAMME — Final Engineering Closure
Workstream: A8 (check.txt §11)
Companion document: `A8_EXECUTION_CONTRACTS.md`
Tag discipline: `[SRC]` · `[TEST]` · `[MEASURED]` · `[INFER]` · `[BLOCKED]` · `[RUNTIME-UNVERIFIED]`.

check.txt §11 requires that every production path changed by this programme has a differential test
against the previous implementation or an independently defined reference model — not only
self-consistency tests. This report consolidates that evidence and records, honestly, where it is
weak or absent.

---

## 1. Per-path differential summary

| Changed production path | Reference | Differential evidence | Strength |
| --- | --- | --- | --- |
| D region discovery / resumable rebuild | legacy `runToCompletion()` single-shot walk | `graphLargerThanTheBudgetCompletesAcrossMultipleSlicesAndMatchesSingleShot` (`assertCommitEquals`); harness `equivalent=true` | **STRONG** |
| A7.3 region diagnostics resumable scan | legacy synchronous full-scan (removed in place) | structural + behavioural tests; unchanged aggregation formula | **WEAK** (documented gap) |
| A7.1 wraith candidate rebuild | legacy synchronous full-state rebuild (removed in place) | `WraithSpawnBoundingTest` (cadence, budget, deterministic order) | **WEAK** (documented gap) |
| A6 scheduler budget | n/a (accounting only) | `TickBudgetTest` (non-binding `record` never truncated) | Behaviour-preserving by construction |
| A5 retention engine | legacy TTL `pruneInactive` (still production) | `SubstrateRetentionManagerTest` (lossless, deterministic) | Engine-level; no production change |
| B dirty-candidate integration | full-scan `FULL` reference | `DirtyQueueDivergenceHarness` (7 scenarios × 3 variants) | **STRONG evidence; switch BLOCKED (OD-02)** |
| Global integrated chain | pre-programme AWE-7 digest | `runAwe7Validation` byte-identical digests | **STRONG** (numerically inert) |

Weak-differential rationale and gaps: see `A7_DIFFERENTIAL_TEST_EVIDENCE.md` §2.2–2.3.

---

## 2. Global numerical differential

`[MEASURED]` `./gradlew runAwe7Validation` (current production source):
`checks=38 pass=37 fail=0 not_exercised=1 verdict=PASS integrated_chain=PASS live_minecraft=NOT EXERCISED`.

`analysis/FINAL_PRE_LIVE_CLOSURE/AWE7_ISOLATED_NUMERICAL.csv` sha256
`2d06b18f4bec418dd2a0a9681cb02e111dd61c1ed457809c1e39a07aaae59aba` and `AWE7_ISOLATED_SUMMARY.txt`
sha256 `f4ee705cd7aefb61a9041412b6b5f68ca9af8dce28ee3a1488b49cb25468f0fb` are **byte-identical** to
the pre-programme AWE-7 evidence. This demonstrates the A5/A6/A7 wiring is numerically inert for the
integrated chain the harness exercises.

---

## 3. Representative and adverse conditions (check.txt §11)

| Condition | Exercised by | Status |
| --- | --- | --- |
| Sparse worlds | `DirtyQueueDivergenceHarness` scenario `sparse` | `[MEASURED]` |
| Dense worlds | `DirtyQueueDivergenceHarness` scenario `dense` | `[MEASURED]` |
| High substrate-state cardinality | AWE-8/9 scale campaign 16/64/256/1024 regions (`scale/scaling.csv`) | `[MEASURED]` |
| High dirty-event volume | scenarios `dense`, `repeated` | `[MEASURED]` |
| Rapid disturbance | scenario `repeated` (impulse every 4 steps) | `[MEASURED]` |
| Many regions | scenario `multi_region`; scale campaign | `[MEASURED]` |
| Region merge/split pressure | — | **NOT EXERCISED** (gap) |
| Dormant regions | scenario `dormant`; retention `DORMANT` classification tests | `[MEASURED]`/`[TEST]` |
| Ecological succession transitions | scale metric `active_environment_succession_all_regions` | `[MEASURED]` (headless, not live) |
| Restart and persistence | freeze-semantics / persistence-verifier tests | `[TEST]` (not a differential vs legacy) |
| Queue saturation | — | **NOT EXERCISED** (gap) |
| Interrupted processing | region `abortPendingRegionBuild` tests; `IntegrationEpoch` abort path | `[TEST]` |

`[INFER]` Two adverse conditions are not directly exercised: **region merge/split pressure** and
**queue saturation**. Merge/split semantics are asserted unchanged structurally
(`RegionDiscoveryJobTest.identityAdapterMatchesThePurePredecessorHelper`, region identity rules
frozen) but not stressed under adversarial topology change. Queue saturation is moot while the B
switch is unapplied (the dirty queue is observability-only).

---

## 4. Approved divergence

`[BLOCKED]` The only divergence that would require an owner decision is the dirty-candidate
integration (Workstream B, OD-02). It is **not approved**; the production switch is unapplied. No
other changed path introduces approved divergence (A5/A6/A7 are numerically inert or bounded-activation
with strong differentials where instrumented).

---

## 5. Verdict

`PRE-16` (execution contracts documented) → **PASS** (`A8_EXECUTION_CONTRACTS.md`).

`PRE-17` (differential regression passes or approved divergence recorded) → **PARTIAL**:
- strong differentials: D region discovery, B evidence, global AWE-7 digest;
- two weak differentials with documented gaps: A7.3 diagnostics, A7.1 wraith;
- owner-blocked path: B production switch (OD-02), divergence recorded not approved.

Recorded honestly; not claimed as an unconditional PASS.
