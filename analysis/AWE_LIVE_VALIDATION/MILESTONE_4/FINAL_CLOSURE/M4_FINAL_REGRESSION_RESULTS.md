# M4 Final Regression Results

**Date**: 2026-12-05  
**Command**: `./gradlew test`

---

## Full suite result

```
BUILD SUCCESSFUL
tests=1659  passed=1659  failed=0  errored=0  skipped=0
```

## AWE-7 numerical verification (run1 and run2)

```
checks=38  pass=37  fail=0  not_exercised=1
verdict=PASS
state_digest=a642c663c4d691bfd556c4d0fcf6e274afd4b987c1fffb0b30a3df2100fdc362
repeat_run_byte_identical=PASS
actuator_decision_path_executed=PASS  evaluations=9  plans=9
```

Both runs produce identical numerical output (diff empty).

## Domain coverage within the 1,659 tests

| Domain | Key test classes | Tests |
|---|---|---|
| Actuator registry | `FieldActuatorRegistryTest` | 7 |
| GrassWear gate | `GrassWearActuatorTest` | 14 |
| ParticleVisual | `ParticleVisualActuatorTest` | 4 |
| Weather actuator | `WeatherActuatorTest` | 3 |
| Ecological vegetation | `EcologicalVegetationActuatorTest` | 17 |
| ResourceRegeneration | `ResourceRegenerationActuatorTest` | 11 |
| SettlementStructure | `SettlementStructureActuatorTest` | 23 |
| Village | `VillageActuatorTest` | 4 |
| MobBehavior | `MobBehaviorActuatorTest` | 12 |
| Mob conditioning (6 classes) | `ConditioningBandTest` + 5 | 58 |
| Public API — state | `UTDStateProviderTest`, `NewSnapshotDtosTest` | 20 |
| Public API — events | `UTDEventProviderTest`, `RegionLifecycleEventTest` | 21 |
| Public API — actuation | `UTDActuationProviderTest`, `IntegrationActuationCoreTest` | 27 |
| Public API — registry | `SubstrateSourceRegistryTest`, `SubstrateEventContractTest` | 19 |
| JustQuests | `JustQuestsRuleTest` | 10 |
| Scriptor | `ScriptorActuationTest` | 15 |
| Jade | `JadeIntegrationTest` | 18 |
| Scheduler epochs | `IntegrationEpochTest`, `EpochSlicedProductionContractTest` | 35 |
| Scheduler interpretation | `BoundedInterpretationSchedulerTest`, `DirtyIntegrationQueueTest`, `ModalIntegrationLoopTest` | 25 |
| Research harness | 111 tests across harness classes | 111 |
| Weather (M3) | `RegionalWeatherCoordinatorTest` | 49 |
| M1 disturbance/persistence | `DisturbanceBusTest`, `RegionPersistentStateBusTest` | green |
| M2 ecology/substrate | ecology + substrate suites | green |

## Scientific invariant check

No production equation, coefficient, threshold, or rate was modified during this task. The only file changed from the corrected state at session start was `ParameterSet.java` (temporarily modified for the 4-way attribution matrix, then restored to `memoryFormationThreshold = 0.012`). All changes were verified restored before the final suite run.

Final verification:
```
grep "memoryFormationThreshold = 0\." src/main/java/com/utdmod/tension/ParameterSet.java
→ this.memoryFormationThreshold = 0.012;
```
