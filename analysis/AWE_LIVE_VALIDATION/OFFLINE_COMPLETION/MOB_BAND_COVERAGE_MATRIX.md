# Mob Conditioning Band Coverage Matrix (Amendment G / G-06)

**Generated:** 2026-11-30 (UTC)
**Rule:** document the exact band mapping from source, including which species groups can engage
each band and the real mechanical effect. Do not infer an effect that the code does not apply.

## 1. Band identities

`MobConditioningEngine` defines seven bits:

| Bit | Constant | Passive | Hostile | Villager |
|---|---|---:|---:|---:|
| 1 | `BAND_AVOID` | flee | conflict corridor | hold position |
| 2 | `BAND_MIGRATE` | migrate | — | migrate |
| 4 | `BAND_EXPLORE` | explore | — | trade route |
| 8 | `BAND_BREED` | breed | — | breed |
| 16 | `BAND_WANDER` | ambient wander | — | — (read as prior stress latch only) |
| 32 | `BAND_STRESS` | — | attribute modifiers | — |
| 64 | `BAND_MODAL` | — | modal attribute modifiers | — |

`MobConditioningEngine.evaluate` dispatches by `SpeciesConditioning.Group`:
`PASSIVE → evaluatePassive`, `HOSTILE → evaluateHostile`, `VILLAGER → evaluateVillager`.
An absent interpretation or species retains the previous mask.

## 2. Exact engagement and effect

| Band | Group | Engagement condition | Mechanical effect | Modifier identity / operation |
|---|---|---|---|---|
| `AVOID` | PASSIVE | `ENGAGE_COMBAT` OR `PASSIVE_FLEE(0.65/0.55)` on `ecologicalStress` | corridor navigation away (range 20 in service) | none |
| `AVOID` | HOSTILE | `ENGAGE_COMBAT` OR `HOSTILE_CONFLICT(0.55/0.45)` on `conflictTendency` | corridor navigation preference (range 20) | none |
| `AVOID` | VILLAGER | `COLLAPSE` OR `VILLAGER_HOLD(0.70/0.60)` on `collapseTendency` OR `VILLAGER_STRESS(0.65/0.55)` on `ecologicalStress` | hold position / no migration | none |
| `MIGRATE` | PASSIVE | `PASSIVE_MIGRATE(0.55/0.45)` on `migrationPressure` and not fleeing | migration navigation | none |
| `MIGRATE` | VILLAGER | `VILLAGER_MIGRATE(0.60/0.50)` on `migrationPressure`, not holding | migration navigation | none |
| `EXPLORE` | PASSIVE | `EXPLORE` intent OR `PASSIVE_EXPLORE(0.45/0.35)` on `explorationTendency`, not fleeing/migrating | exploration navigation | none |
| `EXPLORE` | VILLAGER | `INITIATE_TRADE` OR `VILLAGER_TRADE(0.50/0.40)` on `tradeTendency`, not holding/migrating | trade-route navigation | none |
| `BREED` | PASSIVE | `PASSIVE_BREED_PROSPERITY(0.55/0.45)` on `prosperityPotential` **and** `PASSIVE_BREED_STABILITY(0.45/0.35)` on `environmentalStability` | lifts an active breeding cooldown (`setBreedingAge(0)`); never forces breeding | none |
| `BREED` | VILLAGER | `VILLAGER_SETTLE(0.55/0.45)` on `settlementTendency` OR `VILLAGER_RECOVER(0.60/0.50)` on `recoveryState` OR prosperity+stability | breeding enabled | none |
| `WANDER` | PASSIVE | `WANDER` intent OR `PASSIVE_WANDER(0.02/0.01)` on `corridorStrength`, not fleeing/migrating/exploring | ambient corridor navigation (range 10) | none |
| `STRESS` | HOSTILE | `HOSTILE_STRESS(0.50/0.40)` on `ecologicalStress` **or** `HOSTILE_TERRITORY(0.30/0.20)` on `territorialPressure`; disengages only when both are below exit | bounded attribute modifiers | `6d2c3b1d-0b0a-4c2e-9f1a-000000000001` stress speed; `…0002` stress follow; `…0005` stress attack (skeleton attack speed). `ADDITION`. |
| `MODAL` | HOSTILE | `HOSTILE_MODAL(0.40/0.30)` on `combativeIntensity`; scale is `clamp((combative−0.40)/0.60, 0, 1)` | bounded movement-speed and follow-range modifiers | `…0003` modal speed; `…0004` modal follow. `ADDITION`. |

The stress modifier target is species-specific: zombie uses `GENERIC_MOVEMENT_SPEED`, skeleton uses
`GENERIC_ATTACK_SPEED`. Follow range is always modified. Modal speed always targets
`GENERIC_MOVEMENT_SPEED` and modal follow targets `GENERIC_FOLLOW_RANGE`.

## 3. Idempotence and reversal

`MobConditioningService.setModifier`:

- if the desired value is zero, removes the modifier if present;
- if the desired value equals the current value, leaves it untouched;
- otherwise removes and re-adds the modifier with the same stable UUID.

A cleared band therefore removes its modifier, and repeated conditioning cannot accumulate
duplicates. Default `mob_conditioning_enabled` is false.

## 4. Coverage status

| Band | Source mapped? | Mechanical effect mapped? | Live observed? | Evidence bundle |
|---|---|---|---|---|
| `AVOID` | ✅ all three groups | ✅ | ❌ | `CAMPAIGN_EVIDENCE/S5-E/`, `S5-F/` |
| `MIGRATE` | ✅ passive + villager | ✅ | ❌ | same |
| `EXPLORE` | ✅ passive + villager | ✅ | ❌ | same |
| `BREED` | ✅ passive + villager | ✅ | ❌ | same |
| `WANDER` | ✅ passive | ✅ | ❌ | same |
| `STRESS` | ✅ hostile | ✅ | ❌ | same |
| `MODAL` | ✅ hostile | ✅ | ❌ | same |

**Total bands:** 7. **Source mapped:** 7. **Live verified:** 0.

## 5. Live test requirements

For each band, and for each group that can engage it:

1. Put the entity in a chunk that satisfies only that band's trigger.
2. Record the previous mask and the new mask.
3. For movement bands, record the navigation write and target range; verify no repeated write while
   a path is active.
4. For `STRESS`/`MODAL`, record the attribute, UUID, operation and value; verify the expected bounded
   magnitude.
5. Lower the input below the exit threshold and verify the modifier/band is removed.
6. Repeat the same state twice and verify no duplicate modifier or additional navigation write.
7. Record the entity type and confirm group-specific behaviour (passive, hostile, villager).

A live observation is required; source mapping alone is not a pass.

See `demo/slim/live_campaign` Amendment G for the exact specification.
