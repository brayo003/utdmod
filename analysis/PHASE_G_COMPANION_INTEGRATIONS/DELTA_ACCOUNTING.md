# Phase G Delta Accounting

## Files added or touched by Phase G

| File | Status | Role |
|------|--------|------|
| `src/main/java/com/utdmod/integration/IntegrationManager.java` | added | companion-free bootstrap (`loadIfPresent`) |
| `src/main/java/com/utdmod/integration/IntegrationSourceRegistry.java` | added | allowed actuation-source set |
| `src/main/java/com/utdmod/integration/UTDIntegrationActuation.java` | added | the single actuation gate |
| `src/main/java/com/utdmod/integration/ActuationRateLimiter.java` | added | bounded per-source/per-chunk limiter |
| `src/main/java/com/utdmod/integration/justquests/` (9 files) | added | JustQuests objectives, rules, driver, command |
| `src/main/java/com/utdmod/integration/scriptor/` (8 files) | added | Scriptor actions, descriptor, subject, config, math |
| `src/main/java/com/utdmod/integration/jade/` (6 files) | added | Jade plugin, server data provider, client tooltip, codec, view, model |
| `src/main/java/com/utdmod/mob/` (6 files) | added | native mob conditioning engine/service/config/metrics/policy |
| `src/test/java/com/utdmod/integration/` (5 files) | added | integration regression tests |
| `src/test/java/com/utdmod/mob/` (6 files) | added | mob regression tests |
| `build.gradle` | modified | companion JARs as `modCompileOnly` (no version changes) |
| `src/main/resources/fabric.mod.json` | modified | `jade` entrypoint + `suggests` block |
| `src/main/java/com/utdmod/UTDMod.java` | modified | integration registration + Scriptor config load |
| `src/main/java/com/utdmod/field/FieldActuatorRegistry.java` | modified | `registeredIds()` / `registeredCount()` |
| `src/test/java/com/utdmod/field/MobBehaviorActuatorTest.java` | modified | +3 registry reachability tests |
| `analysis/PHASE_G_COMPANION_INTEGRATIONS/` | added | this evidence package |

Totals: **33 production additions**, **11 test additions**, **5 modified tracked files**. No other
production or test source file was modified by Phase G.

## Contract-pinned files

None of the Phase G-touched files appears in
`simulation_lab/reference/contract/source_hashes.txt` (35 entries). Phase G therefore adds no new
drift file and changes no already-drifted pinned file. See `REFERENCE_CONTRACT_STATUS.md`.

## Historical evidence pins

- `analysis/AWE7_MANIFEST.sha256` — **24/25 OK**; the single `build.gradle` entry differs because
  Phase G modifies the build to declare the companion JARs. No AWE-7 evidence file was rewritten.
- `analysis/AWE8_VALIDATION/AWE8_MANIFEST.sha256` — **22/22 OK** (AWE-8 verdict remains FAIL).
- `analysis/AWE9_VALIDATION/AWE9_MANIFEST.sha256` — **29/29 OK** (AWE-9 verdict remains INCOMPLETE).
- A1 (12), A2 (14), A3 (10), A4 (10), E (11) manifests — all OK.

The Phase G release artefact additionally drifts the root `build.gradle` entry in the AWE-7 manifest;
this is documented, expected, and does not alter any verdict.

## Baseline caveat

The working tree was already heavily dirty before Phase G (188 unstaged tracked modifications, 9,143
untracked files). The 33 new production files and 11 new test files are additions with no prior
baseline. Of the 5 modified tracked files, `UTDMod.java` and `FieldActuatorRegistry.java` already
carried uncommitted changes from earlier phases, so Phase G does not claim a reverse-edit hash against
them.

Phase G's behavioural delta is bounded by:

1. the integration/mob contract in `PHASE_G_REPORT.md` §B–F;
2. the new tests in `PHASE_G_REPORT.md` §C–F (11 new classes; `MobBehaviorActuatorTest` extended);
3. the clean full build and green suite (1,305 / 0 / 0 / 0);
4. the packaged JAR carrying the `jade` entrypoint with no nested companion JARs;
5. the unchanged AWE-7 deterministic digest carried forward from Phase F.

## Behavioural delta summary

Unchanged:

- all ecology/substrate coefficients, thresholds, equations and semantics (no pinned drift file
  touched);
- A1 boundary, A2 epoch/queue, A3 discovery job, A4 selection cursor behaviour;
- persistence schema and cadence; region-step settings and scheduling;
- the `UTDEnvironmentApi` and `UTDStateProvider` surfaces;
- AWE-7/AWE-8/AWE-9 verdicts.

Changed (additive, optional, gated):

- a companion-free integration layer (actuation gate, source registry, rate limiter, bootstrap);
- optional JustQuests / Scriptor / Jade integrations that load only when the companion is present;
- a bounded native mob-conditioning subsystem;
- build metadata (`build.gradle`, `fabric.mod.json`) declaring the companions as optional.

## Historical work not claimed

AWE-7/AWE-8/AWE-9 campaigns and Phases A1/A2/A3/A4/E/F are not Phase G work. Their evidence
directories and manifests were read-only for this phase. Pre-existing dirty files elsewhere in the
working tree are also not Phase G work. The reference contract drift is pre-existing (see
`REFERENCE_CONTRACT_STATUS.md`) and is **not** attributed to Phase G.
