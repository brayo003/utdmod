# BASELINE AND PROVENANCE

Recorded: 2026-12-04  
Campaign: UTD Nonlinear Historical Extent Ledger (E) — implementation and headless validation.

---

## 1. Repository state

- Repository: `/home/lenovo/Git/new_world`
- Active branch: `defect-correction-baseline`
- HEAD commit at campaign start: `a63713e` ("Remove MARL_LEARNING from repository root")
- No branch switch, no reset, no stash. Existing uncommitted owner changes preserved.

## 2. Existing E implementation at campaign start

E was introduced by the prior substrate architecture correction campaign
(`analysis/SUBSTRATE_ARCHITECTURE_CORRECTION_2026-12/`), which added E as a
bounded monotone ledger of cumulative physical disturbance.

**Prior implementation (linear)**

File: `src/main/java/com/utdmod/tension/SubstrateState.java`

```java
double satBlocks = Math.max(1.0, parameters.extentSaturationBlocks);
extentE = Math.min(1.0, extentE + Math.max(0.0, extentAccruedBlocks) / satBlocks);
```

File: `src/main/java/com/utdmod/tension/ParameterSet.java`

```java
public double extentSaturationBlocks = 500.0;
```

**Problem with the linear model at K=500**

Under the linear model, 500 block-equivalents saturates E completely. A ten-stack
(640 blocks) mining session on a fresh chunk pushes E to 1.0 immediately. A
20-block mining session already yields E = 0.04, and 200 blocks yields E = 0.40
— but all further disturbance above 500 blocks carries no information. The model
could not distinguish a half-chunk excavation from total strip-mining.

## 3. Production event pathways

### Mining
`ChunkTensionManager.onBlockMined()` → `data.addPhysicalExtent(pos, 1.0)`  
One block removal = 1.0 block-equivalent. Runs on the server thread for every block
the server observes removed. No double-counting: the production epoch scheduler
calls `consumePendingExtent(pos)` once per integration step.

### Forestry
`ChunkTensionManager.onTreeFelled()` → `data.addPhysicalExtent(pos, matureTree ? 25.0 : 10.0)`  
Mature tree = 25 block-equivalents; young tree = 10. Extent is local to the tree's
chunk (the impulse neighbours the adjacent chunks, but extent is not spread).

### Accumulation flow
```
ChunkTensionManager.onBlockMined / onTreeFelled
  → ChunkTensionData.addPhysicalExtent(pos, blocks)
      → pendingExtentBlocks.merge(pos, blocks, Double::sum)

ProductionEpochScheduler.PreparedStep (every 5-tick cadence)
  → captureExtent(candidates): consumePendingExtent(pos)
  → integrateCopy(..., extentBlocks)
      → SubstrateState.applyUnifiedFieldStep(..., extentAccruedBlocks)
          → E accumulation equation
```

### E → D coupling
`FieldDerivative.computeUnified()` depth ledger:
```java
double ledger = ...
    + parameters.depthLedgerExtentGain * ctx.extent   // 1.5e-4 * E
    + ...;
double dD = ledger * growthFactor - depthDecay + depthDiffusion;
```
D_eq ≈ extentGain × E / (v3FieldDepthDecay + depthSelfDamping) = 1.5e-4 × E / 1.2e-4 ≈ 1.25·E

## 4. NBT persistence

- Contract version: **5** (unchanged from prior campaign)
- Key: `"sExtent"` (double)
- v1–v4 migration: missing key → E = 0.0 (no recorded disturbance — correct default)
- E is clamped to [0.0, 1.0] on load
- No new NBT keys introduced by this campaign

## 5. Existing parameter values at campaign start

| Parameter | Value | Location |
|---|---|---|
| `extentSaturationBlocks` | 500.0 (linear scale) | ParameterSet.java |
| `depthLedgerExtentGain` | 1.5e-4 | ParameterSet.java |
| `memoryFormationThreshold` | 0.012 | ParameterSet.java (prior correction) |
| `v3FieldDepthDecay` | 2.0e-5 | ParameterSet.java |
| `depthSelfDamping` | 1.0e-4 | ParameterSet.java |

## 6. Test baseline

`./gradlew test` on the unmodified working tree: **1536 tests, 2 failures**.

Pre-existing failures (not caused by this campaign, not changed by it):
1. `HarnessInterventionClientTest.successfulStartupAcknowledgesAndStaysActive` — Baritone harness
2. `SuccessionStateTest.serialisedFormIsBoundedScalarsOnly` — succession recovery scalar count

## 7. Preserved owner changes

The following uncommitted owner changes were present at campaign start and are
not modified by this campaign:

| File | Description |
|---|---|
| `client/research/HarnessInterventionClient.java` | Baritone harness client fix |
| `core/TensionServerTick.java` | Amendment A-1: movement impulse scaling |
| `ecology/RegionEcologyManager.java`, `SuccessionModel.java`, `SuccessionState.java` | Recovery latency |
| `experiment/harness/ClientLinkedHarnessInterventionRunner.java` | Harness fix |
