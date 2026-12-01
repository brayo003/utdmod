# Incremental global substrate metrics

## Change

`TensionManager.recompute` previously traversed every substrate state each server tick. It now only publishes values from maintained sums, counts, and ordered frequency maps. Per-state contributions comprise local tension, depth, memory, activation, and active-threshold membership. Additive aggregates use deltas; max tension and max depth use `TreeMap<Double,Integer>` multiplicities so removal remains exact without a global rescan.

`SubstrateState` now has a transient mutation callback. `ChunkTensionData` binds it to its owning loaded state and applies deltas on state creation, integrated-state replacement, restore while bound, chunk load/unload, and TTL pruning. The callback is not serialized. `TensionServerTick` still publishes hysteresis and corruption state once per tick, preserving their tick-boundary behavior. World instances retain separate contribution maps while the aggregate remains cross-world, matching the previous global aggregation scope.

## Validation

`IncrementalGlobalMetricsTest` compares aggregate means, variance, maxima and active fraction to a direct reference calculation across 128 states, then checks replacement and removal. It also checks repeated replacement and that detached snapshot copies do not notify the live owner. Numerical comparison tolerance: `1e-12`; max values and count-derived membership are checked with the same tolerance.

The complete Gradle suite passed: **1,137 tests, 0 failures, 0 errors, 0 skipped**. AWE-7 replay digest remained `a0163ec5cbe98a2f106b25f8ea473041982ab369d88b826e9486f76843e1810f`.

## Limitations

- This change removes the global metric reduction from the tick path, but no production runtime trace was collected.
- The aggregate update path is expected to run on the Minecraft server thread. No cross-thread mutation contract was added.
- Although each `ChunkTensionData` owns its own contribution map and the global aggregate combines worlds, the new unit tests do not instantiate multiple `ServerWorld` instances or exercise real chunk lifecycle callbacks across dimensions.
- Metrics remain incrementally maintained without a reconciliation scan. If external code mutates a state outside the controlled `SubstrateState` mutation methods or a future state insertion bypasses `ChunkTensionData`, it can desynchronize the aggregate. Current source search found map writes only in `ChunkTensionData`; future callers must preserve this contract.
- Floating-point summation order differs from a fresh `HashMap` traversal; the differential test documents a strict `1e-12` tolerance. No mathematical metric definition was changed.
- Static aggregate state is reset on server shutdown. Multiple concurrently running server instances in one JVM are not supported or tested.

**Result:** incremental metric subsystem validated in unit/reference tests; full AWE-9 scheduler gate remains open.
