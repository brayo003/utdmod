# UTD Field Audit and Corrected-Model Hypothesis

**Status:** source-informed first hypothesis and bounded numerical probe. Not a production patch, not a Fabric integration test, and not a claim that a 10,000-player server has been validated end-to-end.

## 1. What was inspected

The supplied `utdmod.zip`, `ziz.txt`, and `simulation_lab.zip` were inspected. The Java source checked includes:

- `utdmod/tension/FieldDerivative.java`
- `utdmod/tension/ParameterSet.java`
- `utdmod/tension/SubstrateState.java`
- `utdmod/tension/ChunkTensionData.java`
- `utdmod/tension/ChunkTensionManager.java`
- `utdmod/tension/SubstrateTransport.java`
- `utdmod/tension/AspectType.java`
- `utdmod/tension/ModalState.java`
- `utdmod/research/AspectContributionTable.java`
- `utdmod/research/ResearchPerturbationBridge.java`
- `utdmod/event/TensionEvents.java`
- `simulation_lab.zip: utd_substrate_sim.py`
- `simulation_lab.zip: output/hybrid_relaxation/ENERGY_AUDIT_REPORT.md`
- `simulation_lab.zip: output/hybrid_relaxation/RECOVERY_ANALYSIS.md`
- `simulation_lab.zip: output/parameter_space_characterization/OPERATING_REGION_REPORT.md`

The lab archive contains useful experiments, but some reports are internally inconsistent with their own described trajectories. For example, `RECOVERY_ANALYSIS.md` reports final A≈953.9 and M,D≈2880, beyond the intended state range, while the current Java field clamps at 4.0 and the lab reference defines lower maxima for M and D. Those results cannot be treated as validation of the current production field without tracing the exact script/version and parameters that generated them.

## 2. Source audit: what the current equations actually do

### A — Activation

In `FieldDerivative.computeUnified`, local activation contains:

- external input multiplied by susceptibility;
- response gain that rises with memory and depth;
- incoming transport and a spatial activation-Laplacian term;
- linear dissipation with low-state coefficient 0.015, plus nonlinear `0.04*A*A`.

The substrate is integrated every five Minecraft ticks (0.25 seconds) in `ChunkTensionData.integrateAllSubstrateStates`.

At low A, with M and D near zero and no transport, the linear term alone gives an e-folding time of roughly `1 / 0.015 = 66.7` integration steps, or about 16.7 seconds. Nonlinear dissipation makes the decay faster at higher A, but the low-amplitude tail is longer than the intended 1–5 seconds. Transport and susceptibility can further change the observed trajectory.

### M — Memory

`computeMemoryFormation` begins forming memory when `A > memoryFormationThreshold`, currently 0.02. It has no ten-second continuous-activity requirement. In `computeUnified`, formation is multiplied by a spatial activation-peak factor derived from the activation Laplacian. This means memory formation depends on both local activation and the neighboring pattern; a high local A value alone does not fully determine the formation term.

Memory decay is a state-dependent expression, not a simple fixed half-life. At low A and low M, the production defaults give an approximate decay e-folding time around 10 minutes, before retention and spatial effects. That is broadly minutes-scale, but the threshold semantics do not match the proposed “sustained for about ten seconds” rule.

### D — Depth

The production depth derivative has several simultaneous contributions:

- positive direct activation coupling, `0.04 * A/(1+A)`;
- positive memory/activation coupling;
- organization-gated depth growth;
- positive baseline coupling while the persistence gate is active;
- negative `depthSelfDamping * D`;
- negative `v3FieldDepthDecay * D`;
- erosion and spatial depth diffusion.

The dynamic capacity is `depthMaximum + depthCapacityFromMemory * M/(1+M)`. It does not by itself force D to fall as M rises; rather, it raises the permitted capacity. However, the overall equation is not a clean historical ledger because D is driven directly by current A, is damped/eroded, and its growth law changes with current M and organization. The observed collapse in `ziz.txt` is evidence that the complete trajectory is wrong for the intended meaning, even if “memory-dependent capacity” alone is not a sufficient explanation for every part of that trajectory.

With the shipped values, the direct depth source can accumulate depth even when memory has not formed. The combined linear loss coefficient from `depthSelfDamping=0.0001` and `v3FieldDepthDecay=0.00002` is about 0.00012 per integration step when other terms are absent. Its e-folding scale is about 34.7 minutes, not hours or days. Thus current depth is neither purely cumulative nor as slow-decaying as the proposed long-lived ledger.

### S — Structural resistance

S is a separately stored state, but its growth is defined through `min(M/(1+M), D/(1+D))`; both memory and depth must be present. Damage is driven by external input above a threshold. This is a plausible starting mechanism for a consolidation variable, but it does not yet implement the stated distinction between sharp bursts and steady sustained activity. The equation should penalize abrupt forcing, not merely treat a high sustained activation plateau as a burst.

### B — Baseline

B is a **per-chunk state** in `FieldDerivative`, driven by that chunk's A, M, D and its own relaxation terms. It is not the spatial/regional average described in the intended design. `TensionManager.recompute` does calculate global summary statistics over loaded chunks, but those summaries are derived metrics and are not the evolving B variable. These concepts must not be conflated.

### Transport caveat

`SubstrateTransport` computes pairwise-looking fluxes from symmetric conductances, but `computeIncoming` then applies destination-local attenuation factors (including a factor depending on the destination A and a depth modulation) after summing the fluxes. Those destination-dependent multipliers generally destroy exact graph-sum conservation even if the undamped pairwise fluxes are equal and opposite. A symmetric raw flux formula is not, by itself, proof that the production transport term conserves total activation. The exact current transport path needs a graph-sum test against production Java before it can be called fixed.

## 3. Injection magnitude: the current contract is not stable enough

`ChunkTensionManager.addMiningTension` currently assigns approximate base impulses:

| Event/block class | Base impulse |
|---|---:|
| fallback block | 0.008 |
| stone | 0.042 |
| common ore/debris fallback | 0.052 |
| coal ore/block | 0.056 |
| deepslate | 0.048 |
| deepslate ore | 0.078 |
| emerald ore | 0.09 |
| diamond ore | 0.11 |
| ancient debris | 0.14 |

It then applies `1 + 0.12 * recentMiningRate`. The recent rate is incremented for every mining event and decays by 0.98 per integration step. This is not a calibrated event-rate measure with a clear unit; it is an event counter with exponential decay. Under repeated mining, it increases the input magnitude and can make the actual impulse much larger than the base table suggests.

The current local field uses `external * susceptibility * responseGain`, so a fresh isolated chunk does not receive the full external value as A. But the injection is also affected by the history multiplier, the A response, spatial transport, and the later couplings into M and D. Therefore, a base impulse table alone does not specify the gameplay effect.

**Proposed input contract:**

1. Each event type has a named, dimensionless magnitude in a documented range and an aspect signature. No uncapped linear event-count multiplier.
2. Separate the instantaneous event pulse from a bounded recent-event-rate signal. One event must be small; sustained high event rates can raise A through an explicit saturating activity-rate response.
3. Rate memory must be measured in events/second (or a clearly named equivalent), not a raw count whose meaning depends on integration cadence.
4. Calibrate magnitudes against target trajectories: single stone pulse; ordinary mining rate; high-speed mining; combat; portal use; movement; and mixed activity. Use actual Minecraft event frequencies, not arbitrary input=1 assumptions.
5. Log requested magnitude, rate multiplier (if retained), applied magnitude, aspect vector, and resulting ΔA/ΔM/ΔD. This is required to explain the field in game.

A useful mathematical design is a small event pulse plus a bounded rate-driven target:
`A_target = A_max * r / (r + r_half)`, with A relaxing toward that target on a seconds-scale. `r` is a short-window event rate, not the long-term memory variable. This allows one event to be small while sustained activity can raise A substantially without making every single event huge.

## 4. Proposed field laws

These are hypotheses to test, not source facts.

Let `i` denote an aspect and `c` a chunk. For the first calibration pass, use normalized `A_i, M_i, D_i, S_i ∈ [0,1]`.

### Activation: fast response, bounded input

`dA_i/dt = (A_target_i(r_i) - A_i)/tau_A + event_pulses_i`

- `tau_A` target: about 1.5 seconds, with an acceptance test that A returns below 5% of peak within 1–5 seconds after the activity-rate drive ends.
- A single ordinary mining pulse should be small (initial test pulse 0.025 in normalized A units).
- Sustained event rate raises `A_target`; it is not achieved by giving every ordinary block a huge impulse.
- Spatial transport must be conservative before it is added to this local law.

### Memory: a time-qualified buffer

Use a continuous-above-threshold timer `q_i`. It rises only while A_i remains above a threshold and resets when A_i falls below it. Memory formation is disabled until `q_i ≥ 10 seconds`.

`dM_i/dt = k_M * A_i * (1-M_i) * gate(q_i) - M_i/tau_M`

- `gate(q_i)=0` before ten continuous seconds; it then ramps smoothly to 1 over a short, specified interval to avoid a discontinuous jump.
- `tau_M` target: 20 minutes e-folding decay.
- `k_M` must be calibrated so A≈1 sustained for 60 seconds produces M around 0.4, not by asserting that it will. The current prototype uses 0.009/s as a starting value; the acceptance test decides whether it stays.

This makes memory an integrator of sustained excitation, not a follower that forms immediately from any activation crossing.

### Depth: slow historical ledger

`dD_i/dt = k_D * M_i * (1-D_i) - D_i/tau_D`

- `tau_D` target: one week e-folding decay for the initial probe.
- No memory-dependent moving maximum that can reduce already accumulated D.
- No direct fast A-to-D term in the first model. A affects D through memory, which forces depth to represent persistent history rather than every transient spark.
- Initial `k_D=5e-6/s` is a calibration seed chosen to put sustained activity on an hours-scale. It is not a validated final constant.

The key invariant is: during a quiet period, D should remain nearly unchanged over minutes while M decays; positive activity may add D slowly, and D must not rapidly collapse because M changed.

### Structural resistance: burst damage versus consolidation

Use the *rate of change* of activation to identify a burst, rather than treating all high A as a burst.

`dS_i/dt = k_S * M_i * D_i * (1-S_i) - k_B * max(0, dA_i/dt - b_0)^2 - S_i/tau_S`

- Rapid rises in A damage S.
- A sustained high A plateau does not continuously count as a burst.
- Persistent memory plus accumulated depth gradually rebuilds S.
- S attenuates future event-driven input by a bounded factor.
- The first prototype uses a six-hour recovery scale and intentionally slow formation. This needs a burst/steady-input test matrix before adoption.

S is not defined as `min(M,D)`. M and D provide evidence for consolidation, but S has its own state, damage law, and recovery law.

### Baseline: regional statistic, not another local counter

For region `r`, calculate a spatial mean from persistent per-chunk conditions:

`P_c = Σ_i w_M M_{c,i} + Σ_i w_D D_{c,i} + Σ_i w_S (1-S_{c,i})`

`dB_r/dt = (mean(P_c over eligible chunks) - B_r)/tau_B`

- B should not react materially to one chunk's short activation pulse.
- `tau_B` starts on a many-hours/day scale.
- Define the eligible chunk set, weighting, and region radius explicitly.
- Do not substitute `TensionManager`'s current global mean tension for B without changing the model definition.

## 5. Multi-aspect vector: how it should actually help

The current `AspectType` has `EXTRACTIVE` and `COMBATIVE`. `AspectContributionTable` assigns different input signatures, but the modal intensities are stored and integrated separately from the main A/M/D/B/S field. That is not yet a full aspect-resolved substrate.

Proposed input vector:
`u_c = [u_extract, u_combat, u_thermal, u_arcane, ...]`

For every aspect `i`, track at least `A_i, M_i, D_i`; use `S_i` if resistance is aspect-specific. Event metadata selects an aspect and magnitude, rather than adding the same scalar to all channels.

Examples:
- stone/ore extraction → mostly extractive input;
- mob combat → combative input;
- portal travel → dimensional/arcane input if that aspect is defined;
- ordinary movement → near-zero environmental input, or no field injection unless a measured gameplay purpose is specified.

Do not add thermal/arcane channels merely as labels. Each channel must have: a defined event map, units/normalization, decay/formation law, visual/actuator meaning, and tests proving it changes only the intended channel unless an explicit cross-coupling coefficient is enabled.

For a first production-safe version, keep cross-aspect coupling sparse and explicit:
`dA_i/dt = local_i + transport_i + Σ_j C_ij * bounded(M_j,D_j)`
with `C_ij=0` unless a gameplay hypothesis justifies the interaction. This prevents mining history from automatically becoming combat pressure.

## 6. Numerical probe and what it says

The attached `utd_field_source_vs_hypothesis.py` runs a deterministic representative-chunk comparison and writes `utd_field_source_vs_hypothesis.csv`.

Important limitations:
- The current-equation branch transcribes the local terms and current defaults but omits the spatial stencil and transport. It is not a reproduction of the complete production grid.
- The candidate branch is a hypothesis with explicit event-rate smoothing and time-qualified memory. It is not an implementation of the Java source.
- The 10,000-player cases are *representative density scenarios*, not a claim that all 10,000 players behave identically. One scenario assumes one player per 10,000 chunks at 0.5 mining events/s each; another assumes 10 players per 1,000 chunks at 0.5 events/s each, i.e. 5 events/s per chunk. Real gameplay has a distribution of player density, actions, and loaded chunks.

Results from the probe:

| Scenario after | Current local-equation probe | Candidate hypothesis |
|---|---:|---:|
| One stone impulse, 60 s | D≈0.020; M≈0 | D≈0; M≈0 |
| One player, 0.5 mining events/s, 3 h | M≈1.286; D≈2.446 | M≈0.792; D≈0.041 |
| 10 players sharing a chunk, 5 events/s/chunk, 3 h | M≈1.989; D≈2.651 | M≈0.915; D≈0.047 |
| 10,000 players spread over 10,000 chunks, same per-chunk rate as one-player case | Same representative chunk trajectory as one-player case | Same representative chunk trajectory as one-player case |
| 10,000 players across 1,000 chunks, same per-chunk rate as 10-player hotspot case | Same representative hotspot trajectory | Same representative hotspot trajectory |

The one-stone comparison is the clearest qualitative result: the current local equation continues to add depth from a transient activation even though memory never forms; the candidate ledger does not. In the current model, repeated activity drives D near its configured upper range in the isolated local probe. The candidate D stays on the intended hours-scale under the chosen test rates.

These numbers are not a final balance verdict. The current branch's source-term approximation is enough to expose the direct A→D accumulation path, but only a production-Java test with the actual event cadence and spatial transport can determine exact values. Likewise, the candidate values are useful only as calibration probes.

## 7. What 10,000 active players actually changes

Player count alone is not a forcing term. Field evolution depends on:
1. how many events each player generates per second;
2. which chunks receive those events;
3. whether players repeatedly perturb the same chunks or disperse;
4. the event aspect vector and magnitude;
5. whether transport conserves state and how far it spreads;
6. the spatial definition of B.

If 10,000 players are distributed across 10,000 chunks, a representative chunk can behave much like a one-player chunk; the regional mean sees many such chunks. If they concentrate into 1,000 chunks, the local event rate is roughly ten times higher and the hotspot response changes. The region must not become globally strained merely because the server has many players. Regional B should change only in proportion to the aggregate persistent state and should dilute isolated hotspots according to an explicit spatial weighting rule.

The next server-level experiment should sample realistic per-player event distributions and map them to chunks, then compute the region aggregate over that spatial field. This is a field-dynamics experiment, separate from performance/load testing.

## 8. Acceptance tests before replacing production equations

1. One stone break: A pulse is small; A falls below 5% of peak within 1–5 seconds; no meaningful M/D/S/B jump.
2. Repeated ordinary mining: A reflects rate, but one event never behaves like a sustained site.
3. Memory formation: no M formation before ten continuous seconds above its activation criterion; interrupted activity resets or decays the qualifying timer according to a declared rule.
4. A≈1 for 60 seconds: M reaches the specified target band (initially around 0.4); then M decays over minutes after activity stops.
5. Depth: negligible response to one event; gradual rise over hours; little change over minutes of rest; no sudden collapse when M changes.
6. Resistance: sharp A rises lower S; sustained non-bursty activity with M and D present rebuilds S; S measurably reduces later input.
7. Baseline: tested on multiple chunks; a single-chunk pulse has negligible effect on regional B; clustered and dispersed activity produce distinguishable, explainable regional averages.
8. Transport: run production Java tests on 1×1, 1×N, 3×3, 5×5 and irregular graphs; verify graph-sum conservation to a stated tolerance, positivity without silent clamp loss, and long-run no-input stability.
9. Multi-aspect: extraction does not raise combat memory; combat does not raise extractive depth; any cross-coupling must be explicitly configured and tested.
10. Gameplay progression: replay a measured spawn → base → mining → Nether → End sequence with event magnitudes logged. Calibrate thresholds against that trajectory before deciding when a region becomes strained.
11. Server distributions: test both dispersed and hotspot event distributions at 10,000-player-equivalent input rates. Report local percentiles and regional aggregate, not just a single global scalar.

## 9. Decision

The current field is not yet coherent with the intended semantics. The strongest source-level mismatch is that D receives direct current-activation growth and has a sub-hour effective linear loss scale, while the intended D is a slow historical ledger. Memory lacks the explicit sustained-duration gate. B is local rather than regional. The injection multiplier has no clean event-rate unit. The aspect modal state is not yet a complete aspect-resolved main field. The transport path still needs an exact production graph-sum check because destination-local post-scaling can break conservation.

The proposed equations above are a testable replacement hypothesis, not a claim of a finished solution. Do not patch production from this document alone. First run the acceptance matrix against the hypothesis, then port only the laws that pass. Keep the event-to-input trace and production-Java transport tests as hard gates.
