# Gameplay protocol

**Evidence level:** Fabric-server-tested (dedicated server launch, RCON, cohort execution).
Client-side protocol steps remain untested — no Minecraft client was started during Phase 6E.

---

## Verified server-side protocol

The dedicated-server launch method from `gameplay_protocol.md` §10.1 was used throughout Phase 6E.

**Server setup:**
- Java 17 (`/usr/lib/jvm/java-17-openjdk-amd64`)
- Fabric Loader 0.18.1 / Minecraft 1.20.4 / Fabric API 0.97.3+1.20.4
- RCON on `localhost:25595`
- Isolated directory: `/tmp/utd-marl-phase6e-server`
- Artifact: `utdmod-1.4.0-road-ecology.jar` — SHA-256 in `final_artifact_inventory.sha256`

**Disposable world procedure:**
- Unique `level-name` per trial (fresh substrate state per episode)
- Same fixed `level-seed` for deterministic terrain
- World deleted after each trial to prevent state carry-over

**RCON command sequence per trial:**
1. `/utdtaskd spawn` — construct and spawn three entities
2. Poll `pending_spawn_ready` until all three UUIDs confirmed live
3. `/utdtaskd assign <trial_id> <condition> <seed>` — persist roles and positions
4. `/utdtaskd start <trial_id>` — arm objective, begin episode
5. Poll for `idle` status (episode complete or interrupted)
6. Read result via RCON or telemetry

This sequence was executed 80 times without failure in the repaired run.

---

## Not tested (client-side protocol)

The following sections of `gameplay_protocol.md` require a Minecraft client and were not
exercised in Phase 6E:

- Client launcher and window focus procedure
- Screenshot procedure
- Player setup and spawn biome requirements
- Fresh-world client-side baseline
- Daylight and weather controls (server commands exist; client visual confirmation not checked)
- Resume-after-client-close procedure
- HUD and overlay rendering

These steps are required for the live experimental campaign. They do not block the headless
Task D validation but must be verified before a live human-observable experiment.

---

## Live experimental world

The existing experimental world and normal Minecraft instance were not accessed, modified, or
read during Phase 6E. The disposable test server used an entirely separate directory and world.

---

## Evidence classification

| Level | Status |
|-------|--------|
| Implemented | ✓ Server launch and RCON protocol |
| Compiled | ✓ |
| Unit-tested | ✓ |
| Fabric-server-tested | ✓ 80-trial cohort |
| Causally validated | ✓ |
| Not tested | All client-side protocol steps |

---

## Evidence locations

- `simulation_lab/marl_phase6e/results/phase6e_fabric_cohort_run_20261231T013928Z.txt`
- `simulation_lab/marl_phase6e/results/server_smoke_rcon.txt`
- `simulation_lab/marl_phase6e/results/single_trial_rcon.txt`
