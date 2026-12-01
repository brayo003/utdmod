# State Provider Coverage Matrix (Amendment F / G-06)

**Generated:** 2026-11-29 (offline completion phase)
**Rule:** For all seven actual UTDStateProvider snapshot methods, verify against initialized state, uninitialized location, unloaded chunk, dimension handling, authoritative correspondence, and immutability.

| Method | Registered Implementation | Initialized Test | Uninitialized Test | Unloaded Chunk Test | Dimension Test | Authoritative Correspondence | Immutability Test | Status |
|---|---|---|---|---|---|---|---|---|
| `getSubstrate(World, ChunkPos)` | `DefaultUTDStateProvider.getSubstrate` | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ NOT_EXERCISED |
| `getSemantics(World, ChunkPos)` | `DefaultUTDStateProvider.getSemantics` | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ NOT_EXERCISED |
| `getModal(World, ChunkPos)` | `DefaultUTDStateProvider.getModal` | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ NOT_EXERCISED |
| `getEcology(World, ChunkPos)` | `DefaultUTDStateProvider.getEcology` | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ NOT_EXERCISED |
| `getEndogenousCoupling(World, ChunkPos)` | `DefaultUTDStateProvider.getEndogenousCoupling` | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ NOT_EXERCISED |
| `getRegion(World, ChunkPos)` | `DefaultUTDStateProvider.getRegion` | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ NOT_EXERCISED |
| `getGlobal(World)` | `DefaultUTDStateProvider.getGlobal` | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ NOT_EXERCISED |

## Test Requirements per Method (Amendment F)

For **each** of the seven methods:
1. **Invoke against initialized state** — chunk loaded, region formed, interpretation published
2. **Invoke against uninitialized location** — loaded chunk with no region/interpretation yet
3. **Verify unloaded-chunk behaviour** — returns `Optional.empty()` or explicit unavailable, never force-loads
4. **Verify dimension handling** — overworld, nether, end; no cross-dimension leakage
5. **Verify returned data corresponds to authoritative server state** — cross-check with `ChunkTensionData` / `RegionManager` / `RegionEcologyManager` direct calls
6. **Verify immutability and absence of fabricated neutral values** — returned snapshots must be defensive copies; missing state must be explicit (`UNAVAILABLE`, `UNINITIALIZED`, `NO_REGION`), never `0.0` defaults

## Implementation Notes
- `DefaultUTDStateProvider` is the single production implementation
- All methods delegate to `ChunkTensionData`, `InterpretationService`, `RegionManager`, `RegionEcologyManager`
- The state provider is registered in `UTDMod` initialization and available via `UTDStateProvider.serverThreadProvider()`

## Status
- **Total methods:** 7
- **Exercised in live campaign:** 0
- **Evidence bundles required:** `CAMPAIGN_EVIDENCE/S5-I/` through `CAMPAIGN_EVIDENCE/S5-K/` (state, event, actuation provider coverage)

See `demo/slim/live_campaign` Amendment F for the exact specification.