# Crystallisation Validation Protocol — Current Implementation

**Last updated:** 2026-11-12  
**Status:** Current (replaces deleted CRYSTALLIZATION_VALIDATION_PROTOCOL.md and CRYSTALLIZATION_VALIDATION_REPAIR.md)  
**Source of truth:** `com.utdmod.field.ResourceRegenerationActuator`

---

## 1. Purpose

This document describes the **current production behaviour** of the ore crystallisation
actuator and the protocol for validating that it is working correctly.

The previous protocol documents (`CRYSTALLIZATION_VALIDATION_PROTOCOL.md`,
`CRYSTALLIZATION_VALIDATION_REPAIR.md`) described a test configuration that placed diamond ore
unconditionally at Y=60. That configuration has been replaced. This document reflects the
current dynamic implementation.

---

## 2. Current Production Parameters

All values are taken directly from `ResourceRegenerationActuator.java`. Do not use the
values from the deleted protocol documents; they describe a historical test configuration.

| Parameter | Value | Source |
|-----------|-------|--------|
| Eligibility threshold | `miningPotential > 0.05` | `ORE_DEPOSIT_THRESHOLD = 0.05` |
| Mining potential formula | `D×0.35 + M×0.40 + A×0.25` | `computeMiningPotential()` |
| Per-chunk cooldown | 600 ticks (30 seconds) | `ORE_DEPOSIT_COOLDOWN_TICKS = 600` |
| Vein size formula | `1 + floor((potential - 0.05) / 0.05)`, clamped [1, 4] | `oreVeinSize()` |
| Target Y formula | linear: Y = -1 at threshold, Y = -32 at saturation (0.42) | `computeOreTargetY()` |
| Ore type selection | ladder by potential (see §3) | `selectOreType()` |
| Host block eligibility | STONE or DEEPSLATE only | `regenerateOres()` |
| Search pattern | 20 bounded offsets within chunk | `ORE_SEARCH_OFFSETS` |

### 2.1 Ore-type ladder

| Mining potential | Ore type |
|-----------------|----------|
| ≥ 0.35 | `minecraft:diamond_ore` |
| ≥ 0.25 | `minecraft:emerald_ore` |
| ≥ 0.18 | `minecraft:gold_ore` |
| ≥ 0.11 | `minecraft:lapis_ore` |
| < 0.11 | `minecraft:iron_ore` |

### 2.2 Target Y depth formula

```
t = clamp((potential - 0.05) / (0.42 - 0.05), 0, 1)
Y = round(-1.0 - t × 31.0)
```

Result range: Y ∈ [-32, -1]. Higher potential → deeper placement.

---

## 3. Eligibility Gate

A chunk is eligible for ore deposition when **all** of the following are true:

1. `miningPotential > ORE_DEPOSIT_THRESHOLD` (0.05)
2. The per-chunk cooldown has elapsed (600 ticks since last deposit)
3. At least one STONE or DEEPSLATE block exists at the target Y within the 20-offset search
4. The chunk is loaded

The intent gate bypass (`CONTINUE_MINING || potential > threshold`) was removed in
November 2026. Eligibility is now purely substrate-driven.

---

## 4. Observable Signatures

A UTD-deposited ore is distinguishable from vanilla ore by:

1. **Action bar message:** `"§6✦ Substrate crystallizes: [ore] §7at y=[Y] (x,y,z)"` persists
   for 4 seconds (80 ticks) via `ActionBarQueue`.
2. **Flame particles:** burst at the deposit coordinate, visible through terrain.
3. **Y level:** UTD deposits at Y ∈ [-32, -1]. Vanilla diamond occurs at Y ∈ [-64, -16].
   Iron and lapis at Y=[-32, -1] are rare in vanilla; at those depths UTD deposits are
   distinguishable by their single-block or small-vein form.
4. **Telemetry:** `semantic_actuator_evaluation` events with `outcome_stage=PLACEMENT_SUCCEEDED`
   record exact coordinates, ore type, potential, vein size, and tick.

---

## 5. Validation Protocol

### Step 1 — Baseline observation (before mining)

For each target chunk:
- Record substrate state: A, M, D, B, S, transport.
- Confirm `miningPotential = D×0.35 + M×0.40 + A×0.25 < 0.05`.
- Confirm no UTD deposit has occurred (no flame particles, no action bar message).

### Step 2 — Sustained mining intervention

Mine ≥ 50 stone blocks continuously in the target chunk. This is the minimum to begin
accumulating memory above threshold given default parameters. Record:
- Block count and block type.
- Tick range.
- Any action bar messages received.

### Step 3 — Post-mining substrate observation

After mining, record substrate state again. Expect:
- A elevated (decaying from impulses).
- M growing if A was sustained above θ_M = 0.05.
- Mining potential approaching or exceeding 0.05.

### Step 4 — Deposit observation

When a deposit fires, record:
- Ore type against expected from potential ladder (§2.1).
- Y coordinate against expected from depth formula (§2.2).
- Vein size against expected from `oreVeinSize()`.
- Action bar message received.
- Telemetry `outcome_stage = PLACEMENT_SUCCEEDED`.

### Step 5 — Cooldown validation

After a deposit, attempt to trigger another within 600 ticks. Expect:
- Telemetry shows `outcome_stage = COOLDOWN_BLOCKED`.
- No second deposit placed.

### Step 6 — World save cross-reference

After session, verify placed blocks in world save:
- Block type matches telemetry record.
- Coordinates match telemetry record.
- Y level is within [-32, -1].
- Block is DIAMOND_ORE only if `potential ≥ 0.35` at deposit time.

---

## 6. Known Limitations

- The search pattern covers 20 offsets within the target chunk. If all 20 positions lack
  STONE or DEEPSLATE at the target Y, the deposit is silently skipped (NO_TARGET).
  This is especially likely at Y=-1 to Y=-5 near the surface where stone may be replaced
  by soil, grass, or air.
- The cooldown is per-chunk, not per-ore-type. A chunk that just received iron will not
  receive any ore for 600 ticks, even if potential subsequently crosses the diamond threshold.
- Transport can carry potential to neighbouring chunks. Deposits may appear in chunks the
  player never directly mined. This is by design (see INNA forensic report §4).
- The extractive modal bias adds up to +0.1 to the effective potential for ore-type selection
  when `extractiveIntensity > 0.3`. This can shift the ore-type tier without changing the
  eligibility gate.

---

## 7. Historical Note

The previous protocol documents described:
- Unconditional Y=60 placement ("Fixed at surface level for easy testing visibility").
- Diamond ore forced regardless of substrate state ("Force diamond for testing").
- Completion criterion `removed > 0` instead of `removed >= requestedCount`.

These were test configurations, not the intended production behaviour. All three have been
replaced. INNA run forensic data showing 60 diamond ore blocks at Y=60 reflects the
historical test configuration, not the current implementation.
