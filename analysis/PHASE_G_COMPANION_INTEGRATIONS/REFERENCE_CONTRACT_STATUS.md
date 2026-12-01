# Reference Contract Status — Phase G

## What the pinned contract is

`simulation_lab/reference/contract/source_hashes.txt` pins **35** production sources. Every
`ContractVerifier`-gated harness (the `verifyPhase3*` tasks and the parity harnesses) verifies the
pin before running and, on any mismatch, refuses to run (non-zero exit). The manifest is regenerated
only by the dedicated, separately authorized `refreshReferenceContract -PconfirmContractRefresh=true`
task.

## Current state (post Phase G)

Running the pin against the working tree:

```
sha256sum -c simulation_lab/reference/contract/source_hashes.txt
# FAILED: Region.java, RegionManager.java, TensionManager.java, ChunkTensionData.java, SubstrateState.java
```

The **same five** files drift from the pin as before Phase G. Phase G neither adds a drift file nor
changes any already-drifted file.

## Attribution — the drift predates Phase G

The drift is a pre-existing condition of the dirty working tree, **not** introduced by Phase G:

| File | Evidence the drift predates Phase G |
|------|-------------------------------------|
| `ChunkTensionData.java` | pinned unchanged by A2 (`1c85a629…`) yet differs from the contract pin (`bbe7648c…`) → stale before A2 |
| `SubstrateState.java` | pinned unchanged by A2 (`c641f55e…`) yet differs from the contract pin (`b0c11dc6…`) → stale before A2 |
| `RegionManager.java` | A3 post-source pin (`cf33d4f8…`) already differs from the contract pin (`78cf6b17…`) → stale before Phase E; Phase E D2 changed it further |
| `Region.java` | modified by A4 (`getMembershipFingerprint`) → stale before Phase F |
| `TensionManager.java` | already a modified working-tree file before Phase F |

## Phase G's contribution

**None to the pinned contract.** All 33 new production files live under
`src/main/java/com/utdmod/integration/` and `src/main/java/com/utdmod/mob/`; none appears in the pin.
The 5 modified tracked files (`build.gradle`, `fabric.mod.json`, `UTDMod.java`,
`FieldActuatorRegistry.java`, `MobBehaviorActuatorTest.java`) are not pinned sources either. Phase G
therefore introduces no new drift and no change to any already-drifted file.

## AWE-7 harness compilation note

The AWE-7 harness's `reference` source set depends on `sourceSets.main.output` and the main compile
classpath. Its captured `build.gradle` predates the Phase G companion-jar addition, so it cannot
compile the current `src` (which now references companion types) without adopting that build change.
Consequently the AWE-7 harness is not re-runnable as-is against the post-Phase-G tree. This is why
AWE-7 was carried forward from Phase F rather than re-run (see `REPOSITORY_PRESERVATION.md`). The
AWE-7 digest is independent of `ContractVerifier` (`Awe7Evidence` does not call it), so this note
concerns compilation, not the digest's validity.

## What was NOT done

- **No** contract refresh was performed (`refreshReferenceContract` requires explicit authorization).
- **No** `verifyPhase3*` harness was run; they would exit non-zero on the pre-existing drift.
- The drift is recorded here for owner disposition, not silently absorbed.
