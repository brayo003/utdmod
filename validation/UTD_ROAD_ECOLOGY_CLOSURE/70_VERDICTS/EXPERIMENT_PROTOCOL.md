# UTD 1.4.0 Road–Ecology Closure — Experiment Protocol (pre-registered)

Campaign: `UTD_ROAD_ECOLOGY_CLOSURE`
Date of registration: 2026-11-17, before any formal gameplay run.
Candidate: `utdmod-1.4.0-road-ecology.jar`
SHA-256: `7e32b828e219fa569d9fae3ca0f2e05550246a137387ff6811e3e5d148cf85f8`
Pre-repair candidate preserved: `raw/PRE_REPAIR_CANDIDATE.jar`
SHA-256: `1b5c695ebe678a3a47f06d97732cd055e9a3b7404d1175145174ac954846cd4e`

## Status vocabulary

Every verdict uses exactly one of: **PASS / FAIL / INCONCLUSIVE / NOT EXERCISED /
NOT IMPLEMENTED / RUNTIME DISABLED**. Engineering verdicts and gameplay verdicts are
reported separately. A unit test, counter, equation or class-existence result is never
promoted to a gameplay PASS.

## Environment

| Item | Value |
|---|---|
| Server | Fabric 1.20.4, loader 0.15.10, Java 17, `localhost:25565`, RCON 25585 |
| Client | Minecraft 1.20.4, Fabric 0.18.1, Java 25, display `:1` |
| Motion driver | Baritone 1.10.4/1.10.7 (`#goto`, `#mine`) — real movement and block breaking |
| World | fresh world, seed `utdclosure20261117`, actual seed reported in preflight |
| Gamerules | doDaylightCycle=false, doWeatherCycle=false, doMobSpawning=false, randomTickSpeed=0, doFireTick=false, keepInventory=true, difficulty=peaceful |
| Instrumentation | observational only: `/utdserver ecology`, `/utdserver chunkinfo`, `/utdserver regions`, `/utdserver regioninfo`, `/utdserver perf`, server console `[ECOLOGY-RUNTIME]`, anvil world snapshots |

`randomTickSpeed=0` and fixed time/weather remove stochastic terrain noise so that any
surface change is attributable to the two production subsystems under test. They are
documented experimental controls, not diagnostic overrides inside production code.

## Sites

* **Road site**: `x ∈ [864,927]`, main lane `z = -268`, extra lanes `z = -262,-258,-270`.
  Plains/forest edge, natural soil, a mix of open columns and columns under leaf/short-grass
  cover. Four chunks along x (`cx 54..57`, `cz -17`).
* **Ecology site**: forest `x ∈ [176,207]`, `z ∈ [160,191]`, ~198 trunk blocks, no water.

The sites are >700 blocks apart so road wear and ecological succession cannot be confused.

## Pre-registered predictions (from the theory audits)

* **T1 (multi-vector)** At equal weighted ecology energy, `SuccessionState` trajectories are
  identical because the model consumes only the scalar weighted sum. Only the dominant-vector
  surface treatment should differ. This is an engineering prediction, testable only with the
  production reference/simulation harness — not by two live arms with unequal energy.
* **T2 (S/baseline)** `S` is structural resistance and `B` is the baseline field term; neither is
  a free tuning knob. Isolated production-equation tests must show that changing only `S` changes
  `T` only through the documented term, and that a missing sample is `ABSENT`, never zero.

## Experiment matrix

| ID | Defect / question | Live experiment | Primary acceptance | Status on registration |
|---|---|---|---|---|
| R0 | harness validation | 2 pilot passes, separate pilot world | route walkable; exposure deposited; worn columns appear | run before formal registration (pilot only, excluded from geometry) |
| R1 | D2 spatial coverage | 12 back-and-forth passes on main lane + 2 passes on each of 3 extra lanes | ≥2 exposed cells/chunk; ≥2 distinct cursor values; ≥2 worn z-rows per chunk | PASS criteria pre-registered |
| R2 | D4 composition | sustained traffic in R1 to road stage | band `[0.65,0.80)` → `coarse_dirt`, zero `dirt_path` in road-stage cells | PASS criteria pre-registered |
| R3 | D3 cover resolution | R1 route crosses covered soil | ≥30 % of pre-run covered soil columns worn; no road block written at a cover position | PASS criteria pre-registered |
| E1 | D1 activation | concentrated real felling/mining at ecology site | `regional_succession_updates>0`, `local_succession_updates>0`, `blocksApplied>0`, stage ≠ HEALTHY, world block change | PASS criteria pre-registered |
| E2 | D1 recovery/persistence | region state captured, server restart | identity/age/maturity survive; no spurious CREATED | PASS criteria pre-registered |
| E3 | multi-vector equal energy | production reference harness (not live) | identical trajectories at equal energy | ENGINEERING only |
| E4 | `S` / baseline | production reference harness + isolated equation tests | documented term behaviour; missing≠zero | ENGINEERING only |
| P1 | persistence | save → stop → restart → teleport to region | D5 criteria | PASS criteria pre-registered |
| F1 | performance | `/utdserver perf` idle and loaded | no tick overrun regression attributable to repair | PASS criteria pre-registered |
| G1 | regression | full log review | no UTD exceptions/NPEs/contract violations | PASS criteria pre-registered |

## Falsification rules

* D1 FAILS if `registered=false`, or if counters stay zero while a region exists and history
  counters increase, or if no world block changes under sustained severe disturbance.
* D2 FAILS if any traversed chunk shows a single advancing cursor shared by cells, or if fewer
  than two distinct cells receive exposure, or if worn columns are confined to one 4×4 cell row.
* D3 FAILS if covered soil columns cannot be worn at all while equivalent open soil is worn, or if
  the mod writes a road block at the cover's own position.
* D4 FAILS if any road-stage band column remains `dirt_path`, or if a `coarse_dirt` column is
  downgraded to `dirt_path`.
* D5 FAILS if the identity is absent after restart, age/maturity reset, `totalRegionsCreated`
  increments for a restored identity, or a CREATED event is emitted for it.

Any experiment that cannot be run safely or cannot isolate its cause is recorded as
NOT EXERCISED or INCONCLUSIVE, never PASS. No coefficient, threshold or definition is changed
to produce a PASS.

## Raw evidence policy

All raw ledgers, snapshots, logs and screenshots are written under this campaign tree.
World saves used for measurement are read-only Anvil scans of the experimental server world.
The installed client instance is only used to run the client; it is not modified during the
experiments, and the installed candidate hash is recorded before and after.
