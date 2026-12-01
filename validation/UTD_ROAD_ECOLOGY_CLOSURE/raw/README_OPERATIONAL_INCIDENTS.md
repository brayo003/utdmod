# Operational incident record — road campaign

These are operational facts about how the gameplay runs were executed. They are recorded
here rather than being silently removed, because they affect which artifacts are authoritative.

## INC-01 — R1 pass 4 chat/path stall (21:15)

`tools/run_road.py` (first driver) completed passes 1–3, then pass 4 stopped at waypoint
`[912,-268]`: Baritone accepted `goto`, but the player did not move within the 150 s budget
(`reason=stuck`), so the driver aborted the run. The ledger entry (`pass 4, ok=false`) and the
snapshot `R1_road_final_world.json` produced at 21:15 belong to that aborted run.

Diagnosis: chat keystroke / path stall of the harness, not a mod defect. The client console
shows `[Baritone] > goto 912 -268` with no follow-up progress.

## INC-02 — continuation overwrote `R1_road_final_world.json`

`tools/run_road2.py` was resumed against the same ledger from `--start-index 5`. It writes
checkpoints and, at the end, `R1_road_final_world.json`. To avoid losing the aborted-run
artifact, the pre-continuation file was copied to:

    raw/SUPERSEDED_R1_road_final_world_aborted_run.json

The canonical `10_ROAD/R1_road_final_world.json` is the end-of-campaign snapshot.

## INC-03 — resumed ledger is a concatenation

`logs/R1_road_ledger.json` contains, in order: baseline entry, passes 1–4 (run 1), the run-1
`R1_road_final`/`done` entries, then passes 5..N and the final `done` entry (run 2). Nothing was
deleted. Analysis uses only the pass entries and the final snapshot; the earlier `done` entry is
superseded by the later one.

## INC-04 — server OOM-killed during R1 continuation (21:29)

The experimental server JVM was killed by the host OOM killer mid-pass-13, with no
application exception in its own log (log ends mid-tick at 21:29:13). Passes 1–12 are complete
and the pass-12 checkpoint snapshot + `save-all flush` (21:28:52) completed before the kill,
so the world save is consistent up to pass 12.

Cause: host memory pressure (7.8 GB total; client + server + desktop ≈ 5.9 GB used, ~0.7 GB
available) with ~3.3 GB swap in use. This is the third kill in the campaign (server 21:02,
client 21:20, server 21:29).

Mitigation applied for the remainder of the campaign (no production code change):
server `-Xms640m -Xmx640m -XX:+UseSerialGC -XX:MaxMetaspaceSize=160m -XX:ReservedCodeCacheSize=64m`;
client `-Xmx640m`, window 854×480, render distance 2, maxFps 10, graphics off.
World already saved; the run resumes at pass 13 against the same world and ledger.
