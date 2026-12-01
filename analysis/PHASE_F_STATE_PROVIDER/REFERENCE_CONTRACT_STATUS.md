# Reference Contract Status — Phase F

## What the pinned contract is

`simulation_lab/reference/contract/source_hashes.txt` pins **35** production sources. Every
`ContractVerifier`-gated harness (the `verifyPhase3*` tasks and the parity harnesses) verifies the
pin before running and, on any mismatch, refuses to run (non-zero exit). The manifest is regenerated
only by the dedicated, separately authorized `refreshReferenceContract -PconfirmContractRefresh=true`
task.

## Current state (post Phase F)

Running the pin against the working tree:

```
sha256sum -c simulation_lab/reference/contract/source_hashes.txt
# FAILED: Region.java, RegionManager.java, TensionManager.java, ChunkTensionData.java, SubstrateState.java
```

The **same five** files drift from the pin as before Phase F. Phase F neither adds a drift file nor
changes any already-drifted file.

## Attribution — the drift predates Phase F

The drift is a pre-existing condition of the dirty working tree, **not** introduced by Phase F:

| File | Evidence the drift predates Phase F |
|------|-------------------------------------|
| `ChunkTensionData.java` | pinned unchanged by A2 (`1c85a629…`) yet differs from the contract pin (`bbe7648c…`) → stale before A2 |
| `SubstrateState.java` | pinned unchanged by A2 (`c641f55e…`) yet differs from the contract pin (`b0c11dc6…`) → stale before A2 |
| `RegionManager.java` | A3 post-source pin (`cf33d4f8…`) already differs from the contract pin (`78cf6b17…`) → stale before Phase E; Phase E D2 changed it further |
| `Region.java` | modified by A4 (`getMembershipFingerprint`) → stale before Phase F |
| `TensionManager.java` | already a modified working-tree file before Phase F |

## Phase F's contribution

**None to the pinned contract.** Of the ten Phase F-touched files, eight are new files under
`src/main/java/com/utdmod/api/` (untracked additions) and one is a test class; none appears in the
pin. The remaining file, `RegionEcologyManager.java`, is **not** a pinned source. Phase F therefore
introduces no new drift and no change to any already-drifted file.

## What was NOT done

- **No** contract refresh was performed (`refreshReferenceContract` requires explicit authorization).
- **No** `verifyPhase3*` harness was run; they would exit non-zero on the pre-existing drift.
- The drift is recorded here for owner disposition, not silently absorbed.

## Consequence

The `verifyPhase3*` reference harnesses are not runnable against the current tree until the contract
is refreshed through the authorized task after the drift is reviewed. This does **not** affect
AWE-7: `Awe7Evidence` (`com.utdmod.ecology.Awe7Evidence`) does not call `ContractVerifier`, so the
AWE-7 deterministic-digest check is contract-independent and was rerun successfully
(see `AWE7_DIGEST_VERIFICATION.txt`).
