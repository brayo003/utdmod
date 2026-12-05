# Milestone 3 — Headless Test Matrix

Maps every Milestone 3 acceptance criterion to its headless tests and evidence, per the approved specification. Live-only portions are marked NOT EXERCISED.

Test suite: `com.utdmod.interpretation.RegionalWeatherCoordinatorTest` — 49 tests, 0 failures.
Command: `./gradlew test --tests "com.utdmod.interpretation.RegionalWeatherCoordinatorTest"`
JUnit XML evidence: `build/test-results/test/TEST-com.utdmod.interpretation.RegionalWeatherCoordinatorTest.xml` (regenerated per run).

Classifications: **PASS** (headlessly verified) · **PARTIAL** (some requirements verified) · **NOT EXERCISED** (requires Minecraft) · **FAIL** (demonstrated defect).

---

## AC-1 — Rain activation

**Status: PARTIAL** (headless predicate verified; live onset not exercised)

| Requirement | Test | Result |
|---|---|---|
| decision==RAIN when stress>0.38, stability<0.72, evidence≥0.05, !raining | `elevatedStressWithEvidenceTriggersRain` | PASS |
| Evidence gate: <0.05 → NONE | `untouchedWorldDoesNotActivateOrPersistWeather`, `negligibleResidueDoesNotJustifyWeather`, `previouslyLatchingZeroStatePointNowDoesNothing`, `utdDoesNotActuateWhenEvidenceBelowThreshold` | PASS |
| Untouched substrate not read as stressed | `untouchedSubstrateIsNotInterpretedAsStressed`, `activeSubstrateProducesElevatedEcologicalStress` | PASS |
| Start stress boundary 0.38 strict | `rainStartBoundaryIsDeterministicAndExcluded` | PASS |
| Start stability boundary 0.72 strict | `stabilityStartBoundaryExcluded` | PASS |
| Actuation flips rain on, one START_RAIN | `clearToRainProducesExactlyOneStartRainEvent` | PASS |
| Live telemetry `weather_decision{type=START_RAIN,...}` at onset | — | NOT EXERCISED (live run A) |

## AC-2 — Rain cessation via stress

**Status: PARTIAL** (headless predicate + STOP_RAIN transition verified; live cessation not exercised)

| Requirement | Test | Result |
|---|---|---|
| decision==CLEAR when stress≤0.30 and raining | `rainTerminatesWhenStressSubsides` | PASS |
| Stop boundary 0.30: at 0.30 → CLEAR; 0.30+ε → RAIN (keep) | `rainStopBoundaryIsDeterministicAndExcluded`, `exactStopBoundaryTriggersCessation` | PASS |
| STOP_RAIN logged once on RAIN→CLEAR | `rainToClearProducesExactlyOneStopRainEvent` | PASS |
| Repeated CLEAR produces no further STOP_RAIN | `repeatedClearDecisionsProduceNoAdditionalStopRain`, `startupWithWorldAlreadyClearClearDecisionsLogNothing` | PASS |
| Cessation reachable after UTD-initiated rain (full cycle) | `twoFullCyclesProduceTwoOnsetAndTwoCessation`, `hysteresisSweepProducesExactlyTwoTransitions` | PASS |
| Live STOP_RAIN in-world | — | NOT EXERCISED (live run A — S3-F gap) |

## AC-3 — Rain cessation via stability

**Status: PARTIAL** (headless predicate verified; live reachable only under substrate configuration)

| Requirement | Test | Result |
|---|---|---|
| decision==CLEAR when stability≥0.80 and raining | `rainTerminatesWhenStabilityBecomesEstablished` | PASS |
| Stability stop boundary 0.80 strict | `stabilityStopBoundaryExcluded` | PASS |
| No flip-flop at stability boundary | `rainDoesNotFlipFlopAtStabilityBoundary` | PASS |
| Stability 0.80 reachable in live substrate | — | NOT EXERCISED (S3-F stability median ~0.656; requires substrate configuration per spec §4) |

## AC-4 — Hysteresis (headless)

**Status: PASS**

| Requirement | Test | Result |
|---|---|---|
| Sweep 0.25→0.45→0.25, stability held <0.72: exactly 1 onset + 1 cessation | `hysteresisSweepProducesExactlyTwoTransitions` | PASS |
| No transitions inside (0.30, 0.38) | `noTransitionsInHysteresisBand` | PASS |
| Band retention under oscillation (stress) | `stressHysteresisBandHoldsCurrentState` | PASS |
| Band retention under oscillation (thunder stress 0.55–0.62) | `thunderStressHysteresisBandHolds` | PASS |
| Determinism (same inputs → same decision) | `decisionsAreDeterministic` | PASS |

## AC-5 — Persistence across restart

**Status: PARTIAL** (headless state-ownership findings; round-trip itself is live)

| Requirement | Test / evidence | Result |
|---|---|---|
| UTD holds no stale weather controller state across restart | Removal of `previousRaining` (stateless detection); `statelessDetectionIsRepeatableAcrossSequences` | PASS |
| Restart-with-rain produces no spurious START_RAIN | `startupWithWorldAlreadyRainingLogsNothing` (100-decision sequence) | PASS |
| level.dat raining flag survives restart with doWeatherCycle=false | — | NOT EXERCISED (live run B) |
| UTD reasserts RAIN on first post-restart tick | — | NOT EXERCISED (live run B) |

## AC-6 — Vanilla separation

**Status: PARTIAL** (attribution logic headlessly verified; engine interaction live-only)

| Requirement | Test | Result |
|---|---|---|
| Vanilla-ongoing rain not misattributed to UTD (RAIN assertion, already raining → no START_RAIN) | `utdRainDecisionOnAlreadyRainingWorldProducesNoDoubleOnset`, `startupWithWorldAlreadyRainingLogsNothing` | PASS |
| UTD commands distinguishable from vanilla transitions (UTD clears vanilla rain → exactly one STOP_RAIN) | `utdClearDecisionRemovesRainRegardlessOfHowItWasSet` | PASS |
| External (vanilla) clear then UTD CLEAR → no spurious STOP_RAIN | `vanillaClearedRainThenUtdClearDecisionLogsNothing` | PASS |
| UTD reassertion after external clear → exactly one START_RAIN (correct attribution) | `externalClearThenUtdReassertionLogsTheRealTransitionOnce` | PASS |
| doWeatherCycle=true/false engine behaviour, rainTime/thunderTime in level.dat | — | NOT EXERCISED (live) |

## AC-7 — START_RAIN logging fix

**Status: PASS (headless)** — live observation pending AC-2 run

| Requirement | Test | Result |
|---|---|---|
| 1 START_RAIN when raining=false at start | `clearToRainProducesExactlyOneStartRainEvent` | PASS |
| 0 START_RAIN across 100 consecutive RAIN decisions while already raining | `startupWithWorldAlreadyRainingLogsNothing` | PASS |
| No repeated START_RAIN on continued RAIN | `repeatedRainDecisionsProduceNoAdditionalStartRain` | PASS |
| Two cycles → exactly 2 of each event | `twoFullCyclesProduceTwoOnsetAndTwoCessation` | PASS |
| Repeated actuation without state change → no event | `repeatedActuationWithNoStateChangeProducesNoTransitionEvent` | PASS |
| Transition detection follows actual world state | `transitionDetectionFollowsActualWorldState` | PASS |
| NONE emits nothing | `noneDecisionEmitsNothing` | PASS |

## AC-8 — Spatial ownership documented

**Status: NOT EXERCISED (documentation, live report)** — headless aggregation evidence gathered:

| Requirement | Test | Result |
|---|---|---|
| Aggregation is a global mean; threshold crossing/missing demonstrated | `singleChunkAggregateMatchesItsOwnStress`, `twoChunksAverageCorrectly`, `twoChunksAverageCanMissThreshold` | PASS |
| World-level decision region-indistinguishable (documented limitation) | `worldLevelDecisionIsIndistinguishableByRegion` | PASS |
| AC-8 limitation sentence in live report | — | NOT EXERCISED (live report) |

## AC-9 — Thunder scope declared

**Status: NOT EXERCISED (declaration, live report)** — headless determinations:

| Requirement | Test | Result |
|---|---|---|
| Thunder decision exists, all three conditions required | `thunderRequiresAllThreeConditions`, `thunderRemainsReachable`, `thunderRequiresActivationAndTransportSupport` | PASS |
| All boundaries strict (activation 0.35, transport 0.12, stress 0.62) | `thunderActivationBoundaryExcluded`, `thunderTransportBoundaryExcluded`, `thunderStressStartBoundaryExcluded` | PASS |
| Unreachable under S3-F substrate regime (activation ~0.0366, transport ~7.2e-6) | `thunderUnreachableUnderS3FSubstrateRegime` | PASS |
| Thunder actuation sets both flags; CLEAR clears both | `thunderActuationSetsRainingAndThundering`, `thunderActuationFromRainSetsThunderingWithoutClearingRain`, `clearActuationClearsBothRainAndThunder` | PASS |
| AC-9 scope declaration in live report | — | NOT EXERCISED (live report) |

---

## Summary

| AC | Headless status | Live status |
|---|---|---|
| AC-1 Rain activation | PARTIAL | NOT EXERCISED |
| AC-2 Cessation (stress) | PARTIAL | NOT EXERCISED |
| AC-3 Cessation (stability) | PARTIAL | NOT EXERCISED |
| AC-4 Hysteresis | **PASS** | covered by AC-2 live run |
| AC-5 Restart persistence | PARTIAL | NOT EXERCISED |
| AC-6 Vanilla separation | PARTIAL | NOT EXERCISED |
| AC-7 START_RAIN logging | **PASS** | NOT EXERCISED (observation during AC-2 run) |
| AC-8 Spatial ownership | PARTIAL (aggregation evidence) | NOT EXERCISED (documentation) |
| AC-9 Thunder scope | PARTIAL (determinations) | NOT EXERCISED (documentation) |

Every PARTIAL above is complete on the headless side; the outstanding portion of each is explicitly live-only per the specification. No FAIL.
