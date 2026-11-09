# Latest Live Mining Intervention — Source Repair Report

**Input:** `LATEST_LIVE_MINING_RUN_DIAGNOSIS.md` (run `utd-1-mining`, `mining:minecraft:stone:64`,
`final=FAILED reason=intervention timed out`).
**Scope:** Smallest source-level repair for the two diagnosed defects, plus the diagnostics and
regression tests required to make harness outcomes trustworthy.
**Status:** Implementation complete; **build and tests establish implementation correctness only.**
The live defect is **NOT** claimed fixed until the next real Minecraft (SKlauncher) run confirms it.

---

## 1. Root causes fixed

### Defect 1 — client intervention startup was not exception-safe
`HarnessInterventionClient.startIntervention` invoked the Baritone-backed executor
(`mineBlocks(...)` / `applyObjective(...)`) **without an exception boundary**. In the live run a
Baritone `BlockOptionalMeta` constructor threw a `NullPointerException` during
`Reloading ResourceManager: vanilla`. The exception escaped the handler, which was dispatched on the
client thread via `client.execute(...)`; Minecraft's `ThreadExecutor` swallowed it. Consequently the
server never received a terminal report and waited out the full 3600-tick intervention budget.

### Defect 2 — timeout path fabricated a zero and discarded the ledger
On that timeout, `ExperimentHarness` manufactured a synthetic outcome
`FAILED, executed=true, countsAvailable=false, blocksMined=0` and then, on terminalization,
`InterventionBlockLedger.end(interventionId)` released the reservation — so the server-observed
removal evidence (`InterventionBlockLedger`) was destroyed before the record was serialized. The
fabricated zero was then written into `record.json`/`report.md` as if it were a measurement.
`counts_available=false` was set because the *client* failed to report, not because the *server*
lacked a count.

---

## 2. Source files changed

All paths under `/home/lenovo/Git/new_world/src/`.

| File | Change |
|---|---|
| `main/java/com/utdmod/client/research/HarnessInterventionClient.java` | §2 repair: guarded executor startup; correlated terminal `FAILED` on throw; bounded failure detail; test seams; startup/report diagnostics. |
| `main/java/com/utdmod/experiment/harness/InterventionBlockLedger.java` | Added read-only `snapshot(String)` so evidence can be read without ending (releasing) the observation. |
| `main/java/com/utdmod/experiment/harness/HarnessInterventionRunner.java` | Added `abort(long, String)` terminalizing hook (default = cancel + poll). |
| `main/java/com/utdmod/experiment/harness/ClientLinkedHarnessInterventionRunner.java` | §3 repair: `abort(...)` override + `observedOutcome(...)` so all terminal outcomes carry server-observed ledger evidence. |
| `main/java/com/utdmod/experiment/harness/ExperimentHarness.java` | §3 repair: timeout now calls `runner.abort(...)`, preserves the ledger, keeps the timeout as the failure reason; added timeout diagnostic. |
| `main/java/com/utdmod/experiment/harness/HarnessInterventionRegistry.java` | §5: server-side "terminal report received" diagnostic. |
| `main/java/com/utdmod/experiment/harness/HarnessAnalysis.java` | §9: `intervention_completion` now surfaces `intervention_id` and the full `verification` map (report retains ledger evidence). |
| `test/java/com/utdmod/client/research/HarnessInterventionClientTest.java` | New — client startup exception-safety regression tests. |
| `test/java/com/utdmod/experiment/harness/HarnessInterventionTimeoutEvidenceTest.java` | New — timeout/ledger evidence regression tests. |

No other files were modified. (Note: the entire `experiment/harness/` package and the two test
packages are currently untracked in git, so the changes above sit on files that are themselves
uncommitted; there is no git baseline diff for them.)

### Explicitly NOT modified (§7)
`FieldDerivative`, `ParameterSet`, `SpatialStencil`, substrate evolution equations, regional weather
logic, telemetry sampling cadence, and the baseline/observation/recovery phase durations are
untouched. The 3600-tick intervention budget was **not** changed.

---

## 3. State / report behavior — before vs after

### 3.1 Client startup (Defect 1)
| Aspect | Before | After |
|---|---|---|
| Executor `mineBlocks(...)` throw | Exception escaped the handler onto Minecraft's executor and was swallowed | Caught by an exception boundary; **no** exception escapes |
| Protocol report on throw | None (silent) | Correlated terminal `FAILED` for **this** intervention id/experiment id |
| `RUNNING` on a failed start | Possible by omission (no state was resolved) | Impossible: `clearActive()` on failure; `RUNNING` is only emitted from the tick loop while an accepted task is actually active |
| Failure detail | n/a | `executor_startup_failed: <SimpleClassName>[: <message ≤160 chars>]` — **no stack trace**, bounded |
| Stream ordering | n/a | `ACKNOWLEDGED` → (success) stays active / (throw) `FAILED` |

### 3.2 Timeout / terminalization (Defect 2)
| Aspect | Before | After |
|---|---|---|
| Timeout outcome source | Harness-manufactured `blocks_mined=0` | `runner.abort(tick, reason)` → terminal outcome carrying the ledger snapshot |
| `counts_available` on timeout with evidence | `false` (forced) | `true` — the server **did** count |
| `blocks_mined` on timeout with evidence | `0` (fabricated) | actual observed matching removals (e.g. `3`) |
| Ledger lifetime | Ended (released) before serialization | Snapshotted first, then released by `finish(...)` **after** the outcome is built |
| Failure reason | timeout string | timeout string, kept **independent** of the observed count |
| Genuinely no count | reported as `0` + `counts_available=false` | `counts_available=false`, `observed=false`, plus `count_unavailable_reason` (explicit unavailable, not a measured zero) |
| Outcome status vs activity | conflated | separate: a timeout may be `FAILED` **and** report non-zero observed removals |

### 3.3 Serialized record / report
Before, `record.json`'s `outcome` and `report.md`'s `intervention_completion` showed a bare
`blocks_mined=0`. After, both retain:
`status`, `executed`, `counts_available`, `blocks_mined` (observed), `intervention_id`,
`failure_reason` (timeout), and the `verification` map
(`observed`, `block_id`, `blocks_removed`, `requested_block_count`, `verified`, `resulting_state`,
`target_chunk_x/z`, `affected_chunks`, plus `transport_state`/`baritone_available`).

---

## 4. Ledger semantics and timeout semantics

**Ledger (`InterventionBlockLedger`)** — purely observational. It never alters world/substrate state.
It counts only `PlayerBlockBreakEvents.AFTER` removals whose block id **matches** the requested id,
keyed by the owning player. New `snapshot(id)` returns the current `Result` **without** removing the
entry, so a timeout can read evidence before `finish(...)` calls `end(id)`. `snapshot` returns `null`
when no observation is active — this is the **only** signal treated as "no usable count".

**Timeout (`ExperimentHarness.processIntervention`)** — when
`tick - interventionStartTick >= protocol.interventionTicks()`:
1. Build reason `"intervention exceeded <n> ticks without completion"`.
2. Call `runner.abort(tick, reason)`; the runner snapshots the ledger and returns a terminal
   `FAILED` outcome that carries observed evidence.
3. If the runner returns `null` (no runner attached), fall back to a conservative
   `FAILED`/`counts_available=false` outcome — never a fabricated success.
4. Log one correlated `WARN` with `exp/id/tick/reason/observed_removals/counts_available`.
5. Transition the harness to `FAILED`.
The timeout is recorded as the failure reason **independently** of the observed count:

> **Outcome status and observed physical activity are separate facts.** A timed-out intervention is
> `FAILED` even when the ledger proves that mining occurred.

---

## 5. Diagnostics added (§5)

All bounded and correlated (experiment id, intervention id, state, tick where available); none logs
per tick; no player inventory or unrelated private data is emitted.

| Transition | Logger | Level |
|---|---|---|
| intervention request received | `UTDMod-harness-client` | DEBUG |
| executor startup attempted | `UTDMod-harness-client` | DEBUG |
| executor startup succeeded | `UTDMod-harness-client` | DEBUG |
| executor startup threw | `UTDMod-harness-client` | WARN |
| report sent (ACKNOWLEDGED/RUNNING/terminal) | `UTDMod-harness-client` | DEBUG |
| report received (non-terminal) | `UTDMod-harness` | DEBUG |
| **terminal report received server-side** | `UTDMod-harness` | INFO |
| **timeout fired** | `UTDMod-harness` | WARN |

These jointly allow the next live run to distinguish: client startup failure, Baritone task failure,
lost/delayed report, server ledger evidence with a missing terminal report, and a genuine timeout
with no observed mining.

---

## 6. Regression tests added (§6)

`src/test/java/com/utdmod/client/research/HarnessInterventionClientTest.java` (5 tests) — deterministic
fakes, no live Minecraft:
1. `startupExceptionProducesCorrelatedTerminalFailureWithoutEscaping` — §6(1): `mineBlocks` throws →
   `ACKNOWLEDGED` then correlated `FAILED`, no escaped exception, detail tagged
   `executor_startup_failed`, no `"\tat "` stack frames, active state cleared.
2. `startupFailureDoesNotEmitRunning` — §6(2).
3. `successfulStartupAcknowledgesAndStaysActive` — control.
4. `unavailableOperatorIsNeverAcceptedOrRun` — no ACK/RUNNING, no task requested.
5. `startupFailureDetailIsBoundedAndCategoryTagged` — bounded detail.

`src/test/java/com/utdmod/experiment/harness/HarnessInterventionTimeoutEvidenceTest.java` (9 tests) —
`RecordingTransport` fake + `InterventionBlockLedger`:
1. `serverTerminalizesCorrelatedClientStartupFailure` — §6(3).
2. `timeoutPreservesObservedLedgerCountAndRemainsFailed` — §6(4)+§6(6): 3 matching + 1 non-matching
   removal → `FAILED`, `executed=true`, `counts_available=true`, `blocks_mined=3`, `verified=true`.
3. `failedRunnerOutcomeAlsoPreservesLedgerEvidence` — start-timeout path.
4. `timeoutWithGenuinelyUnavailableLedgerDoesNotFabricateZero` — §6(5): `counts_available=false`,
   `observed=false`, `count_unavailable_reason` present.
5. `normalCompletionRequiresAtLeastOneObservedRemoval` — §6(7).
6. `lateReportAfterAbortCannotOverwriteTerminalOutcome` — §6(8).
7. `mismatchedReporterIsRejected` — §6(8).
8. `duplicateTerminalReportCannotOverwriteCompletedOutcome` — §6(8).
9. `serializedRecordAndReportRetainLedgerEvidenceAndTimeoutReason` — §6(9): drives a real
   `ExperimentHarness` past its 20-tick budget and asserts both `record().toMap()` and
   `HarnessAnalysis.analyze(...)` retain `blocks_mined==2`, timeout `failure_reason`, and
   `verification.blocks_removed==2` / `requested_block_count==64`.

New tests: **14** (5 + 9).

---

## 7. Completion criterion (§4)

Unchanged and verified by source inspection + tests. A mining intervention is `COMPLETED` only when
the **server-observed** matching removal count is `> 0` (`ClientLinkedHarnessInterventionRunner.
completedOutcome`: `status = removed > 0 ? COMPLETED : FAILED`). At least one observed matching
removal is required; **not** all 64 requested blocks. Partial mining is represented as partial
observed activity, never promoted to completed; instantiation, acknowledgement, pathfinding,
perturbation emission, or partial removal do not by themselves constitute success.

---

## 8. Verification results (§8)

### Tests
`./gradlew test --console=plain` → **BUILD SUCCESSFUL**

```
tests=511 failures=0 errors=0 skipped=0
TEST-...HarnessInterventionTimeoutEvidenceTest.xml  tests=9  failures=0
TEST-...HarnessInterventionClientTest.xml           tests=5  failures=0
TEST-...ClientLinkedHarnessInterventionRunnerTest.xml tests=15 failures=0
TEST-...HarnessInterventionRegistryTest.xml         tests=9  failures=0
```

### Build
`./gradlew build --console=plain` → **BUILD SUCCESSFUL** (10 actionable tasks, `remapJar`/`assemble`/
`build` executed). Only the 8 pre-existing mixin warnings were emitted.

### Artifacts
| Artifact | Path | SHA-256 |
|---|---|---|
| Mod JAR | `build/libs/utdmod-1.3.jar` | `76835f04bf73bf6aaae9a884136f07817f6746a3b24eacef31ba16ab121c5930` |
| Sources JAR | `build/libs/utdmod-1.3-sources.jar` | `273efc04c14ebd54b7dd9ea85e1c67dc19a1dcab24648a49c715cb97c0be5e28` |

---

## 9. Remaining limitations

- **Live behavior unconfirmed.** The startup `NullPointerException` path is now handled, but whether
  Baritone actually starts (i.e. `BlockOptionalMeta` succeeds) under a real resource reload is a
  runtime fact not provable headlessly. The next live run must confirm.
- **Client-side root cause not eliminated.** The repair converts an escaping exception into a
  correlated `FAILED`; it does not fix Baritone's `BlockOptionalMeta` initialization. If Baritone
  keeps throwing, the harness will now fail fast with a truthful `FAILED` instead of a silent 3600-tick
  timeout — better, but still a failure.
- **LEDGER `snapshot` vs `end` race.** `snapshot` reads under the `Active` lock while `end` removes the
  map entry; the outcome is built before `finish(...)` calls `end`, so this is safe in the single
  harness-thread terminalization path, but it is not a general concurrency guarantee.
- **`record.json` size.** The full run record remains large (~1.8 MB); the added `verification` map is
  small and bounded.
- Other pre-existing, out-of-scope issues noted during reconnaissance (e.g. `ExperimentHarness`
  hardcoded `blocks_mined=0` on other timeout paths, telemetry-dir metadata gaps) were not changed
  beyond the timeout path described here.

---

## 10. Exact live-test procedure for the next SKlauncher run

1. Replace `/home/lenovo/.minecraft/instances/utd/mods/utdmod-1.3.jar` with the freshly built
   `build/libs/utdmod-1.3.jar` and record its SHA-256
   (`76835f04bf73bf6aaae9a884136f07817f6746a3b24eacef31ba16ab121c5930`).
2. Launch the `utd` SKlauncher instance (Minecraft 1.20.4, Fabric Loader 0.18.1, Fabric API
   0.97.3+1.20.4, Baritone `baritone-api-fabric-1.10.7.jar`).
3. Fresh world, seed per protocol; run `/utdexp reset`; join with the test player.
4. Start a MINING harness run targeting a stone chunk with a known requested count (e.g. 64), the
   standard budgets (baseline 1200 / intervention 3600 / observation 1200 / recovery 3600).
5. Confirm the terminal outcome is reached **before** the 3600-tick budget, and that `report.md`
   reports a truthful `intervention_completion` (`status`, `counts_available`, observed
   `blocks_mined`, `intervention_id`, any `failure_reason`, and the `verification` map).
6. Grep `latest.log` for the diagnostics to classify the run:
   - `harness executor startup threw` → client startup failure (Baritone still throws).
   - `harness executor startup succeeded` then no `harness terminal report received` → lost/delayed report.
   - `harness terminal report received ... state=COMPLETED` with observed removals → healthy path.
   - `harness intervention timeout` with `observed_removals>0` → ledger evidence preserved with a
     missing terminal report (the exact live defect, now surfaced truthfully).
   - `harness intervention timeout` with `observed_removals=0` → genuine no-mining timeout.
7. Preserve the run dir (`logs/utd_harness/<experiment>/`) and `latest.log` for comparison against
   this report.

**Only after this run shows either a truthful terminal `COMPLETED` or a truthful correlated `FAILED`
with preserved ledger evidence (rather than a silent 3600-tick timeout with `blocks_mined=0`) may the
live defect be declared fixed.**
