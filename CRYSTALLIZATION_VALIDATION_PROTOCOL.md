# Baritone Crystallization Validation Protocol

## Runtime Verification

**Artifact SHA-256:** `34afeac8d37686c7e9229a4c669e93b56e21ae5e85c878aa74b1f93a1517bcd2`
**Minecraft:** 1.20.4
**Fabric Loader:** 0.15.10 (use fabric-loader-0.18.1-1.20.4 profile)
**Fabric API:** 0.92.1+1.20.4
**UTD:** 1.3
**Baritone:** 1.10.4 standalone
**Java:** 17.0.17

**Installed mods in ~/.minecraft/mods/:**
- utdmod-1.3.jar (SHA-256: 34afeac8d37686c7e9229a4c669e93b56e21ae5e85c878aa74b1f93a1517bcd2)
- baritone-standalone-fabric-1.10.4.jar

## Test World Setup

1. **Create a new disposable test world:**
   - World type: Default
   - Seed: `crystallization_test_20261101` (or any seed you prefer)
   - Game mode: Survival
   - Cheats: ENABLED (required for commands)
   - Generate structures: ON

2. **Teleport to suitable test area:**
   ```
   /tp 100 70 100
   ```
   This puts you in a stable overland area with stone/deepslate accessible below.

3. **Record initial coordinates:**
   - Treatment chunk: the chunk you'll mine in (note your starting position)
   - Control chunk: 4 chunks away (e.g., `/tp 104 70 104` or `/tp 96 70 96`)

## Test Conditions

### Condition 1: Untouched Control
- **Purpose:** Verify no crystallization occurs without mining
- **Procedure:**
  1. Stand in control chunk (e.g., chunk at [4,4] relative to origin)
  2. Wait 1200 ticks (60 seconds) without any mining
  3. Check chat/actionbar for crystallization messages
  4. Record: any deposit coordinates (should be none)

### Condition 2: Below-Threshold Mining
- **Purpose:** Verify mining below threshold does not trigger crystallization
- **Procedure:**
  1. Move to treatment chunk (e.g., chunk at [0,0])
  2. Dig down to Y=50-60 range
  3. Mine exactly 32 blocks of stone (not deepslate)
  4. Wait 200 ticks (10 seconds)
  5. Check chat/actionbar for crystallization messages
  6. Record: mining count, any deposit (should be none or iron if threshold crossed)

### Condition 3: Threshold-Crossing Mining
- **Purpose:** Verify sufficient mining triggers crystallization
- **Procedure:**
  1. Continue mining in same treatment chunk
  2. Mine additional blocks until total ≈ 64-128 stone blocks
  3. Monitor chat/actionbar for "Substrate crystallizes" message
  4. When message appears, record:
     - Exact coordinates from message
     - Ore type stated
     - Vein size stated
     - Current tick time (`/time query gametime`)
  5. Navigate to deposit coordinates and verify:
     - Block is actually changed to stated ore
     - Block was previously STONE or DEEPSLATE (check nearby blocks)
     - Coordinates are within treatment chunk boundaries

### Condition 4: Cooldown Blocking
- **Purpose:** Verify 600-tick cooldown prevents rapid deposits
- **Procedure:**
  1. After first deposit, continue mining in same chunk
  2. Mine 32-64 more stone blocks
  3. Monitor for crystallization message for next 600 ticks (30 seconds)
  4. Record: whether second deposit appears (should be blocked)
  5. After 600 ticks, mine additional blocks
  6. Record: whether deposit now appears (should be allowed)

### Condition 5: Control Chunk Isolation
- **Purpose:** Verify treatment chunk activity doesn't affect control
- **Procedure:**
  1. Return to control chunk (untouched from Condition 1)
  2. Verify no crystallization has occurred there
  3. Check coordinates manually if needed
  4. Record: control chunk state (should be unchanged)

### Condition 6: Recovery/Decay
- **Purpose:** Verify crystallization stops when mining ceases
- **Procedure:**
  1. Stop all mining activity
  2. Move away from treatment chunk (≥32 blocks)
  3. Wait 2400 ticks (2 minutes)
  4. Return to treatment chunk
  5. Check for new deposits
  6. Record: any new deposits (should be none due to decay)

## Required Evidence Collection

For each condition, record:

1. **Minecraft game time:** `/time query gametime`
2. **Player coordinates:** F3 debug screen
3. **Mining count:** Count blocks manually or estimate
4. **Crystallization messages:** Copy exact text from chat/actionbar
5. **Deposit coordinates:** From message and verified via F3
6. **Block states:** Use F3+H to show block IDs at deposit site
7. **Vein size:** Count adjacent ore blocks

## Commands to Use

**Mining via Baritone (if automated):**
```
/baritone mine minecraft:stone
```
Then use `/baritone cancel` to stop.

**Manual mining alternative:**
Simply dig stone manually at the specified coordinates.

**Diagnostic commands:**
```
/time query gametime       # Current tick
/utdharness list           # List active harness experiments (if using harness)
/utdharness status <id>    # Check experiment status
/utdharness report <id>    # Get experiment report
```

**Chunk verification:**
```
/execute in minecraft:overworld run particle minecraft:marker ~ ~ ~  # Mark position
```

## Expected Behavior

Based on implementation:
- **Ore deposit threshold:** miningPotential > 0.45
- **Vein size:** 1-4 blocks (function of potential)
- **Cooldown:** 600 ticks (30 seconds) per chunk
- **Ore tiers:**
  - Diamond: potential > 0.9
  - Emerald: potential > 0.8
  - Gold: potential > 0.7
  - Lapis: potential > 0.6
  - Iron: otherwise
- **Target Y:** -32 to -1 (deeper potential → shallower deposit)
- **Actionbar message:** "Substrate crystallizes: [ore] vein (N) at y=Y in this chunk."

## Session Reporting

After completing all conditions, provide:

1. **Full chat log** (copy from chat window)
2. **Screenshot(s)** of deposit locations with F3 debug screen visible
3. **Timeline of events:**
   - Tick time when mining started
   - Tick time when each deposit occurred
   - Block coordinates of each deposit
   - Ore type and vein size of each deposit
4. **Any unexpected behavior:**
   - Deposits in wrong chunk
   - Deposits on non-stone/deepslate
   - Deposits overriding player-placed blocks
   - Missing cooldown behavior
   - No deposit despite extensive mining

## Failure Criteria

If any of these occur, report immediately:
- Deposit appears in control chunk without mining
- Deposit overwrites player-placed blocks, existing ores, bedrock, or fluids
- Multiple deposits occur within 600-tick window in same chunk
- Deposit occurs at coordinates outside treatment chunk
- Ore tier doesn't match expected potential range
- Vein size exceeds 4 blocks

## Post-Test Actions

After testing:
1. Close Minecraft
2. Check logs at `~/.minecraft/logs/latest.log` for UTD actuator entries
3. Check `logs/utd_experiments/` if harness was used
4. Provide the log files for analysis
