# Delta Accounting — Separating A1 from Pre-existing Dirty Work

The repository was already dirty when Phase A1 began. In particular, `ChunkTensionData`,
`SubstrateState` and `InterpretationService` contained uncommitted AWE-9 work. A1 must not
claim or absorb that work.

## Method: reverse the A1 edits, then hash

For each previously modified file:

1. Start from the current post-A1 file.
2. Replace each A1 post-edit snippet with its exact pre-A1 snippet, exactly once.
3. Hash the reconstructed pre-A1 content with SHA-256.
4. Compare with the hash recorded by AWE-9 in
   `analysis/AWE9_VALIDATION/FINAL_SOURCE_HASHES.sha256`.

If the reconstructed hash matches the AWE-9 final hash, then every difference between the
AWE-9 baseline and the current file is accounted for by the A1 edits, and nothing else.

## Result

| File | Reconstructed pre-A1 SHA-256 | AWE-9 final SHA-256 | Match |
|---|---|---|---|
| `src/main/java/com/utdmod/tension/ChunkTensionData.java` | `0b85effd548d550b8a4dd11ddf530cf969887c0454741242b8a3f3e5479e7123` | same | **exact** |
| `src/main/java/com/utdmod/tension/SubstrateState.java` | `95d5563964ac9629fb43d3bc86c209e788781936510f9f4fac51f99c1be7ee43` | same | **exact** |
| `src/main/java/com/utdmod/interpretation/InterpretationService.java` | `fd0025e2dae44e62dfbf4df9bf3f42a36ec63f37c558bafeb1b87d03aa9d4608` | same | **exact** |

`src/main/java/com/utdmod/research/ResearchObserver.java` was not included in the AWE-9
source hash set. Its pre-A1 content was reconstructed the same way and hashes to
`7415e524a39903c6ae7daf315529f172411c7929b23ee052cc70575882590230`. Its only A1 change is
the read/creation substitution documented in the inventory.

## A1 edit inventory (exact)

### `ChunkTensionData.java`

- Replaced the field-map field with the boundary.
- Routed `onChunkLoaded` / `onChunkUnloaded` through `markLoaded` / `markUnloaded`.
- Added boundary observation to the metric mutation listener.
- Replaced `getActiveChunkPositions` and `getSubstrateStatesView` exposure.
- Routed `getOrCreateSubstrateState`, `getLocalTension`, candidate collection, integration
  snapshot/apply, pruning, `writeNbt` reads and `fromNbt` restore through the boundary.
- Added observer/version/retention accessors.
- No field equation, coefficient, schema or ordering change.

### `SubstrateState.java`

- `setBaseline` now calls `notifyMutationListener()`.
- No other A1 change. (The file's diff against HEAD also contains pre-existing AWE-9 work.)

### `InterpretationService.java`

- Candidate positions read an existing state instead of creating one.
- No other A1 change. (The file's diff against HEAD also contains pre-existing work.)

### `ResearchObserver.java`

- Enumerated positions read an existing state and skip absent entries.

### New files

- `src/main/java/com/utdmod/tension/SubstrateMutationBoundary.java`
- `src/test/java/com/utdmod/tension/SubstrateMutationBoundaryTest.java`

## Not A1

The working tree also contains pre-existing changes under `assets/`, `bin/`, `demo/`, `docs/`,
`logs/`, `analysis/data/` and elsewhere. A1 neither created nor reverted them. The asset and
`bin/` mtimes predate the A1 session.
