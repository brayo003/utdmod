# Harness and Validation Audit

## Executive Summary

**Status:** PARTIALLY_VERIFIED (path corrected, but harness still uses direct block mutation)

The invalid `/utdheadless mine` command has been **removed** from the command surface. The replacement `/utdheadless simulate_mining` correctly calls `ResearchPerturbationBridge.applyMiningPerturbation`, which exercises the same substrate input path as real player mining. However, the `ServerSideMiningRunner` class still exists and still uses direct `world.setBlockState()` mutations without substrate input. The `AutoMiningValidator` is **disabled** in UTDMod registration.

## Source Files

**Commands:**
- `src/main/java/com/utdmod/command/HeadlessTestCommands.java` (204 lines)
- `src/main/java/com/utdmod/command/HarnessCommands.java`
- `src/main/java/com/utdmod/command/ServerConsoleTestCommands.java`

**Harness:**
- `src/main/java/com/utdmod/experiment/harness/ServerSideMiningRunner.java` (160 lines)
- `src/main/java/com/utdmod/experiment/harness/HarnessInterventionRunner.java`
- `src/main/java/com/utdmod/experiment/harness/HarnessInterventionSpec.java`
- `src/main/java/com/utdmod/experiment/harness/HarnessInterventionRegistry.java`
- `src/main/java/com/utdmod/experiment/harness/InterventionBlockLedger.java`
- `src/main/java/com/utdmod/experiment/harness/ExperimentHarnessManager.java`

**Validation:**
- `src/main/java/com/utdmod/validation/AutoMiningValidator.java`

**Networking:**
- `src/main/java/com/utdmod/network/HarnessInterventionRequestPacket.java`
- `src/main/java/com/utdmod/network/HarnessInterventionReportPacket.java`

**Metrics:**
- `src/main/java/com/utdmod/tension/HarnessFieldMetrics.java`
- `src/main/java/com/utdmod/tension/FieldStepContext.java`

## 7.1 Input Authenticity

### utdheadless simulate_mining

**Command:** `/utdheadless simulate_mining [block] [count]`
**Location:** HeadlessTestCommands.java:49-57, 119-186

**Event path:**
```
Command execution
  ↓
ResearchPerturbationBridge.applyMiningPerturbation(world, chunk, pos, player, block)
  ↓
ChunkTensionData.addInstantaneousImpulse(chunk, magnitude)
  ↓
ChunkTensionData.addModalContribution(chunk, aspect, contribution)
  ↓
world.setBlockState(pos, Blocks.AIR)  // AFTER perturbation
```

**Classification:** SYNTHETIC EVENT WITH CORRECT SUBSTRATE PATH
- NOT a genuine player action
- DOES call the correct substrate perturbation method
- Direct block mutation occurs AFTER perturbation

**Evidence:** HeadlessTestCommands.java:165-170

### utdheadless test_ore

**Command:** `/utdheadless test_ore [y]`
**Location:** HeadlessTestCommands.java:44-48, 72-117

**Event path:**
```
Command execution
  ↓
world.setBlockState(pos, diamond_ore)
  ↓
NO substrate perturbation
```

**Classification:** DIRECT WORLD MUTATION (DIAGNOSTIC ONLY)
- No substrate input
- No event path
- Purely visual/manual testing

**Evidence:** HeadlessTestCommands.java:92

### ServerSideMiningRunner

**Class:** ServerSideMiningRunner
**Location:** experiment/harness/ServerSideMiningRunner.java:106-141

**Event path:**
```
executeMining()
  ↓
world.setBlockState(pos, Blocks.AIR)
  ↓
NO substrate perturbation
```

**Classification:** DIRECT WORLD MUTATION (INVALID FOR SUBSTRATE VALIDATION)
- NO substrate perturbation
- NO ResearchPerturbationBridge call
- Direct block mutation only

**Evidence:** ServerSideMiningRunner.java:133

**Comment at line 115-116:** "Simple block breaking without substrate perturbation. Real player mining will trigger the proper event path"

### AutoMiningValidator

**Class:** AutoMiningValidator
**Location:** validation/AutoMiningValidator.java

**Registration:** DISABLED in UTDMod.java:67-68
**Reason:** "bypasses PlayerBlockBreakEvents.AFTER and substrate path"

**Event path:** Uses ServerSideMiningRunner (invalid)

**Classification:** DISABLED (would have been invalid if enabled)

## 7.2 Mining Validation

### Current State

**Invalid command removed:** `/utdheadless mine` - REMOVED
**Replacement command:** `/utdheadless simulate_mining` - ADDED
**AutoMiningValidator:** DISABLED
**ServerSideMiningRunner:** EXISTS BUT NOT REGISTERED

### Correct Path Verification

**Real player mining path:**
```
Player breaks block
  ↓
PlayerBlockBreakEvents.AFTER
  ↓
ResearchPerturbationBridge.applyMiningPerturbation()
  ↓
ChunkTensionData.addInstantaneousImpulse()
  ↓
ChunkTensionData.addModalContribution()
  ↓
Substrate integration
  ↓
Interpretation
  ↓
ResourceRegenerationActuator
  ↓
Ore placement
```

**Simulate_mining path:**
```
Command execution
  ↓
ResearchPerturbationBridge.applyMiningPerturbation()  ← SAME
  ↓
ChunkTensionData.addInstantaneousImpulse()  ← SAME
  ↓
ChunkTensionData.addModalContribution()  ← SAME
  ↓
Substrate integration  ← SAME
  ↓
Interpretation  ← SAME
  ↓
ResourceRegenerationActuator  ← SAME
  ↓
Ore placement  ← SAME
```

**Verdict:** simulate_mining exercises the **SAME substrate input path** as real player mining.

**Evidence:** HeadlessTestCommands.java:165-166

### Missing Stages

**None identified:** simulate_mining path is complete from perturbation to actuator.

### Independent Verification

**Current implementation:** Does NOT independently verify resulting world state
**Verification method:** None (relies on actuator logs)
**World state check:** Not implemented

**Limitation:** No independent verification that ore was actually placed.

## 7.3 Harness Correctness

### Intervention IDs and Correlation

**HarnessInterventionSpec:** Has interventionId field
**HarnessInterventionOutcome:** Has interventionId field
**Correlation:** Matches spec ID to outcome

**Evidence:** HarnessInterventionSpec.java, HarnessInterventionOutcome.java

### Client/Server Synchronization

**Packets:**
- HarnessInterventionRequestPacket (client → server)
- HarnessInterventionReportPacket (server → client)

**Synchronization:** Implemented via Fabric networking
**Evidence:** UTDMod.java:72

### Timeouts

**Implementation:** NOT identified in audit
**Timeout handling:** Not visible in reviewed source

### Duplicate Requests

**Handling:** NOT identified in audit
**Deduplication:** Not visible in reviewed source

### Partial Failures

**Handling:** HarnessInterventionOutcome tracks status
**Status values:** NOT_EXECUTED, IN_PROGRESS, COMPLETED

**Evidence:** HarnessInterventionOutcome.java

### Chunk Coordinates

**Tracking:** ChunkPos field in spec and outcome
**World/dimension:** NOT explicitly tracked (assumes single world)

**Limitation:** No dimension ID tracking.

### World and Dimension Identity

**Tracking:** ServerWorld parameter passed to runners
**Dimension ID:** NOT tracked explicitly
**Multi-world support:** Unclear

**Limitation:** May have ambiguity in multi-world servers.

### Tick and Timestamp Consistency

**Tick tracking:** startTick, currentTick in outcome
**Timestamp:** Not tracked (Minecraft game time used)
**Consistency:** Appears consistent

**Evidence:** HarnessInterventionOutcome.java

### Intervention Ledgers

**Class:** InterventionBlockLedger
**Purpose:** Track block breaks for interventions
**Registration:** UTDMod.java:73-74

**Evidence:** InterventionBlockLedger.java

### Field Metrics

**Class:** HarnessFieldMetrics
**Purpose:** Collect field state during interventions
**Status:** EXISTS but usage not verified in audit

**Evidence:** HarnessFieldMetrics.java

### Report Generation

**Class:** HarnessInterventionReportPacket
**Purpose:** Send intervention outcome to client
**Implementation:** Fabric packet

**Evidence:** HarnessInterventionReportPacket.java

### Cleanup and Isolation

**Cleanup:** ExperimentHarnessManager.register() (UTDMod.java:89)
**Isolation:** Not explicitly verified
**World isolation:** Not implemented (uses actual server world)

**Limitation:** Interventions modify actual world state, not isolated.

## 7.4 Validation Classification

### utdheadless simulate_mining

**Evidence provided:**
- Command execution: YES
- Synthetic intervention: YES
- Genuine Minecraft event: NO
- Substrate response: YES (via correct path)
- Interpretation response: YES
- Actuator invocation: YES
- World mutation: YES (direct block break)
- Independently verified world outcome: NO

**Strongest evidence:** SUBSTRATE_RESPONSE (correct path exercised, but no independent verification)

### utdheadless test_ore

**Evidence provided:**
- Command execution: YES
- Direct world mutation: YES
- Substrate response: NO
- Actuator invocation: NO

**Strongest evidence:** COMMAND_EXECUTION (diagnostic only)

### ServerSideMiningRunner

**Evidence provided:**
- Direct state mutation: YES
- Substrate response: NO
- Event path: NO

**Strongest evidence:** DIRECT_MUTATION (invalid for substrate validation)

### AutoMiningValidator

**Status:** DISABLED
**Would have provided:** DIRECT_MUTATION (invalid)

## 7.5 Harness Integrity Assessment

### Corrections Made

1. **Removed invalid `/utdheadless mine` command**
   - Previous implementation used ServerSideMiningRunner
   - Bypassed PlayerBlockBreakEvents.AFTER
   - Bypassed ResearchPerturbationBridge
   - REMOVED from command surface

2. **Added `/utdheadless simulate_mining` command**
   - Calls ResearchPerturbationBridge.applyMiningPerturbation
   - Exercises same substrate input path as real player mining
   - Clearly labeled "INTEGRATION-TEST ONLY - not real player events"

3. **Disabled AutoMiningValidator**
   - Registration commented out in UTDMod.java
   - Would have used invalid ServerSideMiningRunner
   - Reason documented in comments

**Evidence:** HeadlessTestCommands.java:39-41, UTDMod.java:67-68

### Remaining Issues

1. **ServerSideMiningRunner still exists**
   - Still uses direct world.setBlockState()
   - Still has no substrate perturbation
   - Used by ServerConsoleTestCommands (still registered)
   - Used by AutoMiningValidator (disabled but could be re-enabled)

2. **No independent verification**
   - simulate_mining does not verify world state
   - Relies on actuator logs only
   - No post-execution block state check

3. **No isolation**
   - Interventions modify actual world
   - No test world or sandbox
   - Risk of interfering with live gameplay

## 7.6 Evidence Labels

- **simulate_mining path correctness:** RUNTIME_PATH_VERIFIED
- **test_ore diagnostic:** SOURCE_VERIFIED
- **ServerSideMiningRunner invalidity:** SOURCE_VERIFIED
- **AutoMiningValidator disabled:** SOURCE_VERIFIED
- **Harness networking:** SOURCE_VERIFIED
- **Independent verification:** NOT_IMPLEMENTED
- **World isolation:** NOT_IMPLEMENTED
- **Multi-world support:** NOT_VERIFIED
- **Tick consistency:** SOURCE_VERIFIED
- **Cleanup handling:** PARTIALLY_VERIFIED

## 7.7 Critical Findings

### Positive

1. **Invalid command removed** - `/utdheadless mine` no longer available
2. **Correct path implemented** - simulate_mining uses ResearchPerturbationBridge
3. **Clear labeling** - simulate_mining documented as integration-test only
4. **AutoMiningValidator disabled** - No automatic invalid validation at startup

### Negative

1. **ServerSideMiningRunner still invalid** - Still uses direct mutation without substrate
2. **ServerConsoleTestCommands still uses invalid runner** - Registered command still uses ServerSideMiningRunner
3. **No independent verification** - simulate_mining does not check world state
4. **No isolation** - Interventions modify actual world
5. **No dimension tracking** - Multi-world servers may have ambiguity

### Recommendations

1. **Remove or fix ServerSideMiningRunner** - Either delete or add substrate perturbation
2. **Remove ServerConsoleTestCommands** - If they use invalid runner
3. **Add independent verification** - Check world state after simulate_mining
4. **Add isolation** - Use test world or sandbox for interventions
5. **Add dimension tracking** - Track dimension ID in interventions

## 7.8 Verdict

**Harness status:** PARTIALLY_CORRECTED

**What works:**
- Invalid command removed from main command surface
- simulate_mining exercises correct substrate path
- AutoMiningValidator disabled

**What doesn't work:**
- ServerSideMiningRunner still invalid
- ServerConsoleTestCommands still uses invalid runner
- No independent verification
- No isolation

**Classification:** The harness infrastructure is **partially corrected** but still contains invalid components that should be removed or fixed.

---
*END OF SECTION 7*
