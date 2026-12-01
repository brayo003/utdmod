# POST-G COMPLETION PROGRAMME — Evidence Index & Report

Phase: `POST_G_COMPLETION_PROGRAMME` (follows the completed Phase G).
Scope: headless (no Minecraft launch, no world/instance modification). Owner-authorised live
validation (B-27) remains blocked and out of scope.
Tag legend: `[SRC]` source-verified, `[TEST]` automated-test-verified, `[INFER]` architectural
inference, `[RUNTIME-UNVERIFIED]` not exercised against a live client.

---

## 1. Programme overview

The programme closes the remaining Phase-G follow-ups across six workstreams plus a Stage-0
repository/evidence audit. Companion/integration work is additive only; no UTD simulation
coefficient, equation or threshold was changed, and the AWE-7 deterministic digest is preserved
byte-for-byte.

| Stage | Deliverable | File |
|-------|-------------|------|
| 0 | Repository / evidence audit snapshot | `INITIAL_HEAD.txt`, `INITIAL_GIT_STATUS.txt`, `INITIAL_STAGED_STAT.txt` |
| A | Public API completion (A1 audit, A2/A3 actuation+events, A4 decisions, A5 reference) | `A1_STATE_API_AUDIT.md`, `A2_A3_ACTUATION_AND_EVENTS.md`, `A4_DEFERRED_API_DECISIONS.md`, `A5_API_REFERENCE.md` |
| B | Companion integration verification + isolation tests | `B_COMPANION_INTEGRATION_VERIFICATION.md` |
| C | Bounded-work remediation (C1 discovery, C2 divergence, C4 scans/mobs) | `C1_BOUNDED_REGION_DISCOVERY.md`, `C2_DIRTY_QUEUE_DIVERGENCE.md`, `C4_RECURRING_SCAN_INVENTORY.md`, `C4_WRAITH_SERPENT_BOUNDING.md` |
| G | Determinism, regression, performance, full suite | `G_DETERMINISM_AND_PERFORMANCE.md` |
| D | AWE-9 closure documentation | `D_AWE9_CLOSURE.md` |
| E | Ecological presentation audit (+ tests) | `E_ECOLOGICAL_PRESENTATION_AUDIT.md` |
| F | Integration-wide consistency & isolation audit | `F_INTEGRATION_CONSISTENCY_AUDIT.md` |

Supporting data (CSV): `data/region_bounded_discovery.csv`,
`data/dirty_divergence_summary.csv`, `data/dirty_divergence_timeseries.csv`,
`data/dirty_divergence_performance.csv`.
Isolated AWE-7 re-run artefacts: `AWE7_ISOLATED_SUMMARY.txt`, `AWE7_ISOLATED_NUMERICAL.csv`,
`AWE7_ISOLATED_PERFORMANCE.csv`, `AWE7_ISOLATED_CHAIN.csv`.

---

## 2. Workstream summaries

### Stage 0 — repository / evidence audit `[SRC]`
Pinned the pre-existing working-tree state before any change: HEAD recorded in `INITIAL_HEAD.txt`,
full `git status` in `INITIAL_GIT_STATUS.txt`, staged-entry stat in `INITIAL_STAGED_STAT.txt`. The
pre-existing staged changes were preserved untouched throughout (no reset/clean/stash/checkout/
branch/commit/push).

### A — Public API completion `[SRC]`
- `A1_STATE_API_AUDIT.md` — read-side (`UTDStateProvider`) surface audit.
- `A2_A3_ACTUATION_AND_EVENTS.md` — controlled write (`UTDActuationProvider`) and subscription
  event (`UTDEventProvider`) contracts.
- `A4_DEFERRED_API_DECISIONS.md` — deferred-API decisions D3–D6.
- `A5_API_REFERENCE.md` — consolidated companion API reference.

### B — Companion integration verification `[SRC]` `[TEST]`
Verifies the isolation architecture (reflective bootstrap, `isModLoaded` Throwable guard, dedicated
`jade` entrypoint, `modCompileOnly`) and the per-integration test coverage
(IntegrationManagerTest, IntegrationActuationCoreTest, JustQuestsRuleTest, ScriptorActuationTest,
JadeIntegrationTest, mob suites). Live behaviour is `[RUNTIME-UNVERIFIED]`.
**Test added this workstream:** `IntegrationManagerTest.fullBootstrapIsASafeNoOpWhenNoCompanionIsPresent`.

### C — Bounded-work remediation `[SRC]` `[TEST]`
- `C1_BOUNDED_REGION_DISCOVERY.md` — resumable discovery (`step(nodeBudget, edgeBudget)`; budgets
  4096 nodes / 16384 edges).
- `C2_DIRTY_QUEUE_DIVERGENCE.md` (+ `data/dirty_divergence_*.csv`) — divergence harness.
- `C4_RECURRING_SCAN_INVENTORY.md` — 21-row tick-path scan inventory.
- `C4_WRAITH_SERPENT_BOUNDING.md` — bounded wraith/serpent handling.

### G — Determinism & performance `[TEST]`
`G_DETERMINISM_AND_PERFORMANCE.md`: full suite **170 suites / 1345 tests / 0 failures**; isolated
AWE-7 re-run in `/tmp/opencode/awe7-verify-postg` → checks 38, pass 37, fail 0, not_exercised 1,
verdict **PASS**; digest byte-identical `a0163ec5cbe98a2f106b25f8ea473041982ab369d88b826e9486f76843e1810f`;
`numerical.csv` sha `2d06b18f…`, `SUMMARY.txt` sha `f4ee705c…`. Performance rows recorded
(ns/chunk-step 244,418.311; persistence 131,767.562 ns/write).

### D — AWE-9 closure `[SRC]`
`D_AWE9_CLOSURE.md`: AWE-9 verdict **INCOMPLETE** (unchanged). OD registry reconciled — OD-02/03/04
DECIDED, OD-06 OPEN, OD-09 CONSTRAINT, **OD-01/OD-10 NOT RECOVERED** (owner clarification required,
per the user's decision not to invent definitions). Criteria-movement reconciliation and the
still-unmet criteria list are recorded.

### E — Ecological presentation audit `[SRC]` `[TEST]`
`E_ECOLOGICAL_PRESENTATION_AUDIT.md`: the sole player-facing ecology surface is the Jade tooltip
ecology block; maps the 28 `EcologySnapshot` components to the 5 presented. No production change.
**Test added this workstream:** `JadeIntegrationTest.tooltipStatesUninitializedEcologyExplicitly`.

### F — Integration-wide consistency & isolation `[SRC]` `[TEST]`
`F_INTEGRATION_CONSISTENCY_AUDIT.md`: single non-divergent write path
(`UTDActuationProvider → DefaultUTDActuationProvider → UTDIntegrationActuation → SubstrateEventSink`);
dual-registry mirror + `resyncPublicRegistry()` at `SERVER_STARTED`; optional-dependency isolation;
lifecycle teardown hygiene. Overall **PASS (static + unit)**; only open item is live confirmation
(B-27) `[RUNTIME-UNVERIFIED]`.

---

## 3. Constraints honoured

- No `git reset/clean/stash/checkout/branch/commit/push`; pre-existing dirty tree and staged
  changes preserved. `[SRC]`
- No Minecraft launch, world or instance modification. `[SRC]`
- No simulation coefficient, equation or threshold changed; AWE-7 digest preserved. `[TEST]`
- New evidence isolated to `analysis/POST_G_COMPLETION_PROGRAMME/`; historical evidence dirs
  untouched. `[SRC]`

---

## 4. Verdict

All programme workstreams (Stage 0, A, B, C, D, E, F, G) are complete with a durable evidence
package. The only residual, explicitly out-of-scope item is owner-authorised live validation
(B-27) and the AWE-9 gate, which remains INCOMPLETE by design.

Manifest: `POST_G_MANIFEST.sha256` (SHA-256 of every file in this directory).
Acceptance matrix: `POST_G_ACCEPTANCE.csv`.
