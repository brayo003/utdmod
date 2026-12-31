# Fabric server setup

**Evidence level:** Fabric-server-tested — 80-trial cohort on disposable dedicated server.

---

## Environment

| Component | Version / Value |
|-----------|----------------|
| Java | 17 (`/usr/lib/jvm/java-17-openjdk-amd64`) |
| Fabric Loader | 0.18.1 |
| Minecraft | 1.20.4 |
| Fabric API | 0.97.3+1.20.4 |
| UTD mod artifact | `utdmod-1.4.0-road-ecology.jar` |
| Artifact SHA-256 | See `final_artifact_inventory.sha256` |
| Server directory | `/tmp/utd-marl-phase6e-server` |
| RCON | `localhost:25595` |
| Heap | `-Xmx1G -Xms512M` |

---

## Isolation

The disposable server used a separate directory, separate world names (unique per trial), and a
separate copy of the mod JAR with the config overlay applied by JDK `jar` tool — updating only
the config resource and preserving the rest of the archive byte-for-byte. Archive integrity
checks passed. The normal Minecraft instance and existing experimental world were not accessed.

---

## Artifact overlay procedure

The config overlay was hardened after the first restart exposed the Gson static-init crash:

1. Build the mod: `./gradlew build`
2. Copy the output JAR to the disposable overlay directory
3. Apply phase6e config keys using `jar uf` (JDK jar tool) — config resource only
4. Verify archive integrity with `jar tf` and SHA-256 comparison
5. Place the verified JAR in `/tmp/utd-marl-phase6e-server/mods/`

This procedure ran once per repaired cohort run; all 80 trials used the same artifact.

---

## Boot sequence per trial

1. Write unique `level-name` to `server.properties`
2. Start Fabric server process (JVM flags above)
3. Wait for RCON ready
4. Run spawn → readiness poll → assign → start → episode poll → result sequence
5. Issue `/stop` via RCON
6. Wait for process exit
7. Delete world directory

All 80 iterations completed without server crash or RCON timeout.

---

## Pre-repair failure evidence

The server restart crash (`TaskDTelemetry` Gson init order) is preserved at:
- `simulation_lab/marl_phase6e/results/server_restart_failure_before_fix.log`
- `simulation_lab/marl_phase6e/results/server_restart_failure_before_fix.txt`

The fix and regression check are documented in `PHASE6E_TELEMETRY_AND_RECOVERY_REPORT.md`.

---

## Evidence classification

| Level | Status |
|-------|--------|
| Implemented | ✓ Isolated launcher and config overlay |
| Compiled | ✓ |
| Unit-tested | ✓ |
| Fabric-server-tested | ✓ 80 trials |
| Causally validated | ✓ |
| Not tested | Renderer (no client); client workflow; live controls |

---

## Evidence locations

- `simulation_lab/marl_phase6e/results/final_artifact_inventory.sha256`
- `simulation_lab/marl_phase6e/results/server_smoke_boot.log`
- `simulation_lab/marl_phase6e/results/server_logs/`
- `simulation_lab/marl_phase6e/results/phase6e_fabric_cohort_run_20261231T013928Z.txt`
