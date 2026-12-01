# UTD field model: what to preserve, why the candidate changed, and spatial probe v2

**Status:** source-informed comparison and bounded numerical probe. This is not a production patch, not a Fabric integration test, and not final balance.

## 1. Decision in one sentence

The project is **not being replaced by a different idea**. We are separating the field's intended mechanisms from equations that currently fail to express them, then testing a cleaner equation core before porting it back into the existing UTD implementation.

## 2. What the earlier work was trying to do—and what remains valuable

The supplied `utdmod.zip`, `simulation_lab.zip`, and `ziz.txt` represent several distinct strands of work. They should not be treated as one validated implementation.

### A. The original coupled field

The Java snapshot has local state variables A (activation), M (memory), D (field depth), S (structural resistance), and B (baseline), integrated together with event input, spatial stencils, and transport. Its design intent includes:

- **Nonlinear feedback:** memory and depth alter susceptibility/response, while activation and persistent state influence later evolution.
- **Spatial dynamics:** neighboring chunks affect a local chunk through a stencil and transport kernel.
- **Adaptive persistence/capacity:** memory affects how much depth can be supported; organization and activity gate some growth.
- **Homeostasis/recovery:** dissipation, memory forgetting, depth decay/erosion, baseline relaxation, and resistance recovery should prevent permanent runaway.
- **Event-to-field coupling:** mining/combat and other events enter through the perturbation bridge rather than being hand-authored in the field equations.
- **Multi-aspect direction:** the modal/aspect system attempts to distinguish different causes instead of collapsing every event into one undifferentiated scalar.

These are substantive design directions. The problem is not that coupling, transport, or adaptive feedback are inherently bad. It is that some current equations couple variables in ways that violate the desired semantics or stability requirements.

### B. What the simulation lab contributed

The lab and audit materials are valuable as *research infrastructure*:

- parameter sweeps and operating-region characterization;
- time-series and recovery experiments;
- energy/contribution accounting to identify which terms keep a field active;
- spatial linearization/eigenvalue analysis to detect transport-driven instability;
- explicit acceptance criteria and reproducibility scripts;
- a way to compare equation changes without launching Minecraft for every experiment.

But the archived reports are not all reliable validations. For example, the archived `RECOVERY_ANALYSIS.md` reports A around 954 and M/D around 2880, which is inconsistent with the intended bounded state range and the current Java clamp. The hybrid-relaxation report also shows identical baseline and hybrid trajectories despite claiming a meaningful hybrid difference. Those artifacts are evidence of earlier experimental direction, not evidence that those equations passed their intended tests.

### C. The defects that justified changing the equation core

1. **Depth was not a historical ledger.** It had direct activation-driven growth and other positive terms. A short disturbance could start accumulating D immediately; the growth rate was too high for the intended meaning.
2. **Depth's moving capacity and losses allowed rapid reorganization/collapse.** The formula `dynamicDmax = depthMaximum + depthCapacityFromMemory * M/(1+M)` changes the depth-growth ceiling with M. The capacity term alone does not prove why every collapse occurs, but the complete equation allows D to rise quickly and then drain. That contradicts the required persistent-ledger behavior.
3. **Memory formation was spatial-contrast-sensitive.** A local activation peak multiplier can suppress memory even during sustained activity when neighboring chunks have similar A. That may be useful for a separate spatial-pattern mechanism, but it should not silently define whether sustained local activity is remembered.
4. **Resistance was too dependent on M and D.** A `min(M/(1+M), D/(1+D))`-style growth law makes S follow the smaller of two other variables. That does not implement an independently testable response to abrupt bursts versus steady activity.
5. **Baseline was local in the derivative.** The intended B is a slow regional summary. A local B state plus global telemetry statistics is not equivalent to a regional evolving baseline.
6. **Transport needs a mathematical invariant.** The supplied source and current public-main implementation calculate destination-side positive neighbor stimulation rather than equal-and-opposite edge fluxes. That can create activation rather than redistribute it. A separate audit reports a claimed newer fix, but the supplied snapshot and current public main do not establish that fix as production code.
7. **Input magnitudes were not calibrated as a stable contract.** A raw recent-event counter multiplied event strength, so input depended on event count and integration cadence rather than a documented event-rate signal.

## 3. What the candidate deliberately changed

The first candidate reduced the model to transparent, bounded laws with separated timescales. It deliberately removed or postponed mechanisms that made the intended behavior hard to isolate:

- no memory-dependent moving depth ceiling;
- no direct fast A pulse that can drive D rapidly;
- a continuous-above-threshold timer for memory;
- independent slow D decay;
- burst-sensitive, slowly recovering S rather than an algebraic follower of `min(M,D)`;
- a regional B concept rather than treating a single chunk as a real region;
- explicit separate aspect channels as a future coupled extension, not silently blended inputs.

That was a **diagnostic simplification**, not a decision to delete the original architecture. The first candidate was incomplete because it had no spatial graph or corridor transport. Probe v2 addresses that omission with a small conservative graph.

## 4. Probe v2: depth is driven by more than memory

For chunk c, the probe tracks A, M, D, S, a filtered activation exposure E_A, and filtered absolute transport throughput E_F. The key candidate law is:

\[
\frac{dD_c}{dt}=\Big[k_A E_{A,c}+k_M M_c+k_F\,\phi(E_{F,c})\Big](1-D_c)(1-\gamma_S S_c)-\frac{D_c}{\tau_D}
\]

where \(\phi(E_F)=E_F/(E_F+E_{1/2})\).

Interpretation:

- **Filtered activation exposure** lets many small events slowly accumulate D even if they never keep A above the Memory threshold.
- **Memory** adds a separate persistent-history contribution; it is not the only source of D.
- **Absolute transport throughput** measures activity passing through the chunk. It uses absolute edge flow, not signed net flow, so two corridor flows in opposite directions do not cancel as exposure.
- **Structural resistance** attenuates the depth source rather than being inferred from D.
- **Explicit slow decay** controls how D fades. A change in M does not directly lower D's carrying capacity.

Transport itself is modeled as symmetric pairwise flux on each edge:

\[
F_{ij}=g_{ij}(A_j-A_i),\qquad F_{ji}=-F_{ij}.
\]

The probe computes every edge contribution from the same tick-start activation snapshot and checks that the graph sum of transport is zero within numerical tolerance. This is an invariant for this probe, not proof that production Java has the same behavior.

The regional B proxy is a slow average over the three simulated chunks. It is intentionally not presented as a valid production region implementation.

## 5. Actual probe v2 results

The script was executed and its built-in checks passed. Parameters are exposed in `utd_spatial_field_probe_v2.py`; they are provisional calibration values.

| Scenario | Peak M at center | Final D at center | What it tests |
|---|---:|---:|---|
| One ordinary event, then quiet for 1 h | 0 | 0.000013 | A pulse is visible; one event leaves negligible depth |
| 0.5 small events/s for 3 h, isolated center | 0 | 0.010675 | D can accumulate from repeated small activation without Memory |
| Same local activity with two transport links | 0 | 0.044629 | Corridor throughput adds a persistent trace; D is about 4.18× the isolated case in this setup |
| Activity enters from both corridor endpoints, no local center events | 0 | 0.037972 | A chunk can develop D from repeated transport exposure even without local mining or Memory |
| 5 small events/s at center for 20 min, then 40 min quiet | 0.480230 | 0.020214 | Sustained activation forms Memory; D stays after activation fades |

The single-event peak A captured at 0.1-second sampling was 0.01625. The low-activity cases did not cross the Memory threshold and produced M=0 in this probe. The sustained-site case reached peak M≈0.48, then M fell during the quiet period while D remained.

### What these results do establish

- The candidate can represent **small events, repeated sub-threshold activity, corridor throughput, and sustained memory formation** as distinct cases.
- Depth is not mechanically dependent on M alone.
- One event produces a negligible D change in this parameterization.
- Pairwise transport is conservative in the probe's three-node graph.

### What these results do not establish

- They do not prove final gameplay balance or the correct D accumulation rate.
- They do not cover arbitrary chunk graphs, unloaded-chunk boundaries, Minecraft persistence, actual event rates, aspect-specific channels, or a spawn-to-Ender-Dragon schedule.
- The model has only three nodes and a simplified transport network. Its corridor factor is a proposed proxy for throughput and must be calibrated against the intended substrate interpretation.
- The code has not been ported into Java or tested against the live Fabric runtime.

## 6. Comparison with current public GitHub main

Repository inspected: `https://github.com/brayo003/utdmod` (public `main` at the time of this review). The relevant current-main files are:

- [`FieldDerivative.java`](https://github.com/brayo003/utdmod/blob/main/src/main/java/com/utdmod/tension/FieldDerivative.java)
- [`SubstrateTransport.java`](https://github.com/brayo003/utdmod/blob/main/src/main/java/com/utdmod/tension/SubstrateTransport.java)
- [`ParameterSet.java`](https://github.com/brayo003/utdmod/blob/main/src/main/java/com/utdmod/tension/ParameterSet.java)
- [`FieldDerivativeParityTest.java`](https://github.com/brayo003/utdmod/blob/main/src/test/java/com/utdmod/tension/FieldDerivativeParityTest.java)

The current-main `FieldDerivative` still has direct activation-driven depth coupling, the memory-dependent `dynamicDmax`, and baseline-persistence contributions to D. The current-main `SubstrateTransport` still sums destination-side positive neighbor stimulation with local multipliers; it does not implement the symmetric equal-and-opposite pairwise edge flux required by the conservative contract. The visible test inventory contains parity/fidelity/port tests, but no `TransportStabilityTest.java` was found in the current-main tree. This does not establish what may exist in an unpushed local checkout.

Therefore the accurate status is: **the research and probe work is an advancement; production-main is not yet shown to have adopted the conservative transport contract or the new ledger equation.** The probe should guide a bounded production change, not be mistaken for one.

## 7. Keep / replace / postpone decision

### Keep
- The A/M/D/S/B conceptual roles.
- A coupled field, spatial stencil, event bridge, telemetry, persistence, and gameplay interpretation layer.
- Parameter sweeps, energy audits, spatial stability tests, and reproducible reference simulations.
- Aspect-resolved inputs and the research bridge, after end-to-end behavior is tested.
- Explicit regional evolution and transport, once the invariants are satisfied.

### Replace or rework
- The current depth-growth law and moving D capacity.
- The current destination-only positive transport with symmetric pairwise redistribution.
- Raw recent-event count multipliers with calibrated, bounded event-rate inputs.
- Memory's dependence on being a spatial peak, unless that is a separate, explicit spatial-pattern effect.
- Resistance as a follower of `min(M,D)`; it needs its own burst/recovery law.
- Per-chunk B if the design requires regional B.

### Postpone until core dynamics pass
- Final thresholds for `STABLE` / `STRAINED` / higher gameplay states.
- 10,000-player-equivalent balance claims.
- More aspect types and cross-aspect coupling constants.
- Detailed survival-progression balance from spawn through the Ender Dragon.

## 8. Next work gate

Before using these values in production, expand the probe to a 2D grid and test 1×1, 1×N, 3×3, 5×5, irregular graphs, and two-corridor topologies. Add conservation, positivity, no-input stability, long-run boundedness, one-event, sub-threshold repetition, sustained activity, recovery, and spatial-ablation tests. Then compare the candidate and production Java from identical initial states and input schedules. Only after those pass should the equation core be ported and the real Minecraft event magnitudes calibrated.
