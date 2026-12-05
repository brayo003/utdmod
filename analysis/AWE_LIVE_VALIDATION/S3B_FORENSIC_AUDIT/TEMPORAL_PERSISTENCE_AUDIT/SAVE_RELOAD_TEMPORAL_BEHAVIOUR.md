# SAVE/RELOAD TEMPORAL BEHAVIOUR
## S3-B Forensic Audit — Phase K

## 1. What persists (source-verified, CONFIRMED)

`ChunkTensionData` is a Minecraft `PersistentState` saved with the world. `writeNbt`
(`ChunkTensionData.java:1055+`) serialises, per chunk:

- All five substrate variables (A, M, D, B, S)
- `transport`, `externalInput`, derived observables, `peakActivation`
- **All auxiliary state**: memoryTimerSeconds, stabilityTimerSeconds, burstEwma,
  activationExposure, flowExposure
- `recentMiningRate`, chunk state classification, contamination level/peak,
  storm flags, traversal exposure, spatial traffic ledger, modal state
- `lastAccessMs` (the TTL clock)

`fromNbt` restores all of the above. **The substrate survives save/reload, chunk
unload/reload, and server restart with full fidelity, including in-progress timers.**
This was previously verified by the project's own persistence audit (`analysis/PHASE_B1_PERSISTENCE_AUDIT.md`)
and is re-confirmed here from source.

## 2. The decay timebase: simulation steps, gated by chunk loading

- Decay/formation run **only inside `integrateAllSubstrateStates`**, which is invoked every
  5 server ticks but **only for loaded chunks** (`world.isChunkLoaded(pos.x, pos.z)` —
  `ChunkTensionData.computeNextSubstrateState`, staging filter at `integrateAllSubstrateStates`).
- **An unloaded chunk does not decay at all.** Its state is frozen exactly as saved.
- Decay is therefore measured in *chunk-loaded simulation steps*, not world time, not
  wall-clock, and not chunk-loaded wall time. There is no catch-up mechanism: no offline
  integration is performed on load.

### Observational evidence (historical campaign)

- Chunk (-47,-3) shows a 30,815-tick telemetry gap (25.7 min wall) during which D
  *continued decaying* — the chunk remained loaded; evaluations alone paused.
- Chunk (-24,-13)'s final records show A and D **frozen** (D declining at ~2.6E-9/step,
  two orders below its loaded decay rate) — consistent with the chunk being unloaded
  while still periodically evaluated. (POSSIBLE→LIKELY: the pause signature matches the
  source semantics exactly, but no unload event is logged.)

**Answer to "does memory decay while chunks are unloaded": NO. Unloaded chunks preserve
their state indefinitely — subject to the TTL deletion boundary below.**

## 3. The TTL boundary: 45 minutes of wall-clock, not game time

`TensionServerTick` (campaign and HEAD, lines 413/434) calls every ~5 min:

```java
chunkData.pruneInactive(45L * 60L * 1000L);   // 45 minutes, wall clock
```

`pruneInactive` (`ChunkTensionData.java:977+`) deletes the entire per-chunk record —
substrate state, memory, timers, everything — for any chunk not *touched* within the
timeout. Touches occur on: integration apply (loaded chunks), any impulse injection,
state/classification reads, modal access. So:

- A **loaded** chunk is touched every 5 ticks → never pruned.
- An **unloaded** chunk stops being touched → its **entire substrate memory is deleted
  45 minutes of wall-clock later** (prune cadence makes this 45–50 min in practice).
- Guards: derived T ≥ 0.35 extends retention to 4 h; contamination level ≥ 1/2 extends
  to 5/6 h. Note T ≥ 0.35 requires STRAINED-level tension, which never occurred
  historically (max observed T from A alone ≈ 0.011); the guard would engage only for
  chunks that had real memory/depth.

**This is the dominant long-term persistence mechanism in the live system, and it is a
deletion boundary, not a decay: a chunk unloaded for 45 minutes of real time loses its
history regardless of in-game time.** In an 88-in-game-day campaign (29.5 h wall), a chunk
left behind by a player is forgotten after 45 min of wall-clock even if the world ages
days in the meantime.

## 4. Restart / downtime / dimension behaviour

- `fromNbt` **preserves the persisted `lastAccessMs`** ("Loading does NOT reset age",
  `ChunkTensionData.java:1210+`). Therefore, after a server restart, a chunk whose saved
  access timestamp is older than 45 min is pruned at the first prune pass (~5 min after
  start). **Downtime counts against the 45-minute TTL.** A server restart after > 45 min
  of downtime silently erases the substrate history of every chunk that is not
  immediately revisited (guards aside).
- Dimension changes: `ChunkTensionData` is per-world (per-dimension); travelling to
  another dimension leaves the origin dimension's chunks untouched (their 45-min TTL
  continues to run).

## 5. Historical campaign evidence for pruning

125 of 266 chunks' trajectories end before tick 1.95M while the run continued to 2.11M
(85 min of wall-clock later) — consistent with chunks going unloaded, frozen, and
subsequently pruned or simply never revisited (LIKELY; prune events themselves are not
logged to the telemetry files available).

## 6. Timebase summary

| Clock | Drives |
|---|---|
| Game ticks (world time) | integration cadence (every 5 ticks, loaded chunks only) |
| Simulation steps | all A/M/D/B/S decay and formation coefficients |
| Wall clock (System.currentTimeMillis) | the 45-min TTL deletion boundary; burst EWMA is step-based, not wall |
| World game time | nothing in the substrate (no catch-up on load) |

**The substrate has no coherent single clock: dynamics run on loaded-steps, deletion runs
on wall-clock, and world-time passes without effect on unloaded chunks.**
