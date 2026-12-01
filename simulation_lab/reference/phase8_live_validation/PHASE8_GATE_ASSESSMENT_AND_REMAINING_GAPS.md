# PHASE 8 GATE ASSESSMENT AND REMAINING GAPS

**Status:** 12 gates passed, 2 failed/blocked, 1 gate not attempted
**Phase verdict:** Headless runtime validation of the production JAR is complete and evidence-backed.
**Graphical validation:** **not attempted** — remains user-supervised.

---

## 1. Gate checklist

| # | Gate | Requirement | Verdict | Evidence |
|---|---|---|---|---|
| G1 | Build | Fresh production build from current source | **PASS** | `BUILD SUCCESSFUL`, `--rerun-tasks --offline`; BUILD_AND_ARTIFACT_VERIFICATION §1 |
| G2 | Tests | Full suite green, none disabled | **PASS** | 664 tests / 96 classes / 0 failures |
| G3 | Artifact + backup | Hash-verified deploy, restorable backup | **PASS** | `b3c40785…` ×3 copies; `449be72d…` backup ×2 |
| G4 | Server boot | Production JAR only, no fatal errors | **PASS** | 3 boots; only known `No data fixer` warnings; SERVER_PROVISIONING §3–4 |
| G5 | Real player events | Genuine protocol events, not injected | **PASS** | 320 breaks = 320 AFTER = 320 `addMiningTension`; SCENARIO_A §1 |
| G6 | Verified mutations | World asserts, not just decisions | **PASS** | 16/16 ore coords, hay, dirt_path, 2 air; ACTUATOR §2–6 |
| G7 | Negative paths | Actuator must refuse correctly | **PASS** | 4,259 movement-context denials, zero writes; SCENARIO_B §3–4 |
| G8 | Chunk lifecycle | Freeze/resume, no catch-up | **PASS** | 8 gaps 60–1035 ticks, 1–6% drift, identical peaks; CHUNK_LIFECYCLE |
| G9 | Clean restart | Substrate + blocks survive save/stop | **PASS** | sub-percent drift; 14/14 + 6/6 asserts; SAVE_RESTART §2–3 |
| G10 | Regional durability | Identity/history survive restart & unload | **FAIL** | age 955→5; Region 2 vanished; no `PersistentState` in region path |
| G11 | CLASS D / ecology | Not activated | **PASS** | not enabled at any point; no ecology mutation observed |
| G12 | Performance | No visible degradation | **PASS** | 19.89–20.09 TPS idle and loaded; RSS 2.35–2.36 GB; one 830 ms tail |
| G13 | Constants unchanged | No tuning to pass tests | **PASS** | zero `src/` mtime after 16:45; no diff in thresholds/cadence |
| G14 | No new production deps | Part 14 untouched | **PASS** | test controller is Node-side only; `build.gradle` unchanged this phase |
| G15 | Graphical client | Real SKlauncher world check | **NOT ATTEMPTED** | deliberately not launched; requires user supervision |

### 1.1 Gate notes

- **G4:** `No data fixer registered for tension_wraith` / `tension_serpent` are vanilla notices for
  custom entity ids. They do not block registration or ticking; no mixin/registry failure occurred.
- **G5:** This is the distinction Phase 8 exists to make. The reference simulator was not on the
  server classpath, and the counts reconcile exactly across event source, handler, and substrate.
- **G10:** Failing this gate is the correct outcome. Claiming otherwise would be a false pass.
- **G13:** Verified two ways: no `src/` file has an mtime after 16:45, and no threshold value in
  the reports differs from the values in source (`1e-6`, `0.45`, `0.35`/`0.08` hysteresis,
  movement `0.0015`/`0.0022`, ore gate `0.05`, cooldown 600).

---

## 2. Part 14 — external integration (untouched)

- No external API client, mod-integration hook, or third-party library was added to the production
  source set.
- mineflayer / mineflayer-pathfinder exist only in the disposable test harness at
  `/tmp/opencode/phase8/bot`; they are not referenced by Gradle, `fabric.mod.json`, or any class
  under `src/main`.
- `build.gradle` was not modified during Phase 8 (its existing diff is Phase 1 reference-simulator
  work from before this phase).
- Baritone remains a client-side, pre-existing instance mod; it was not exercised or modified.

**Verdict: Part 14 not started, as required.**

---

## 3. Remaining gaps

| Gap | Severity | Detail |
|---|---|---|
| Durable regional identity/history | **High** | No `PersistentState` in `RegionManager` / `RegionEcologyManager` / `RegionHistory`. Age resets, unloaded regions vanish. Reported, not fixed. |
| `firesStarted` / `structuresBuilt` | Medium | No producer in the live path; counters always zero. |
| `sapling_tree` label | Low | Adjacent mature logs are labelled `sapling_tree`; telemetry-fidelity issue only. |
| Autosave-boundary loss | Medium | Abrupt kill restored an autosave ~1,300 ticks old; expected, but loss window is unquantified under normal play. |
| `resource_regeneration` tail | Low | 4/57,025 invocations >10 ms, max 830.7 ms; suspected chunk-load stall, unprofiled. |
| No exploration impulse | Low | Exploration has no perturbation type; only secondary effects are observable. |
| Split/merge identity | Medium | Phase 7 logic is unit-tested but not exercised live in Phase 8. |
| Torch placement unverified | Low | Settlement torch coordinates could not be asserted: the scan region reported 14,196 unloaded blocks and zero matches. Not claimed. |
| 17:10:51 termination | Medium | Cause undetermined (no hs_err, OOM, or exception); mitigated with tmux. |
| Graphical validation | **High** | Not attempted. Headless results cannot substitute for it. |

---

## 4. Constraint compliance

| Constraint | Status |
|---|---|
| No `git reset` / `clean` / `checkout` / `restore` / `stash` | Honoured |
| No staging / commit / history rewrite | Honoured |
| No user world modified | Honoured |
| No JAR replaced without timestamped backup + verified hashes | Honoured |
| CLASS D / ecology not activated | Honoured |
| No equations/coefficients/thresholds/cadence/defaults changed | Honoured |
| Real production JAR, not the simulator | Honoured |
| Gradle run sequentially only | Honoured |
| Disposable server separate from SKlauncher saves | Honoured |
| Graphical client closed | Honoured |
| Runtime claims evidence-backed; decision ≠ mutation | Honoured |
| No production dependencies added | Honoured |

---

## 5. Report index

| Report | Verdict |
|---|---|
| `PHASE8_EXECUTION_BASELINE.md` | Baseline recorded |
| `PHASE8_BUILD_AND_ARTIFACT_VERIFICATION.md` | Passed |
| `PHASE8_DEPLOYMENT_AND_BACKUP.md` | Passed |
| `PHASE8_SERVER_PROVISIONING.md` | Passed (1 unexplained termination) |
| `PHASE8_SCENARIO_A_MINING.md` | Passed |
| `PHASE8_SCENARIO_B_MOVEMENT_PATHS.md` | Tested / negative |
| `PHASE8_SCENARIO_C_FORESTRY.md` | Passed (1 label gap) |
| `PHASE8_SCENARIO_D_EXPLORATION_REGIONS.md` | Passed for formation/dissolution |
| `PHASE8_ACTUATOR_WORLD_MUTATION.md` | Passed / 2 counters blocked |
| `PHASE8_CHUNK_LIFECYCLE.md` | Passed |
| `PHASE8_SAVE_RESTART_PERSISTENCE.md` | Passed (blocks/substrate), failed (regions) |
| `PHASE8_REGIONAL_IDENTITY_RUNTIME.md` | Blocked on durability |
| `PHASE8_PERFORMANCE_OBSERVATION.md` | Passed |
| `PHASE8_GATE_ASSESSMENT_AND_REMAINING_GAPS.md` | This report |

---

## 6. Recommendation

Phase 8 achieved what it could headlessly: the production JAR runs, reacts to real players, mutates
the world through the real decision path, preserves substrate and blocks across a clean restart,
and refuses correctly when gates are unmet. The remaining high-severity item is durable regional
identity/history, which requires an implementation change (a `PersistentState` for region identity
and `RegionHistory`), not more testing.

Graphical validation should be scheduled as a separate, user-supervised session. It must load a
**copy** of a world, not a user save, and should reuse the gate list above with G15 as the only new
entry.
