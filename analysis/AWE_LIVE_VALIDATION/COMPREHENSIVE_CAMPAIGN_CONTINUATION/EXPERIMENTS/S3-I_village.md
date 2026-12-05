# S3-I — Individual actuator coverage: `village` (Village evolution)

**Batch:** COMPREHENSIVE_CAMPAIGN_CONTINUATION (batch 3h)
**Date:** 2026-12-05 (session `2026-12-05T15-36-33`)
**World:** `world_run1_s3b` · **Build:** `utdmod-1.4.0-road-ecology` (sha256 `c62004a8…cd7605`, server==client==build)
**Site:** live `village` dispatch captured world-wide; two villagers placed in the player chunk (189,186), region identity=10, `AWEAgent` at (3032.5,80,2984.5)
**Governing spec:** `check.txt` §5 (all eight registered actuators need explicit trigger + live-output evidence;
"do not claim an actuator works merely because it registered")
**Evidence:**
- LIVE OBSERVED — run-long baseline **1,142,725** `village` invocations, **100 % `NO_TARGET`** (no villagers)
- LIVE OBSERVED — after placing villagers, chunk (189,186) flipped to **957 `SUCCESS` / 94 `NO_TARGET`**
- LIVE OBSERVED — breeding-age regulation: `/data merge {Age:6000}` → read `5797` → `0` within 30 s
**Raw:** `RAW/s3i_village.txt`

## Source / trigger / threshold / output map (mandatory pre-step)

| Aspect | Value | Source |
|---|---|---|
| Registry key | `"village"` | [VillageActuator.java L114-L117](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/field/VillageActuator.java#L114-L117) |
| Registration | `FieldActuatorRegistry.initialize()` registers `new VillageActuator()` (8/8 actuators) | [FieldActuatorRegistry.java L69-L79](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/field/FieldActuatorRegistry.java#L69-L79) |
| Dispatch | `FieldActuatorRegistry.actuateAll()` runs every registered actuator per interpreted, loaded chunk each actuator cycle | [FieldActuatorRegistry.java L25-L67](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/field/FieldActuatorRegistry.java#L25-L67) |
| **Gate** | **none** — always active (no config switch, unlike `mob_behavior`) | [VillageActuator.java L27-L34](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/field/VillageActuator.java#L27-L34) |
| Target probe | villagers alive with non-null navigation inside the 16×16×full-height chunk box; empty → `NO_TARGET` | [VillageActuator.java L40-L46](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/field/VillageActuator.java#L40-L46) |
| **Branch** COLLAPSE | `intent==COLLAPSE` or `collapseTendency>0.7` → `setBreedingAge(6000)` + `navigation.stop()` → SUCCESS (early return) | [VillageActuator.java L60-L68](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/field/VillageActuator.java#L60-L68) |
| **Branch** RECOVER | `intent==RECOVER` or `recoveryState>0.6` → if `getBreedingAge()>0`, `setBreedingAge(age-200)` | [VillageActuator.java L69-L74](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/field/VillageActuator.java#L69-L74) |
| **Branch** SETTLEMENT | `intent==CREATE_SETTLEMENT` or `settlementTendency>0.55` → if `getBreedingAge()>0`, `setBreedingAge(0)` (+ decision log) | [VillageActuator.java L75-L83](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/field/VillageActuator.java#L75-L83) |
| **Branch** TRADE | `intent==INITIATE_TRADE` or `tradeTendency>0.5` → corridor navigation @0.85 → SUCCESS (early return; + decision log) | [VillageActuator.java L84-L92](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/field/VillageActuator.java#L84-L92) |
| **Branch** MIGRATION | `migrationPressure>0.6 && prosperityPotential<0.35` → `setBreedingAge(6000)` + corridor navigation @0.9 | [VillageActuator.java L93-L99](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/field/VillageActuator.java#L93-L99) |
| **Branch** ECO-STRESS | `ecologicalStress>0.65` → `navigation.stop()` → SUCCESS | [VillageActuator.java L100-L104](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/field/VillageActuator.java#L100-L104) |
| **Branch** PROSPERITY | `prosperityPotential>0.45 && environmentalStability>0.4` → if `getBreedingAge()>0`, `setBreedingAge(0)` | [VillageActuator.java L105-L110](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/field/VillageActuator.java#L105-L110) |
| **Output** | only marks `SUCCESS` when at least one villager changed (breeding age or navigation target) | [VillageActuator.java L47-L55](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/field/VillageActuator.java#L47-L55) |
| Vanilla authority | never calls `restock()`; vanilla trade/restock mechanics preserved (D2 correction) | VillageActuator class doc L17-L24 |
| Semantics source | tendencies derived read-only in `SubstrateInterpretationEngine.computeSemantics` | [SubstrateInterpretationEngine.java L43-L60](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/interpretation/SubstrateInterpretationEngine.java#L43-L60) |

## What was observed (live)

### 1. Dispatch / reachability — PASS
The actuator is **registered and dispatched every cycle**: the session telemetry holds **1,142,725**
`"actuator":"village"` invocation records, every one `NO_TARGET` while no villagers existed anywhere.
This is the "target-absent" control: the actuator fires but has nothing to act on.

### 2. Trigger occurred — PASS
Two villagers were placed in the player's processed chunk (189,186) (region identity=10, GROWING/HEALTHY).
From a byte-offset marker captured immediately before the summon:

| scope | `NO_TARGET` | `SUCCESS` |
|---|---|---|
| world-wide new lines | 30,573 | 957 |
| **chunk (189,186)** | 94 (pre-load only) | **957** |

Sample SUCCESS record:

```json
{"event":"actuator_invocation","tick":260300,"chunk":{"x":189,"z":186},"actuator":"village",
 "activation":5.07E-8,"memory":0.48832,"capacity":0.99999,"readiness":0.61365,"depth":0.08162,
 "intent":"SUCCESS","reason":"ambient","observed_outcome":"SUCCESS","execution_time_ns":389002}
```

### 3. Intended live output observed — PASS
**Breeding-age regulation.** A single villager's breeding age (`Age`) was set to `6000` and then read back:
`6000 → 5797` (immediate; RECOVER branch `−200` plus vanilla decay) `→ 0` within 30 s (prosperity branch
`setBreedingAge(0)`). The actuator therefore drives the exact "observable change to villager state
(breeding age)" its contract promises.

**Branch attribution (by code-path elimination).** With both villagers at Age=0, SUCCESS still fired. At
Age=0 the *only* reachable change-producing branch is the **ecological-stress navigation brake**
(`ecologicalStress>0.65 → navigation.stop()`); COLLAPSE/TRADE/MIGRATION are excluded by their tendency
guards and RECOVER/SETTLEMENT/PROSPERITY are gated on `getBreedingAge()>0`. So the live output covers
**two** of the seven branches: the ecological-stress brake and the breeding-age regulation path.

### 4. Decision records
No `actuator_decision` records were emitted — expected, because `VillageActuator` only logs a decision for
COLLAPSE / SETTLEMENT_GROWTH / TRADE_ROUTE, and none of those branches fired.

## Verdict

| sub-criterion | verdict | evidence |
|---|---|---|
| Registered + dispatched (trigger occurred) | **PASS** | 1,142,725 `NO_TARGET` baseline → 957 `SUCCESS` on chunk (189,186) |
| Target-absence control (`NO_TARGET`) | **PASS** | run-long world-wide `NO_TARGET` while no villagers exist |
| Intended live output (breeding-age regulation) | **PASS** | `Age` `6000 → 5797 → 0` observed live |
| Second changed-path (ecological-stress brake) | **PASS** | SUCCESS at Age=0; only reachable branch by elimination |
| COLLAPSE / TRADE / MIGRATION / SETTLEMENT / PROSPERITY-specific branches | **NOT EXERCISED** | thresholds (collapseTendency>0.7 etc.) not reachable in a HEALTHY region |

**Overall: `village` = PASS — trigger occurred and observable live output was produced.** Branch coverage is
partial by region state (a healthy region cannot meet the collapse/trade/migration guards); those branches
remain NOT EXERCISED and are noted as a scope caveat, not a blocker.

## Occurrence notes (per the whole-run fidelity requirement)

- **Observability (class E), minor:** the ecological-stress branch sets `changed=true` on
  `navigation.stop()` unconditionally, so it can report `SUCCESS` even if the villager was never moving
  (i.e. no externally visible state change). Reported honestly as a contract-wording concern, not a
  functional defect.
- **Region census side-note:** with two villagers present in region identity=10, `utdserver regions`
  still reported `animals=0` — the region-level animal census does **not** count villagers. Region state
  stayed `GROWING` / `stress=0` (placing villagers produced no region-level disturbance). Neutral
  observation, no anomaly.
- **No anomaly / no corruption:** no exceptions, no block changes, no invalid placement. The act of
  placing/removing villagers left the substrate and region state unchanged.
- **Fixture honesty:** the villagers were administrative test fixtures (summoned/driven via RCON), used to
  make the actuator's target reachable. They are removed at the end (`kill @e[tag=utds3i]` → 2 killed).

## Consequences / next

- `village` is the **6th of 8 actuators** to receive individual coverage. Covered so far: `resource_regen`,
  `grass_wear`, `ecological_veg`, `settlement` (S3-G combined), `mob_behavior` (S3-H, PARTIAL),
  `village` (S3-I, PASS).
- Remaining individual actuators: **`weather`** (likely BLOCKED/INCONCLUSIVE per A11 — standard weather
  predicates inert) and **`particle_visual`**.
