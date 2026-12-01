# Region Lifecycle Analysis — UTD_DYNAMICAL_VALIDATION_01

**Session:** 2026-11-12T18-22-32 | **Source:** Original full telemetry + production source code

---

## 1. Implementation Summary

[All findings SOURCE-VERIFIED with file:line references]

### Region creation and membership

**File:** `src/main/java/com/utdmod/core/RegionManager.java`

Regions are **rebuilt from scratch every 20 ticks** (TensionServerTick.java:124). The `refresh()` method:

1. Collects "active" chunks: loaded chunks with local tension `T(x) > CHUNK_REGION_FORMATION_THRESHOLD` (TensionThresholds, value = 0.02).
2. Performs BFS flood-fill with 4-connectivity on active chunks — connected components become regions.
3. Assigns sequential IDs from 1 each refresh call. IDs are **ephemeral** — not stored, not persisted to NBT.
4. Inherits age and maturity from the previous refresh's region with maximum chunk overlap (via `previousRegionByChunk` map).

**Key implication:** Region IDs are not persistent identifiers. They are reassigned from 1 upward on every refresh. If the spatial arrangement changes (chunks added/removed), the same ID may map to a different spatial region. This explains the observed "ID reuse."

### Region state transitions

**File:** `src/main/java/com/utdmod/core/Region.java:118-134`

State is computed on demand by `getState()`:
- **ANCIENT**: maturity > 2.25 AND age > 3200 ticks
- **FRACTURED**: meanTension ≥ 0.60 AND chunkCount ≥ 6 AND fracturedChunks ≥ max(1, chunkCount/8)
- **STRAINED**: meanTension ≥ 0.35 OR maturity > 0.5 OR age > 900
- **GROWING**: meanTension ≥ 0.35 OR maturity > 0.34
- **DORMANT**: default (none of above)

**Note:** There is no **RECOVERING** state in the enum. `RegionState.java` defines: DORMANT, GROWING, STRAINED, FRACTURED, ANCIENT. The ExperimentLogger maps GROWING→"recovering" in the field_summary, but no RECOVERING enum value exists.

### Region persistence

Regions are **runtime-only**. Not persisted to NBT. Only the substrate state (A, M, D, B, S, transport, modal) is persisted per chunk. When chunks reload, regions are reconstructed from the loaded substrate state on the next refresh.

### Region destruction

A region ceases to exist when its member chunks fall below the formation threshold (T(x) < 0.02) or when chunks unload. There is no explicit "destruction event" — the region simply doesn't appear in the next refresh's connected components.

---

## 2. Reconstructed Region Timeline

[DIRECTLY OBSERVED from experiment.jsonl field_summary regions array, 21 region records across 73 field_summaries]

| Tick | runtime_id | spatial_track | Centroid | Chunks | State | Mean Tension | Mean Act | Mean Mem |
|------|-----------|---------------|----------|--------|-------|-------------|----------|----------|
| 12000 | 1 | S-1 | (3.0, 23.0) | 1 | DORMANT | 0.0256 | 0.0562 | 0.0 |
| 13000 | 1 | S-1 | (2.667, 23.333) | 3 | DORMANT | 0.0828 | 0.1239 | 0.1089 |
| 14000 | 1 | S-1 | (2.667, 23.333) | 3 | DORMANT | 0.1358 | 0.1857 | 0.2724 |
| 15000 | 1 | S-1 | (2.667, 23.333) | 3 | DORMANT | 0.1171 | 0.0753 | 0.4136 |
| 16000 | 1 | S-1 | (2.667, 23.333) | 3 | DORMANT | 0.1228 | 0.0772 | 0.4489 |
| 17000 | 1 | S-1 | (2.667, 23.333) | 3 | DORMANT | 0.1205 | 0.0462 | 0.5267 |
| 18000 | 1 | S-1 | (2.667, 23.333) | 3 | DORMANT | 0.0969 | 0.0003 | 0.5007 |
| 19000–23000 | 1 | S-1 | (2.667, 23.333) | 3 | DORMANT | 0.079–0.094 | decaying | decaying |
| 24000 | 1 | S-1 | (2.667, 23.333) | 3 | DORMANT | 0.0738 | ~0 | 0.333 |
| 24000 | 2 | S-2 | (9.0, 25.0) | 1 | DORMANT | 0.0203 | 0.0444 | 0.0 |
| 25000 | 1 | S-1 | (2.667, 23.333) | 3 | DORMANT | 0.0690 | ~0 | 0.305 |
| 25000 | 2 | S-2 | (9.0, 25.0) | 1 | DORMANT | 0.0320 | 0.0162 | 0.0827 |
| 26000 | 1 | S-1 | (2.667, 23.333) | 3 | DORMANT | 0.0645 | ~0 | 0.279 |
| 26000 | 2 | S-2 | (9.0, 25.0) | 1 | DORMANT | 0.0204 | 0.0006 | 0.0701 |
| 27000 | 1 | S-1 | (2.667, 23.333) | 3 | DORMANT | 0.0603 | ~0 | 0.256 |
| 28000 | 1 | S-3 (NEW) | (21.0, 27.0) | 1 | DORMANT | 0.0244 | 0.0534 | ~0 |
| 29000 | 1 | S-3 | (21.0, 27.0) | 1 | DORMANT | 0.0203 | 0.0060 | 0.0551 |
| 30000 | — | — | — | 0 | — | — | — | — |

### Spatial track IDs

- **S-1**: Centroid (2.667, 23.333), chunks {(2,23), (3,23), (3,24)}. First T12000, last T27000. Persisted through 15,000 ticks while player was away. Destroyed when T(x) fell below 0.02 for all member chunks.
- **S-2**: Centroid (9.0, 25.0), chunk {(9,25)}. First T24000, last T26000. Destroyed at T27000 after 1,000 ticks (50 seconds) — player had moved to (13,28) mining hotspot.
- **S-3**: Centroid (21.0, 27.0), chunk {(21,27)}. First T28000, last T29000. Short-lived (1,000 ticks). The runtime ID was reused (ID 1) but the spatial track is distinct.

### ID reuse explanation

[SOURCE-VERIFIED] Region IDs are sequential from 1 on each refresh. At T28000, the old S-1 region (chunks near (3,23)) no longer qualified (T(x) < 0.02). A new region formed at (21,27) and was assigned ID 1 because it was the first (and only) connected component. The implementation does not track historical IDs — it has no mechanism to distinguish this from a continuation of the old region.

The `previousRegionByChunk` map (RegionManager.java) matches the new region to the old one based on chunk overlap — but chunks (3,23) and (21,27) have no overlap, so no age/maturity inheritance occurred. The new S-3 region started with age=0, maturity=0.

### Region disappearance timing

Regions disappeared at **T30000**, which is 2,735 ticks **before** the formal rest phase (T32735). The player was still active (moving away from mining area) when regions dissolved. This was caused by local tension dropping below 0.02 in all member chunks, not by chunk unloading.

### Why all regions remained DORMANT

[SOURCE-VERIFIED] DORMANT is the default state. STRAINED requires meanTension ≥ 0.35. The maximum observed region mean_tension was **0.1358** (S-1 at T14000) — well below the 0.35 threshold. GROWING requires meanTension ≥ 0.35 or maturity > 0.34; the maximum maturity was 0.0006 at T12000. No state transition was possible with the observed tension levels.

**This is not a mechanism failure — it is a threshold that was never reached.** The highest single-chunk local tension was 0.186 (T14000, chunk 3,23), but the region mean (averaged over 3 chunks including lower-tension neighbors) was only 0.136.

---

## 3. Unresolved Questions

1. **Would regions reach STRAINED with higher mining intensity?** The mean tension peak of 0.136 is 2.6× below the STRAINED threshold of 0.35. This would require either much higher per-chunk tension or larger regions with uniformly elevated tension.

2. **Does region ID reuse affect downstream consumers?** The ExperimentLogger maps region data to field_summary, and `RegionDiagnosticsManager` has a separate 8×8 grid system. Neither system relies on persistent IDs. However, any external analysis that treats region_id as a persistent identifier would produce incorrect lineage.

3. **Would regions persist longer with the rest phase occurring sooner?** S-1 persisted 15,000 ticks (T12000–T27000) after the player left the hotspot. The 2,735-tick gap between last region observation and rest start is not the cause of region disappearance — T(x) dropped below threshold due to activation decay, not rest.
