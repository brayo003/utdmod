# Delta Accounting — Phase A2

The repository remains dirty from earlier work: AWE-9 changes were uncommitted before Phase A1,
and A1 added its own boundary and evidence. A2 must be separable from both.

## Method: reverse the A2 edits, then hash

`ChunkTensionData.java` is the only previously existing file A2 modified. Starting from the
post-A2 file, every A2 edit is reversed with an exact string replacement, and the result is hashed.

```
python3 analysis/PHASE_A2_INTEGRATION_EPOCH/reverse_a2.py
```

Reverse steps:

1. remove the A2 field block (`dirtyIntegrationQueue`, epoch id/active/last fields);
2. remove the A2 accessor block (dirty-queue and epoch accessors);
3. restore the pre-A2 `integrateAllSubstrateStates` method verbatim and delete the extracted
   `computeNextSubstrateState` / `applyIntegratedSubstrateState` helpers.

## Result

| Item | Value |
|---|---|
| Reconstructed pre-A2 SHA-256 of `ChunkTensionData.java` | `bddac3afaa69b1234e2eea432f7514f7997fe9fda47198bb83f27f21e932ec01` |
| Phase A1 post-A2 baseline (`PRE_A2_SOURCE_HASHES.sha256`) | `bddac3afaa69b1234e2eea432f7514f7997fe9fda47198bb83f27f21e932ec01` |
| Match | **exact** |

Reproduction output is retained in `REVERSE_EDIT_PROOF.txt`.

This proves that, apart from the A2 edits listed above, `ChunkTensionData.java` is byte-identical
to its Phase A1 state. AWE-9 and A1 work is therefore neither altered nor claimed by A2.

## Files A2 added

- `src/main/java/com/utdmod/tension/IntegrationEpoch.java`
- `src/main/java/com/utdmod/tension/DirtyIntegrationQueue.java`
- `src/test/java/com/utdmod/tension/IntegrationEpochTest.java`
- `src/test/java/com/utdmod/tension/DirtyIntegrationQueueTest.java`

## Files A2 modified

- `src/main/java/com/utdmod/tension/ChunkTensionData.java`

No other source file changed in A2. The mtimes of the other A1 files and of
`SubstrateMutationBoundaryTest` remain at their A1 timestamps.

## Unchanged A1 behaviour relied upon

- `SubstrateMutationBoundary` event model, versioning and retention classification.
- `getSubstrateStatesView()` / `getActiveChunkPositions()` read-only exposure.
- `SubstrateState.setBaseline` listener notification.
- Read-path creation removal in `InterpretationService` and `ResearchObserver`.

## Not A2

Pre-existing dirty material under `assets/`, `bin/`, `demo/`, `docs/`, `logs/`, `analysis/data/`
and elsewhere is untouched and not attributed to A2.
