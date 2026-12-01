# Phase 9 — Vanilla Comparison and Soak

**Status:** PASS for the idle-workload comparison; the UTD-vs-vanilla **stress** comparison was
not run and is not claimed.
**Artifact:** `utdmod-1.3.jar`, SHA-256 `afb539853c60a34df1ce1b0bdca074d9540f779d07749ee41993ac4edf31d57a`
**UTD soak:** 2026-11-16 02:15:26–02:50:26 UTC
**Vanilla soak:** 2026-11-16 04:17:11–04:47:15 UTC
**Host:** same machine, same JVM heap settings for both servers.

All values are **[measured]** unless marked **[interpretation]**.

---

## 1. Question

Does the UTD server load — a field integrated every five ticks across loaded chunks, plus
per-tick movement/event bookkeeping — cost measurable tick rate or memory compared with vanilla
1.20.4 on the same world, under the same player workload?

## 2. Method

Both runs used:

- the same world: the Phase 9 UTD world, stopped cleanly and copied to
  `/tmp/opencode/phase9/vanilla/world` for the vanilla run;
- the same `server.properties`: `view-distance=8`, `simulation-distance=8`,
  `sync-chunk-writes=true`, `online-mode=false`, `difficulty=normal`, port `25565`;
- the same persisted gamerules: `doMobSpawning=false`, `randomTickSpeed=0`,
  `doDaylightCycle=false`, `doWeatherCycle=false`, `doFireTick=false`, `keepInventory=true`;
- the same JVM heap: `-Xms1G -Xmx3G`, Java 17;
- the same bot: mineflayer protocol client, creative mode, idle `hold` at the world spawn
  `(404.5, 99, 404.5)`, one player, no movement or block changes.

**UTD run:** 35.5 minutes total. The first 24.5 minutes were the idle `hold 2100` baseline
(02:15:26–02:40:00 UTC). The last ~10.4 minutes added mining stress and a graphical-client launch
*attempt* on the same host. UTD effective TPS is derived from the `[FIELD]tick=N` log line, which is emitted
every 20 ticks; the maximum resolution is therefore 1 s.

**Vanilla run:** a fixed 30-minute idle `hold 1800` (04:17:11–04:47:15 UTC), with no extra
workload. Vanilla effective TPS is derived from `/tick query gametime` samples every 60 s
(`Δgametime / Δwall`) and `/tick query` tick-time percentiles every 60 s. RSS and CPU were sampled
every 10 s from `/proc/<pid>`.

The two TPS methods differ in resolution but measure the same quantity: server ticks per wall
second. Neither is a client-side estimate.

## 3. Results

| Metric | UTD, idle baseline | UTD, full soak | Vanilla, 30 min |
|---|---:|---:|---:|
| Effective TPS | **20.000** | **19.943** | **19.991** |
| Measurement window | 1,474 s | 2,099 s | 1,759 s |
| Tick-time average | not instrumented | not instrumented | **3.86 ms** mean |
| Tick-time P50 | not instrumented | not instrumented | 3.57 ms mean |
| Tick-time P95 | not instrumented | not instrumented | 6.66 ms mean |
| Tick-time P99 | not instrumented | not instrumented | 9.19 ms mean (max 21.9 ms) |
| `Can't keep up!` warnings | 0 in baseline | 3 in soak | **0** |
| Maximum tick-log gap | 2 s | **3 s** | n/a (60 s samples) |
| Process CPU | **25.91%** of one core | — | **20.93%** of one core |
| RSS | **2,182–2,291 MiB** | — | **2,086–2,585 MiB** (mean 2,404) |
| CPU/RSS sample window | 261 s | — | 1,794 s |

### UTD soak warnings

The three `Can't keep up!` lines were:

```
05:40:09  Running 2094ms or 41 ticks behind
05:49:12  Running 2287ms or 45 ticks behind
05:49:54  Running 2035ms or 40 ticks behind
```

The first is at the start of the mining-stress phase. The other two coincide with the first
graphical-client launch attempt on the same host (`sklauncher_phase9.out` starts at 05:48).
**[interpretation]** The two late warnings are most plausibly host CPU contention from the client
JVM, not UTD server work; the timing matches, but causality was not isolated.

The maximum `FIELD` gap in the full soak was 3 s (three occurrences), versus 2 s in the idle
baseline. The 3 s gaps are the same events as the warnings.

### Vanilla first attempt

The first vanilla launch (06:55:23–07:03:17 local) disappeared after about six minutes with no
shutdown line, exception, `hs_err_pid` file, OOM message or kernel log entry; RCON stopped
responding and the process was gone. The second launch (07:16:40–07:48:47 local) completed the
full 30 minutes and stopped cleanly. Only the second run is used as the baseline. The aborted
log is retained as `evidence/logs/vanilla_console_aborted_first_attempt.log`.

**[interpretation]** The silent disappearance is an environment-level event, not a UTD event:
the UTD mod was not loaded in that JVM. It is the same failure signature as the unresolved Phase 8
termination, and it is carried in `PHASE9_REMAINING_GAPS.md`.

## 4. Interpretation

- **Idle tick rate: no UTD penalty measurable at this resolution.** 20.000 vs 19.991 TPS is
  within the 1 s FIELD-cadence resolution.
- **CPU: UTD's sampled idle window used ~5 percentage points more of one core** (25.91% vs
  20.93%). The UTD sample is only 261 s and was taken at the start of the soak; the vanilla sample
  is 1,794 s. The direction is plausible (UTD integrates a field every five ticks), but the
  magnitude is not a controlled estimate.
- **Memory: UTD was not worse.** UTD's 2,182–2,291 MiB sampled range sits inside vanilla's
  2,086–2,585 MiB range. The UTD sample is much shorter, so this is a bounded observation, not a
  leak test.
- **The only TPS dip happened in a phase with extra host load.** UTD reached 19.943 over the full
  soak, but the dip is concentrated in the mining + client-launch window (19.808 effective TPS
  from 05:40:00 to 05:50:25). The vanilla run had no equivalent stress phase; therefore this is
  **not** a vanilla-controlled comparison of stress behaviour.
- **No abnormal termination under UTD.** The UTD server completed its soak and later stop/restart
  cycles; the one silent disappearance in this report happened in the vanilla JVM.

## 5. What is not proven

- Vanilla under the same mining stress and client-launch contention (the stress comparison was not
  run).
- UTD tick-time percentiles (MSPT) — only TPS and log cadence are available in the UTD build.
- UTD heap, GC-pause and allocation behaviour; RSS was sampled for 261 s only.
- Long-run (>1 h) memory stability for either build.

## 6. Gate

| Gate | Verdict |
|---|---|
| Vanilla 1.20.4 baseline measured on the same world and workload | PASS |
| UTD idle TPS matches vanilla within measurement resolution | PASS (20.000 vs 19.991) |
| UTD does not increase memory above the vanilla range | PASS within the sampled windows (UTD sample short) |
| UTD under stress vs vanilla under the same stress | **NOT TESTED** |
| UTD tick-time percentiles available | **NOT TESTED** (not instrumented) |
| No abnormal UTD termination during the soak | PASS (35.5 min; no recurrence) |
| Vanilla first-attempt silent disappearance explained | **UNRESOLVED** (environment-level; second run clean) |

## 7. Evidence

- `evidence/logs/utd_soak_hold.log` (bot, 35.5 min)
- `evidence/logs/utd_soak_proc_samples.txt` (UTD CPU/RSS samples)
- `evidence/logs/vanilla_hold.log` (bot, 30 min)
- `evidence/logs/vanilla_tps_samples.log` (30 × gametime + `/tick query`)
- `evidence/logs/vanilla_proc_samples.txt` (180 × CPU/RSS)
- `evidence/logs/vanilla_console.log` (full second run)
- `evidence/logs/vanilla_console_aborted_first_attempt.log`
- `evidence/reports_meta/utd_soak_derived.txt`
- `evidence/reports_meta/vanilla_soak_derived.txt`
