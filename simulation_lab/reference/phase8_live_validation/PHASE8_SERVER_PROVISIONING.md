# PHASE 8 SERVER PROVISIONING

**Status:** Passed (with one unresolved external-termination incident, §6)
**Server root:** `/tmp/opencode/phase8/server`
**Endpoint:** game port 25595, RCON 25585, tmux session `utdphase8`

---

## 1. Components and hashes

| Component | Bytes | SHA-256 |
|---|---|---|
| `server.jar` (vanilla 1.20.4) | — | `c03fa6f39daa69ddf413c965a3a83084db746a7a138ce535a693293b5472d363` |
| `fabric-server-launch.jar` | — | `bc6edb5592f00ec4caa6dbd37485fb7c52f623e4a179c29a4931d00f7ad90e0e` |
| `mods/fabric-api-0.97.3+1.20.4.jar` | 2,187,523 | `5c11c93b21e0fbcd83dd11c6059479143f3d422bceac4153c3e55806ba9371f1` |
| `mods/utdmod-1.3.jar` | 2,563,255 | `b3c40785a91254de945ad0ac3fab79020a83cc00809cb0467a5b68a764802c18` |

Vanilla `server.jar` SHA-1 is `8dd1a280…`, the Mojang 1.20.4 digest. Only the production UTD
JAR and Fabric API are present; the reference simulator is **not** on the classpath.

---

## 2. Configuration

| Setting | Value |
|---|---|
| `view-distance` | 8 |
| `simulation-distance` | 8 |
| `online-mode` | false |
| `allow-nether` | false |
| `difficulty` | peaceful |
| `randomTickSpeed` | 0 |
| `doMobSpawning` | false |
| `enable-rcon` | true |
| `rcon.port` | 25585 |
| `rcon.password` | `utdphase8rcon` |
| `server-port` | 25595 |
| level seed | default (fresh `world/`) |
| spawn | 200,70,200 |

Full file: `evidence/server.properties`.

---

## 3. Boot sequence

JVM flags `-Xms1G -Xmx2G`, Java 17, `nogui`.

| Start | Result | Time to `Done` |
|---|---|---|
| 1 — 17:03:00 | Boot | `Done (74.490s)` (cold, world generation + spawn prep) |
| 2 — 17:12:03 | Boot | `Done (26.339s)` |
| 3 — 17:31:54 | Boot | `Done (12.816s)` (warm chunk cache on disk) |

RCON listener came up after each `Done` (`RCON running on 0.0.0.0:25585`). `UTDMod` initialised
on every start and emitted `[FIELD]` lines from the first 100 ticks.

---

## 4. Log cleanliness

**Errors considered non-fatal and known:**

```
No data fixer registered for tension_wraith
No data fixer registered for tension_serpent
```

These are vanilla data-fixer notices for custom entity ids; they do not prevent registration,
spawning configuration, or tick execution. No mixin failure, no registry crash, no missing
dependency, no class-load error occurred on any of the three boots. `handleDisconnection() called
twice` appeared once after a controller disconnect and is a vanilla-side warning, not a UTD fault.

**Telemetry warnings:** none observed for UTD persistence or identity.

---

## 5. Durability arrangement

The server JVM runs inside a detached tmux session:

```
tmux new-session -d -s utdphase8 \
  "cd /tmp/opencode/phase8/server && exec java -Xms1G -Xmx2G -jar fabric-server-launch.jar nogui >> server_console.log 2>&1"
```

This was adopted after an earlier backgrounded JVM was terminated externally (see §6). tmux
survived for the remainder of the phase and the JVM stayed alive across all interactive tool
calls.

---

## 6. Unresolved incident: external termination at 17:10:51

During run 1 the JVM died while the controller was disconnected.

| Observation | Value |
|---|---|
| Timestamp | 17:10:51 |
| Last log line | truncated mid-`[FIELD]` record (no trailing newline) |
| `hs_err_pid*.log` | none |
| OOM / `OutOfMemoryError` | none |
| Java exception / stack trace | none |
| Kernel OOM-killer evidence | none found in the captured logs |
| Subsequent start | clean (`Done (26.339s)`) |

**Cause: undetermined.** No evidence supports an OOM, a mod exception, or a watchdog kill. It is
consistent with an external process termination (session/terminal teardown of the earlier
non-tmux launch), which motivated §5. This is reported as a factual gap, not explained away.

Consequence for persistence: the abrupt death is why run 2 restored from the most recent
autosave rather than from the exact final tick. See SAVE_RESTART_PERSISTENCE §5.

---

## 7. Shutdown

Clean shutdown was exercised deliberately once:

```
/save-all flush   → "Saving the game ... Saved the game"
/stop             → "All dimensions are saved"  (17:31:12 → 17:31:15, ≈3 s)
```

Region files and `level.dat` were written at 17:31:15. This established the baseline for the
clean-restart persistence test.

After all evidence capture the server was stopped a second time, cleanly, at **17:50:20**
(`Saved the game`, `All dimensions are saved`, RCON stopped). The JVM exited, the tmux session was
removed, and the disposable world remains on disk at `/tmp/opencode/phase8/server/world`. Large
evidence digests were taken after this final stop, when the logs were stable.

---

## 8. Verdict

**Passed** for provisioning and operation: correct versions, only the intended mods, three
successful boots, no fatal errors, working RCON, and a clean save/stop cycle. The 17:10:51
termination remains **unexplained** and is carried forward as a gap.
