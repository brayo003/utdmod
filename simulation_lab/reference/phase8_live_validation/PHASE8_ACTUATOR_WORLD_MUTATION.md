# PHASE 8 ACTUATOR WORLD MUTATION

**Status:** Passed for `resource_regeneration`, `settlement_structure`, `grass_wear`
**Status:** Blocked for `firesStarted` / `structuresBuilt` counters (not implemented)
**Method:** compare decision telemetry against independent `execute if block` assertions

A decision record is not evidence of a mutation. Every claim below is backed by a server-side
block assertion at the exact coordinate the actuator reported.

---

## 1. Mutation inventory

| Actuator | Successful placements | Independently verified |
|---|---|---|
| `resource_regeneration` | **90** ore blocks across the session | 10 sampled positions + 6 further samples = 16 distinct coordinates |
| `settlement_structure` | 1 `hay_block` | 1 |
| `grass_wear` | 1 `dirt_path` (+ many eligibility denials) | 1 |
| `particle_visual` | evaluated SUCCESS on many chunks | not block-verifiable (visual only) |
| `village`, `mob_behavior` | `NO_TARGET` on all evaluated chunks | n/a |

The decision log contains 91 `actuator_decision` records with a `position` and
`observed_outcome = SUCCESS` (90 ore + 1 settlement), which matches the inventory.

---

## 2. Ore placements — verified coordinates

Sampled set A, asserted in-world twice (17:12 after the abrupt restart, 17:33 after the clean
restart), 11/11 both times:

| Coordinate | Block | Ore class |
|---|---|---|
| 193,−1,200 | `lapis_ore` | shallow |
| 181,−1,200 | `iron_ore` | shallow |
| 193,−27,200 | `diamond_ore` | deep |
| 177,−12,200 | `lapis_ore` | mid |
| 197,−32,200 | `diamond_ore` | deep |
| 177,−18,200 | `emerald_ore` | deep |
| 207,−32,200 | `diamond_ore` | deep |
| 191,−12,200 | `gold_ore` | mid |
| 207,−32,192 | `diamond_ore` | deep |
| 179,−12,204 | `gold_ore` | mid |
| 198,98,201 | `hay_block` | settlement marker |

Set B, six additional ore coordinates sampled after the clean restart, 6/6:

| Coordinate | Block |
|---|---|
| 195,−2,204 | `iron_ore` |
| 179,−2,204 | `iron_ore` |
| 207,−1,200 | `iron_ore` |
| 183,−1,200 | `iron_ore` |
| 207,−1,204 | `iron_ore` |
| 177,−17,200 | `gold_ore` |

**Result: 16/16 sampled coordinates matched the blocks the actuator reported.**

Verification command form (returns `Test passed` / `Test failed`):

```
execute if block 193 -1 200 minecraft:lapis_ore
```

Note on method: an earlier attempt appended `run say MATCH_n` to the command. `execute if block`
with a `run` clause consumes the success and the RCON reply was empty, which produced a false
"0/11". Re-running the bare predicate form gave 11/11. The bare form is the one used throughout;
the `run`-clause result was discarded rather than reported.

---

## 3. Ore variety and vein sizing

Observed ore classes: lapis, iron, gold, diamond, emerald — five distinct types, at depths from
y = −1 to y = −32. Reported `veinSize` values vary (1, 3, 4), so the actuator is not emitting a
single canonical block or a fixed cluster size.

Gate behaviour was also observed in the negative direction: `Ore crystallization gate NOT MET`
lines vastly outnumber `SUCCESS` lines, and `BLOCKED by cooldown` appears after a chunk's first
deposit within the 600-tick per-chunk cooldown. This is the expected throttle, not a defect.

---

## 4. Settlement marker

```
actuator_decision tick=6325 chunk=12,12 intent=SETTLEMENT_MARKER
effect="place habitation marker" block=hay_block position=198,98,201
observed_outcome=SUCCESS
```

In-world: `execute if block 198 98 201 minecraft:hay_block` → `Test passed`, both before stop and
after restart. No campfire accompanied it (`198,99,201` is not a campfire), so the marker is the
single hay block only.

---

## 5. Grass wear — the one path that was written

```
scan 176 86 192 223 96 207 dirt → counts include "dirt_path": 1
```

The block is at `(184,91,200)`. Its gate history:

| Field | Value |
|---|---|
| `corridor_strength` | 6.777365976393771e-04 (tick 6005) |
| Threshold | 1e-6 |
| Margin | **~678×** |
| `road_formation_tendency` | 8.46e-02 / 1.11e-01 |
| `corridor_pass` / `road_pass` / `intent_pass` | true / false / false |
| `eligible` (OR rule) | **true** |

So the actuator wrote because corridor strength alone satisfied the OR gate. Two recorded attempts
at tick 6005 for chunks `(11,12)` and `(12,12)` ended in `NO_VALID_SURFACE` with zero blocks worn;
the successful write happened on a later evaluation where a grass surface resolved. The
`dirt_path` survived both restarts (see SAVE_RESTART_PERSISTENCE).

---

## 6. Dug-log verification

| Coordinate | Expected | Observed |
|---|---|---|
| 310,98,200 | `air` | `Test passed` |
| 320,96,200 | `air` | `Test passed` |

These confirm the forestry scenario's breaks were real world changes, not only events.

---

## 7. Not implemented / not observed

- `firesStarted`: no counter, no record. **Not implemented.**
- `structuresBuilt`: no counter, no record. **Not implemented.**
- STORM / FRACTURED actuation: `StormChunks=0`, `FracturedChunks=0` throughout. **Not attempted
  to force**, since forcing would require changing constants.
- Ecology mutation (CLASS D): **not activated** by design.

---

## 8. Verdict

**Passed** for the three actuators that produced world changes: 16/16 sampled ore coordinates, the
settlement marker, and the worn path all verified by independent server assertions, before and
after restart. **Blocked** for the two unimplemented counters.
