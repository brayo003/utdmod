# Minecraft Integration Guide

## Status

**Documentation only.** This release did not modify the Minecraft mod, build
or launch Minecraft, or perform any in-game validation. The research-agent path
in the original repository is a scripted Baritone objective and does not run
the UTD policy; no port was started. Any integration claims require separate
implementation and validation.

## Purpose

Describe how the validated Python substrate/environment could be bridged to
the Java Minecraft mod (package `com.utdmod.tension` in the source repository)
without changing UTD mathematics or overstating validation.

## Canonical equivalence map

| Python reference | Java production concept | Integration rule |
| --- | --- | --- |
| `JParams` defaults | `ParameterSet.java` defaults | Same coefficients; pin manifest/hash at bridge startup. |
| `State` 13 fields | `SubstrateState.java` fields | Persist all fields per chunk/cell, including timers/ledgers/exposures/extent. |
| 4-neighbour `Stencil` and transport | `SpatialStencil.java`, `SubstrateTransport.java` | Preserve operation order and synchronous snapshot semantics. |
| `compute_unified` | `FieldDerivative.java` | Do not reorder arithmetic or substitute fast approximations without parity tests. |
| `Grid.integrate` | `ProductionEpochScheduler` divisor=1 | Integrate once per production epoch/tick with same extent/impulse aggregation. |
| Environment actions | mod interaction/agent controller | Map HARVEST/REST/MOVE_N/S/E/W explicitly; do not silently change collision/resource semantics. |
| 32-D observation | bridge observation payload | Keep order self, N, S, W, E blocks `[A,M,D,B,S,resource_norm]` + normalized position; document any coordinate/scale change. |
| Reward decomposition | bridge logging/reward endpoint | Keep coefficients or label as a different task; never mix reward changes into a parity claim. |

Substrate state must be authoritative in one place. Prefer the existing Java
production core as the runtime authority, with Python either observing a
serialized state or driving a matched Java/Python harness—do not maintain two
independently mutating copies.

## Suggested bridge architecture (unvalidated)

1. **State export/import:** chunk-keyed message containing all 13 fields and
   parameters/version. Include world/time/tick provenance, grid bounds, and
   backend digest.
2. **Action adapter:** translate policy actions into production harvest/rest/
   movement interactions. Record the exact impulse/extent values, agent
   positions, and collision decisions.
3. **Observation adapter:** build the 32-D vector from the same five cell blocks
   and normalization; include resource_norm and position normalization formulas
   in payload metadata.
4. **Step synchronization:** define one canonical tick/epoch ordering; avoid
   double integration if both Java scheduler and Python env advance.
5. **Episodic harness:** reset/snapshot/restore support for reproducible runs;
   log raw action/observation/reward traces and seed/version metadata.
6. **Replay parity tool:** run identical scripted interaction traces through
   Java reference harness and Python `Grid`/`AccelGrid`; compare all 13 fields
   to tolerance 0 (or documented exact floating-point tolerance if cross-runtime
   arithmetic differs).

## Required validation before any integration claim

- [ ] Java/Python parameter manifest equality (all JParams fields).
- [ ] Scripted single-cell impulse/extent replay parity over multiple steps.
- [ ] Multi-cell neighbor transport parity across chunk boundaries.
- [ ] Environment reward/observation equivalence on scripted trajectories.
- [ ] Collision/resource regeneration/harvest-yield checks.
- [ ] Persistence/save-load round-trip of all 13 fields and timers.
- [ ] Snapshot/restore exact replay in a fresh process/world save.
- [ ] Deterministic multi-agent episode replay with recorded inputs.
- [ ] Performance/threading checks (synchronous semantics preserved).
- [ ] Separate end-to-end in-game test; do not claim success from Python tests
      alone.

## Non-negotiable cautions

- Do not "optimize" UTD equations or integration order during porting.
- Do not enable future controls (decay/threshold/dwell changes) as hidden
  integration defaults.
- Do not call scripted Baritone navigation or a visual trace a demonstration of
  learned substrate use.
- Do not claim Minecraft integration until the checklist above and an in-game
  validation report exist. This package's tests validate only the Python
  package and its preserved canonical sources.
