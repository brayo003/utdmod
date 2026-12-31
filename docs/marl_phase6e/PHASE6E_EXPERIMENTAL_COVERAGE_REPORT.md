# Experimental coverage

Contract lists B_SHARED, D_SOURCE_WRONG, D_RELAY_WRONG, D_BOTH_WRONG, C_ABLATION, C_RELAY_CLEARED, C_RELAY_DELAYED, C_RELAY_IRRELEVANT. The primary contrast remains B_SHARED - D_RELAY_WRONG. Only B_SHARED seed 4105 was exercised in the earlier bounded smoke; the new cohort preflight failed before any condition could execute.

| Condition | Geometry / contribution change | Runtime availability | Verification |
|---|---|---|---|
| B_SHARED | Correct A0 source; A1 follows selected relay site; A2 observes published substrate | Coordinator condition branch | One earlier seed 4105 smoke; fresh-world cohort preflight blocked before condition execution |
| D_SOURCE_WRONG | A0 source contribution moved to the opposite source site | Coordinator condition branch | Not runtime-tested |
| D_RELAY_WRONG | A1 contribution moved to opposite of selected relay site | Coordinator condition branch | Not runtime-tested |
| D_BOTH_WRONG | Both source and relay locations wrong | Coordinator condition branch | Not runtime-tested |
| C_ABLATION | Contribution service called with application disabled | Coordinator condition branch | Not runtime-tested |
| C_RELAY_CLEARED | A1 acts; A2 gets controlled zero substrate slice | Coordinator condition branch | Not runtime-tested |
| C_RELAY_DELAYED | A1 contribution occurs after A2 decision | Coordinator condition branch | Not runtime-tested |
| C_RELAY_IRRELEVANT | A1 impulse split symmetrically across both relay sites | Coordinator condition branch | Not runtime-tested |

The source contract and counts are matched in code, but runtime matching of timing, initial substrate, accessibility and objective conditions remains unverified.

## Evidence levels

Implemented: eight-condition schedule. Compiled: yes. Unit-tested: yes. Headless-integrated: no. Fabric-server-tested: one condition. Causally validated: no. Not tested: seven conditions and complete seed cohort.

## Evidence locations

- `simulation_lab/marl_phase6e/results/`
- `simulation_lab/marl_phase6e/results/server_logs/`
- `simulation_lab/marl_phase6e/results/telemetry_disposable_fabric.jsonl`
- `simulation_lab/marl_phase6e/`

## Evidence classification

- **Implemented:** Phase 6D production Task D path, condition hooks, telemetry/restart handling, disposable harness, and skeleton audit hooks. The spawn short-circuit fix and detailed entity lookup diagnostic are present.
- **Compiled:** yes; latest Java build completed successfully.
- **Unit-tested:** yes; latest `./gradlew build` passed (full test task; exact suite counts are in the build summary).
- **Headless-integrated:** attempted on the production path, but the fresh-world trial stopped at receiver discovery/assignment.
- **Fabric-server-tested:** yes for server boot, entity construction/spawn calls, earlier bounded Task D smoke, controlled restart abort, and skeleton compatibility HOLD; not for the full current fresh-world pathway.
- **Causally validated:** no. No complete seed-condition matrix or estimate exists.
- **Not tested:** complete fresh-world episode, 80-trial cohort, and any client-only protocol step.
