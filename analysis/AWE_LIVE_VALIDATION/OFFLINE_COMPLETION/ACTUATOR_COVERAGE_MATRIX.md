# Actuator Coverage Matrix (Amendment C / G-06)

**Generated:** 2026-11-30 (UTC)
**Rule:** Every registered actuator must receive an explicit acceptance test. S3-G's simultaneous-operation test alone is insufficient unless each actuator's individual trigger path is verified.

`FieldActuatorRegistry.registerAll()` registers exactly eight actuators.

| Actuator Class | Registration Point | Trigger Condition | Individual Test Exists? | Evidence Location | Status |
|---|---|---|---|---|---|
| `MobBehaviorActuator` | `FieldActuatorRegistry.registerAll()` | interpreted intent / mob band engagement | **No** — only planned S3-G simultaneous | `CAMPAIGN_EVIDENCE/S3-H/` | ❌ NOT_EXERCISED |
| `VillageActuator` | `FieldActuatorRegistry.registerAll()` | settlement intent + prosperity/stress conditions | **No** | `CAMPAIGN_EVIDENCE/S3-I/` | ❌ NOT_EXERCISED |
| `WeatherActuator` | `FieldActuatorRegistry.registerAll()` | storm intent + regional tension | **No** | `CAMPAIGN_EVIDENCE/S3-J/` | ❌ NOT_EXERCISED |
| `ResourceRegenerationActuator` | `FieldActuatorRegistry.registerAll()` | `extractiveIntensity > 0.3` regeneration bias | **No** — offline threshold tests only | `CAMPAIGN_EVIDENCE/S3-K/` | ❌ NOT_EXERCISED |
| `ParticleVisualActuator` | `FieldActuatorRegistry.registerAll()` | particle intent + visual budget | **No** | `CAMPAIGN_EVIDENCE/S3-H..S3-K` | ❌ NOT_EXERCISED |
| `GrassWearActuator` | `FieldActuatorRegistry.registerAll()` | corridor strength + traversal exposure | **No** — spatial road-wear headless only | `CAMPAIGN_EVIDENCE/S3-D/` | ❌ NOT_EXERCISED |
| `SettlementStructureActuator` | `FieldActuatorRegistry.registerAll()` | settlement intent + maturity | **No** | `CAMPAIGN_EVIDENCE/S3-I/` | ❌ NOT_EXERCISED |
| `EcologicalVegetationActuator` | `FieldActuatorRegistry.registerAll()` | local disturbance / succession transition | **No** — G-01 wiring now exists, no live run | `CAMPAIGN_EVIDENCE/S2-E/` | ❌ NOT_EXERCISED |

## Summary
- **Total actuators:** 8
- **With individual live acceptance test:** 0
- **Covered only by the planned S3-G simultaneous operation:** 8
- **Gap register status:** G-06 closed by the five matrices; the live actuator criteria remain open

## Required for Campaign Completion
Each actuator needs a dedicated live experiment that:
1. Isolates the trigger condition (single intent/band active)
2. Verifies the specific mechanical effect (attribute modifier, block change, particle, etc.)
3. Records the outcome in a criterion-specific evidence bundle
4. Confirms the actuator does nothing when its trigger is not met

See `demo/slim/live_campaign` Amendment C for the exact actuator inventory and §S3-H through §S3-L for the individual criteria.