# PHASE 8 EXECUTION BASELINE

**Status:** Complete (execution baseline recorded before any deployment or world interaction)
**Date:** 2026-11-15
**Scope:** Define the exact starting state, permitted tooling, safety constraints, and success
criteria for Phase 8 live-runtime validation of UTD.

Phase 8 moves verification from the Phase 1 reference simulator and headless unit tests to a real
Minecraft 1.20.4 / Fabric server running the **real production JAR**. Every later Phase 8 report
inherits the baseline in this document.

---

## 1. Repository baseline

| Item | Value |
|---|---|
| HEAD (detached, unchanged all phase) | `6a997755b235f5bd84590bc8d583b8cd8560973e` |
| `src/` modifications after Phase 8 start | none |
| Porcelain entry count at Phase 8 start | 265 |
| Porcelain entry count at Phase 8 end | 278 |
| Tracked files modified after start | 1 (`.gitignore`, see §1.1) |

### 1.1 Delta explanation (not a fix, not Phase 8 work)

The +13 porcelain entries are fully accounted for:

| Delta | Count | Origin |
|---|---|---|
| `utd_logs/semantic_telemetry/2026-11-15T16-57-1*/semantic.jsonl` (untracked) | 2 | Test-generated telemetry written by the Gradle test run imported from Phase 7 |
| `.gitignore` (`+archieve/`) | 1 | Pre-existing user edit, mtime 17:04:58, unrelated to UTD code |
| Pre-existing untracked/modified entries already present at baseline | 265 | Phase 1–7 work in progress, left untouched |

No file under `src/` has an mtime after 16:45. No staging, commit, reset, restore, clean, stash,
or history rewrite was performed at any point.

---

## 2. Runtime environment

| Item | Value |
|---|---|
| OS | Linux (host) |
| Java | `/usr/lib/jvm/java-17-openjdk-amd64` (Java 17) |
| Minecraft | 1.20.4 |
| Fabric Loader | 0.18.1 |
| Fabric API (test server) | `0.97.3+1.20.4` (`5c11c93b…`) |
| Production mod JAR | `utdmod-1.3.jar` (`b3c40785…`) — see BUILD_AND_ARTIFACT_VERIFICATION |
| Graphical launcher | SKlauncher, profile `utd`, instance dir `8e3ff0939d294536a42bfd2a900e96e9` |

Only one SKlauncher profile named `utd` exists, so the "multiple plausible instances" stop
condition did not trigger. Verified by directory enumeration before any deployment.

---

## 3. Isolation guarantees

1. **Separate disposable server.** `/tmp/opencode/phase8/server` with its own `world/`,
   `server.properties`, RCON port 25585, game port 25595. Not inside SKlauncher saves.
2. **No user world touched.** Nothing was written to `~/.minecraft/saves` or any instance save
   directory during Phase 8. The instance directory was only touched at
   `instances/utd/mods/utdmod-1.3.jar` (deployment, with backup).
3. **Graphical client never launched.** All automated gameplay was performed by a headless
   test controller (below). Graphical validation remains user-supervised and unstarted.
4. **CLASS D / ecology left deactivated.** `ResearchConfig` ecology mutation paths were not
   enabled. No `/utdres enable` for ecology, no policy-driven world mutation beyond the
   documented actuators already reachable through the production decision path.
5. **No constant tuning.** No production equation, coefficient, threshold, cadence or gameplay
   default was edited to make a scenario pass. A negative result is reported as negative.

---

## 4. Test controller

| Item | Value |
|---|---|
| Driver | Node.js + mineflayer `4.20.1` + mineflayer-pathfinder `2.4.5` |
| File | `evidence/bot_bot.js` (mode-based controller) |
| Modes | `probe`, `minebox`, `diglist`, `walk`, `walkline`, `pace`, `scan`, `tp`, `tpdig`, `hold`, `jump` |
| Server access | RCON via `evidence/rcon.py` (127.0.0.1:25585) |
| Player name | `UTDProbe` |

Justification: Baritone is client-side and requires a graphical client; the research design
requires a real connected player for `ServerPlayerEntity`-gated events. mineflayer is used
strictly as a permitted **test controller**, never as a production dependency. It emits genuine
vanilla protocol packets, so block-break events below are real player breaks, not simulated
substrate calls.

RCON was used only for world setup, observation (`execute if block`, `time query`), and clean
shutdown — never to inject tension or mutate substrate state.

---

## 5. Server configuration (disposable)

| Setting | Value | Rationale |
|---|---|---|
| `view-distance` | 8 | bound integration load |
| `simulation-distance` | 8 | bound load |
| `online-mode` | false | headless controller |
| `allow-nether` | false | not in scope |
| `difficulty` | peaceful | remove mob interference |
| `randomTickSpeed` | 0 | exclude vanilla random ticks from causality |
| `doMobSpawning` | false | remove mob interference |
| spawn point | 200,70,200 | controlled test area |
| `enable-rcon` | true, port 25585 | observation channel |

Spawn chunks around 200,200 remain loaded permanently. Consequence: chunk-unload testing must
use distant chunks (see CHUNK_LIFECYCLE, scenario at 500,500).

---

## 6. Success criteria (fixed before execution)

A Phase 8 claim counts as verified only if:

1. the event originates from a real connected player via the real JAR;
2. the decision is observable in telemetry **and** the world mutation is independently
   confirmed (`execute if block`), not merely logged;
3. the mutation survives a clean save/stop/restart;
4. chunk lifecycle does not fabricate catch-up behaviour;
5. each item is labelled **Tested / Passed / Failed / Blocked / Not attempted**.

A headless result is never reported as graphical validation. A decision is never reported as a
world mutation.

---

## 7. Evidence locations

- Small artefacts: `simulation_lab/reference/phase8_live_validation/evidence/` (20 files, 148 KB).
- Large append-only logs (44 MB console log, 5/108/151 MB `experiment.jsonl`, 3.4/114/167 MB
  `semantic.jsonl`) remain at `/tmp/opencode/phase8/server/…`. Final SHA-256 digests were captured
  **after** the clean `/stop` at 17:50:20, when the files were no longer being appended, and are
  recorded in `evidence/large_evidence_sha256.txt`. The server process is stopped; the disposable
  world is left on disk under `/tmp/opencode/phase8/server/world`.
- Nine copied evidence logs (`build_production*.log`, `mining.log`, `walk.log`, `pace.log`,
  `forestry.log`, `scenario_d*.log`) match the repository's `*.log` ignore rule: they exist on
  disk but will not be picked up by a plain `git add`. Force-add them or rename to `.log.txt` if
  they must be committed.

---

## 8. Baseline verdict

**Passed.** Phase 8 began from a known HEAD, an untouched `src/`, a verified production artifact,
and a fully isolated disposable server. All constraints in §3 were honoured for the duration of
the phase.
