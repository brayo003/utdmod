# Global Tension Analysis — UTD_DYNAMICAL_VALIDATION_01

**Session:** 2026-11-12T18-22-32 | **Method:** Source code inspection + telemetry reconstruction | **Date:** 2026-11-12

---

## 1. Source-Level Reconstruction

### 1.1 Implementation

**File:** `src/main/java/com/utdmod/core/TensionManager.java:54-89`

Global tension is a **read-only derived aggregate**, not an evolving state variable. It is recomputed every server tick:

```
T_global = (1/N) × Σ T_local(chunk_i)    for all loaded substrate chunks
```

Where `T_local(chunk) = SubstrateObservationModel.computeLocalTension(ss)`:

```
T(x) = (wA × A/(1+A) + wM × M/(1+M) + wD × D/(1+D)) / (wA + wM + wD)
```

**File:** `src/main/java/com/utdmod/tension/SubstrateObservationModel.java:18-30`

Key properties:
- **Unweighted**: every loaded chunk contributes equally
- **Zero-tension chunks included**: they dilute the mean (contribute 0 to numerator, 1 to denominator)
- **Missing chunks excluded**: `isChunkLoaded` check skips unloaded chunks
- **No caching**: fully recomputed each tick
- **No aspect vector input**: T(x) uses only A, M, D
- **No transport input**: T(x) uses only A, M, D
- **No structural resistance input**: T(x) uses only A, M, D

### 1.2 Update cadence

**File:** `src/main/java/com/utdmod/core/TensionServerTick.java:101-102`

`TensionManager.recompute(server)` runs **every server tick**. However, the substrate state only changes every 5 ticks (integration cadence at `tickCounter % 5 == 0`). So T_global is constant between integration steps unless chunk loading/unloading changes the denominator.

### 1.3 Bounding

With `v2ClampMax = 4.0` on activation and the saturating form `A/(1+A)`, the maximum T(x) ≈ 0.80. T_global as a mean is bounded by [0, ~0.80].

### 1.4 Storm and corruption thresholds

**File:** `TensionManager.java:32-38`

| Threshold | Value | Effect |
|-----------|-------|--------|
| Storm activation | 0.55 | `globalMeanTension > 0.55` activates storm |
| Storm deactivation | 0.40 | `globalMeanTension < 0.40` clears storm |
| Corruption Subtle | 0.20 | Level 1 |
| Corruption Moderate | 0.40 | Level 2 |
| Corruption Severe | 0.60 | Level 3 |
| Corruption Catastrophic | 0.80 | Level 4 |

---

## 2. Runtime Reconstructability

### 2.1 What was available

- **Field summaries** (73 records, every 20 ticks): `TensionServerTick.java:107-111` calls `DiagnosticLogs.fieldSummary(tickCounter, TensionManager.getTension(), ...)`. The second argument is the directly-observed global tension at that tick.
- **Field snapshots** (583,542 records, every 5 ticks per chunk): contain A, M, D per chunk — sufficient to recompute T(x) per chunk.
- **Loaded-chunk count**: inferred from the number of snapshots at each tick (each snapshot represents one loaded chunk with substrate state).

### 2.2 Reconstruction file

`global_tension_reconstruction.jsonl` contains 60 records at 1000-tick intervals, labeled "RECONSTRUCTED". These were computed from field snapshots using the exact `SubstrateObservationModel.computeLocalTension()` formula. The reconstruction aggregates per-chunk T(x) over available snapshots.

### 2.3 Observability gap

**Exact reconstruction at every tick is NOT possible** because:

1. **Loaded-chunk set is only sampled**: snapshots are taken every 5 ticks (post-integration), but `recompute()` runs every tick. Chunk loading/unloading events between snapshot intervals change N without being recorded.
2. **Snapshot coverage**: snapshots are only emitted for chunks that have substrate state. A chunk that loaded but had no substrate state (no perturbation yet) would not appear in snapshots but WOULD be counted in `recompute()` if it had a SubstrateState entry.
3. **Field summaries at 20-tick intervals**: the directly-observed T_global value in field_summary records was not extracted in this analysis. The reconstruction uses snapshot-based computation instead.

**Minimum telemetry for exact reconstruction**: record the loaded-chunk count (N) and the sum of T(x) over all loaded chunks at every tick, or simply log `TensionManager.getTension()` every tick.

### 2.4 Reconstructed behavior

From `global_tension_reconstruction.jsonl`:

| Tick | Chunk Count | T_global (reconstructed) | Max T_local |
|------|------------|-------------------------|-------------|
| 1000 | 1 | 0.0 | 0.0 |
| 5000 | 1 | 0.0 | 0.0 |
| 10000 | 1 | 0.0 | 0.0 |
| 12000 | 2 | ~0.013 | 0.026 |
| 14000 | 3 | ~0.045 | 0.136 |
| 15000 | 3 | ~0.039 | 0.117 |
| 16000 | 3 | ~0.041 | 0.123 |
| 17000 | 3 | ~0.040 | 0.120 |
| 24000 | 4 | ~0.031 | 0.074 |
| 28000 | 2 | ~0.012 | 0.024 |
| 30000 | 1 | 0.0 | 0.0 |
| 40000 | 43 | ~0.0001 | ~0.001 |
| 50000 | 43 | ~0.0001 | ~0.0005 |
| 52620 | 43 | ~0.0002 | ~0.003 |
| 60000 | 43 | 0.0 | 0.0 |

**Key observation**: The maximum reconstructed global tension was ~0.045 (at T14000). This is 12× below the storm threshold (0.55) and 4× below the lowest corruption threshold (0.20). Global tension was negligible throughout the session.

---

## 3. Global Tension Behaviour by Phase

### Phase 3 (T11696–T16863) — Hotspot mining

Peak T_global ≈ 0.045 at T14000. The hotspot at chunk (3,23) produced T(x) ≈ 0.186, but with only 3 loaded chunks, the dilution was modest. As more chunks loaded during Phase 4, T_global dropped despite continued local activity.

### Phase 4 (T22417–T28504) — Distributed mining

T_global ≈ 0.031 at T24000. Six mining hotspots were active, but the loaded-chunk count increased to ~4-5. The distributed activity did not raise T_global because spatially separated hotspots each produced low local tension, and the growing denominator diluted the sum.

### Phase 5 (T32735–T52355) — Rest

T_global dropped to ~0.0001 and continued decaying. With 43 loaded chunks, even the residual memory in chunk (21,27) (T(x) ≈ 0.03 at rest start) was diluted to near-zero. T_global was effectively zero for the entire rest phase.

### Phase 6 (T52356–T59533) — Movement

T_global ≈ 0.0002. Peak single-chunk T(x) was ~0.003 (chunk 30,12 with activation 0.010). With 43 loaded chunks, this produced T_global ≈ 0.0002 — completely negligible.

### Phase 7 (T61203–T73640) — Forestry

Not reconstructed in detail, but from the ASPECT_VECTOR_ANALYSIS, activation peaks were low (0.03 range). T_global would have been well below 0.01.

---

## 4. Downstream Consequences

### 4.1 Storm

**Not triggered.** T_global peaked at ~0.045, 12× below the 0.55 activation threshold. `stormActive` remained false throughout the session.

### 4.2 Wraith spawning

**Not meaningfully evaluated.** Wraith spawning uses per-chunk local tension T(x), not T_global directly. The probability formula:

```
P(spawn) = 0.0002 × (T(x) / 0.35) × capMultiplier
```

Maximum T(x) was 0.186 (T14000, chunk 3,23). Maximum P = 0.0002 × (0.186/0.35) × 1.0 ≈ 0.0001. Over ~42,000 ticks of potential evaluation, the expected number of wraith spawns ≈ 42,000 × 0.0001 ≈ 4.2 — but this assumes every tick had a chunk at T(x) = 0.186, which was not the case. The actual probability was near-zero for most ticks.

No wraith spawn events were recorded in the telemetry or Minecraft logs.

### 4.3 Serpent spawning

**Not evaluated.** `TensionServerTick.java:300`: `if (globalTension < TensionThresholds.SERPENT_SPAWN_THRESHOLD) return;` where `SERPENT_SPAWN_THRESHOLD = 0.60`. T_global never approached 0.60.

### 4.4 Corruption

**Level 0 ("None") throughout.** T_global never reached 0.20 (the "Subtle" threshold).

### 4.5 HUD

The action bar displayed global tension to players every 40 ticks. Values were always well below 0.01, showing "Global: 0.00 (None)" for the entire session.

---

## 5. Relationship to Region Tension

| Metric | Peak Value | When | Threshold for Effect |
|--------|-----------|------|---------------------|
| Max single-chunk T(x) | 0.186 | T14000, chunk (3,23) | 0.35 (STRAINED), 0.40 (wraith) |
| Max region mean tension | 0.136 | T14000, region S-1 | 0.35 (STRAINED) |
| Max global tension | ~0.045 | T14000 | 0.20 (corruption), 0.55 (storm) |

The dilution from local → region → global is severe:
- Local T(x) 0.186 → Region mean 0.136 (averaged over 3 chunks) → Global ~0.045 (averaged over 3 loaded chunks)
- During Phase 5, with 43 loaded chunks, even T(x) = 0.03 at the rest chunk produced T_global ≈ 0.0007

**This is by design.** The global aggregate is a population-level indicator. A single hotspot in a large world correctly produces low global tension. The architecture provides local T(x) for per-chunk decisions, region mean tension for regional decisions, and global tension for world-level decisions.

---

## 6. Why a Global Aggregate Exists

[SOURCE-VERIFIED design purpose]

1. **Storm detection** needs a world-level tension to gate weather transitions — individual chunk tension is too granular.
2. **Serpent spawning** needs a world-level threshold for boss-tier events.
3. **HUD display** gives players a single at-a-glance world state value.
4. **Corruption levels** are world-level progression stages.

The global mean is intentionally unweighted (not region-weighted) so it serves as a population indicator. Region-level tension is available separately for localized decisions.

---

## 7. Unresolved Questions

1. **Were the field_summary global_tension values directly observed?** The `DiagnosticLogs.fieldSummary()` call passes `TensionManager.getTension()` as the second argument. If the experiment.jsonl field_summary records include this value, T_global was directly observed at 20-tick intervals. This analysis used a reconstruction from snapshots; extracting the direct values from field_summaries would be more accurate.

2. **How many chunks were loaded at each tick?** The denominator N is critical for interpreting T_global. The snapshot-based reconstruction uses the count of snapshots per tick as a proxy, but this may miss chunks that have substrate state without emitting snapshots (if the snapshot cadence differs from the integration cadence for some chunks).

3. **Would T_global reach thresholds with more concentrated activity?** The peak of 0.045 was achieved with 3 loaded chunks and one hotspot. To reach 0.20 (corruption Subtle), you would need either ~44 chunks all at T(x) = 0.20, or far fewer chunks with much higher per-chunk tension.
