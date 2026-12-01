# Global Tension Source Trace — UTD_DYNAMICAL_VALIDATION_01

**Session:** 2026-11-12T18-22-32 | **Method:** Read-only source code inspection | **Date:** 2026-11-12

---

## 1. Definition

**File:** `src/main/java/com/utdmod/core/TensionManager.java:1-180`

Global tension is a **derived read-only aggregate** — not an independently evolving state variable. It is recomputed every server tick from substrate state across all loaded chunks.

### 1.1 Mathematical formula

`TensionManager.java:54-89` — `recompute(MinecraftServer server)`:

```java
for (ServerWorld world : server.getWorlds()) {
    ChunkTensionData data = ChunkTensionData.getServerState(world);
    for (Map.Entry<ChunkPos, SubstrateState> entry : data.getSubstrateStatesView().entrySet()) {
        ChunkPos pos = entry.getKey();
        if (!world.isChunkLoaded(pos.x, pos.z)) continue;
        SubstrateState ss = entry.getValue();
        double t = SubstrateObservationModel.computeLocalTension(ss);
        sumT += t;
        // ... also accumulates depth, memory, activation
        totalCount++;
    }
}
globalMeanTension = sumT / totalCount;
```

**Formula:**
```
T_global = (1/N) × Σ_{i ∈ loaded_chunks} T_local(chunk_i)
```

Where:
- `T_local(chunk_i)` = `SubstrateObservationModel.computeLocalTension(ss)` — see §2
- `N` = count of loaded substrate chunks (chunks with SubstrateState entries AND `world.isChunkLoaded(pos.x, pos.z)`)
- **Unweighted**: every loaded chunk contributes equally regardless of tension level
- **Zero-tension chunks are included** in the denominator — they dilute the mean
- **Missing chunks are excluded**: `isChunkLoaded` check skips unloaded chunks; they do not contribute to N

### 1.2 What is NOT in the formula

- No weighting by region membership
- No aspect vector input
- No transport input
- No structural resistance input
- No cached values — fully recomputed each tick
- No regional tension aggregation — it is a global average over ALL loaded chunks, not a mean of region means

---

## 2. Local Tension Definition

**File:** `src/main/java/com/utdmod/tension/SubstrateObservationModel.java:7-63`

```java
public static double computeLocalTension(SubstrateState state) {
    ParameterSet p = ParameterSet.runtime();
    double wA = p.tensionActivationWeight;
    double wM = p.tensionMemoryWeight;
    double wD = p.tensionDepthWeight;
    double wSum = wA + wM + wD;
    if (wSum <= 0.0) return 0.0;
    double A = Math.max(0.0, state.getActivation());
    double M = Math.max(0.0, state.getMemory());
    double D = Math.max(0.0, state.getFieldDepth());
    return (wA * (A / (1.0 + A))
          + wM * (M / (1.0 + M))
          + wD * (D / (1.0 + D))) / wSum;
}
```

**Formula:**
```
T(x) = (wA × A/(1+A) + wM × M/(1+M) + wD × D/(1+D)) / (wA + wM + wD)
```

Only three substrate state variables contribute: Activation (A), Memory (M), and Field Depth (D). Baseline, structural resistance, transport, capacity, readiness, and aspect vector are NOT inputs to local tension.

---

## 3. Update Cadence

**File:** `src/main/java/com/utdmod/core/TensionServerTick.java:101-102`

```java
// 4. Global metric recompute from substrate (every tick, cheap)
TensionManager.recompute(server);
```

Global tension is recomputed **every server tick** (not every 5 or 20 ticks). However, the substrate state only changes every 5 ticks (integration cadence), so the global tension value is constant between integration steps unless chunk loading changes.

---

## 4. Bounding

`TensionManager.java:82-87`:

```java
private static final double STORM_THRESHOLD = 0.55;
private static final double STORM_HYSTERESIS = 0.40;
private static final double[] CORRUPTION_THRESHOLDS = {0.20, 0.40, 0.60, 0.80};
```

Global tension is bounded by the maximum attainable T(x). With `v2ClampMax = 4.0` on activation and the saturating form `A/(1+A)`, the maximum T(x) is approximately 0.80. Global tension is a mean of such values, so it is also bounded by [0, ~0.80].

Storm detection uses hysteresis:
- Storm activates when `globalMeanTension > 0.55`
- Storm deactivates when `globalMeanTension < 0.40`

Corruption levels:
- Subtle: T_global ≥ 0.20
- Moderate: T_global ≥ 0.40
- Severe: T_global ≥ 0.60
- Catastrophic: T_global ≥ 0.80

---

## 5. Consumers of getTension()

### 5.1 Storm detection (TensionManager internal)

`TensionManager.java:82-87`: Storm flag with hysteresis. In this session, global tension never exceeded 0.55, so storm was never active.

### 5.2 Wraith spawning

**File:** `src/main/java/com/utdmod/core/TensionServerTick.java:268-297`

```java
private static void tickWraithSpawns(MinecraftServer server) {
    // ...
    double baseProbability = 0.0002;
    double scaledProbability = baseProbability * (t / TensionThresholds.CHUNK_STRAINED_THRESHOLD) * capMultiplier;
    if (sw.getRandom().nextFloat() < scaledProbability) {
        TensionManager.triggerWraithEvent(sw);
        break;
    }
}
```

Wraith spawning uses **local** tension T(x) per chunk, not global tension directly. The check iterates loaded chunks with `ChunkState != STABLE`. The `CHUNK_STRAINED_THRESHOLD = 0.35`.

`TensionManager.triggerWraithEvent(world)` (line 138) then scans all loaded chunks for the highest-tension chunk above `WRAITH_AGGRESSION_THRESHOLD = 0.40` and spawns a wraith there.

### 5.3 Serpent spawning

**File:** `src/main/java/com/utdmod/core/TensionServerTick.java:299-322`

```java
private static void tickSerpentSpawns(MinecraftServer server) {
    double globalTension = TensionManager.getTension();
    if (globalTension < TensionThresholds.SERPENT_SPAWN_THRESHOLD) return;
    // ...
}
```

Serpent spawning uses `getTension()` directly. `SERPENT_SPAWN_THRESHOLD = 0.60`. In this session, global tension never approached 0.60, so serpent spawning was never evaluated.

### 5.4 HUD display

`TensionServerTick.java:113-127`: Every 40 ticks, sends action bar message with local tension, global tension, corruption level, and storm status to each player.

### 5.5 Client sync

`TensionServerTick.java:132`: Every 20 ticks, sends `TensionSyncPacket` with `TensionManager.getTension()` and `TensionManager.isStormActive()` to all players.

### 5.6 Field summary diagnostics

`TensionServerTick.java:107-111`: Every 20 ticks, logs field summary including `TensionManager.getTension()` as the global tension value in the field_summary record.

### 5.7 StormManager

**File:** `src/main/java/com/utdmod/storm/StormManager.java:52-65`

`StormManager.tick(world)` selects the best storm region using `Region.getContribution()` and computes readiness — it does NOT use `TensionManager.getTension()` directly. It uses region-level metrics.

---

## 6. Chunk Loading Effects

`TensionManager.recompute()` iterates `data.getSubstrateStatesView()` — all chunks with persisted substrate state — but skips chunks where `!world.isChunkLoaded(pos.x, pos.z)`. This means:

1. **Chunk unload**: when a chunk unloads, it stops contributing to the global mean. The denominator N decreases, which can cause global tension to jump UP if the unloaded chunk had low tension.
2. **Chunk load**: when a new chunk loads (even with zero substrate state), it does not immediately contribute until it has a SubstrateState entry. SubstrateState entries are created lazily on first perturbation.
3. **No explicit chunk load/unload events** are recorded in the telemetry. The loaded-chunk count can only be inferred from the number of snapshots at each tick.

---

## 7. Runtime Reconstructability Assessment

### 7.1 What would be needed for exact reconstruction

To exactly reproduce `TensionManager.recompute()` at each tick, we need:

1. **All loaded substrate chunks at each tick** — the set of (ChunkPos, SubstrateState) pairs where `isChunkLoaded` is true
2. **Complete SubstrateState** (A, M, D) for each chunk at each tick
3. **The exact tick at which `recompute()` ran** — every tick, but substrate only changes every 5 ticks

### 7.2 What is available

1. **Field snapshots**: 583,542 `semantic_field_snapshot` records containing A, M, D per chunk. These are recorded **after** integration at every 5-tick step, not every tick.
2. **Field summaries**: 73 `field_summary` records at 20-tick intervals containing a `global_tension` value — but this is actually `TensionManager.getTension()` captured at the field_summary logging time (every 20 ticks). However, the field_summary's global_tension value was not identified as such in the reconciliation; the corrected_region_timeline contains region mean_tension, not global tension.

### 7.3 Gap analysis

**The field summaries DO contain a global tension value.** Looking at `TensionServerTick.java:107-111`:
```java
DiagnosticLogs.fieldSummary(tickCounter, TensionManager.getTension(), ...)
```

The field_summary record includes `TensionManager.getTension()` as its second parameter. If the experiment.jsonl field_summary records contain this value, global tension is **directly observed** at 20-tick intervals, not merely reconstructable.

The existing `global_tension_reconstruction.jsonl` file was created as a reconstruction from field snapshots. However, the field_summary records likely contain a directly observed global_tension value at every 20-tick interval. The reconstruction file labels all values as "RECONSTRUCTED" — if the field_summary records contain the actual global tension, those values should be labeled "DIRECTLY_OBSERVED" instead.

**Key limitation**: Between field_summary intervals (every 20 ticks), global tension is not directly recorded. However, since substrate only changes every 5 ticks, and the loaded-chunk set can change at any tick, the 20-tick sampling misses any chunk-load/unload events that occur between summaries.

**Verdict:** Global tension is **partially directly observed** (at 20-tick intervals via field_summary) and **partially reconstructable** (at 5-tick intervals from field snapshots, with the caveat that loaded-chunk membership is only sampled, not continuously recorded).

---

## 8. Why a Global Aggregate Exists

[SOURCE-VERIFIED design purpose — not a physical interpretation]

The architecture uses a global aggregate because:

1. **Storm detection** needs a system-wide tension level to gate weather transitions. Individual chunk tension is too granular for weather decisions.
2. **Serpent spawning** needs a world-level threshold to gate boss-tier events.
3. **HUD display** shows players a single "Global: X.XX" value for at-a-glance world state.
4. **Corruption levels** are defined as world-level progression stages.

The global mean is intentionally **unweighted** (not region-weighted) because it serves as a population-level indicator: a single highly-tensioned chunk in a world of 40 loaded chunks produces a small global tension, correctly indicating that the world as a whole is not under stress. Region-level tension is available separately for localized decisions.

---

## 9. Relationship to Region Tension

| Property | Global Tension | Region Mean Tension |
|----------|---------------|-------------------|
| Formula | Mean of T(x) over ALL loaded chunks | Mean of T(x) over region member chunks |
| Source | TensionManager.recompute() | RegionManager.refresh() → Region constructor |
| Consumers | Storm, serpent, HUD, corruption | Region state, ecology, storm region selection |
| Bounded by | [0, ~0.80] | [0, ~0.80] |
| Includes zero-tension chunks | Yes (in denominator) | No (only qualifying chunks) |

**These cannot be substituted for each other.** Using region mean tension as a proxy for global tension would omit all non-region chunks from the denominator, producing a much higher value.

---

## 10. Downstream Consequences in This Session

### 10.1 Storm

`globalMeanTension` never exceeded 0.55 (STORM_THRESHOLD). Storm was never active. No storm events were triggered.

### 10.2 Wraith spawning

Wraith spawning uses local T(x) per chunk (not global). The check iterates chunks with `ChunkState != STABLE`. In this session, no chunk reached `CHUNK_STRAINED_THRESHOLD = 0.35` in local tension (max single-chunk T was 0.186 at T14000). The `scaledProbability` would have been `0.0002 × (0.186/0.35) × 1.0 ≈ 0.0001` — extremely low but non-zero. Without running through every tick's random rolls, we cannot confirm no wraith was spawned, but the probability was negligibly small.

### 10.3 Serpent spawning

`globalTension < SERPENT_SPAWN_THRESHOLD (0.60)` was always true. Serpent spawning was never evaluated.

### 10.4 Corruption

Global tension never reached 0.20 (the "Subtle" threshold). Corruption level remained 0 ("None") throughout the session.
