# UTD Field Contract and Coupling Specification — v1

**Status:** Research contract for implementation planning. Not production code and not a claim that every rule is already implemented in `utdmod.zip`.

## 1. Design decision

Use the existing UTD field as the spatial engine and the hybrid research probe as the behavioural reference. Do **not** replace the rich spatial model with a simple graph-only flow model.

Preserve and recalibrate:
- local gradients and Laplacians;
- curvature / higher-order neighborhood response;
- neighborhood organization and coherence;
- spatial diffusion, erosion and state-dependent transport;
- coupled feedback between Activation, Memory, Depth and Baseline;
- the interpretation-to-actuator separation.

Correct or extend:
- qualify Memory formation by sustained exposure, not a single threshold crossing;
- make Depth a persistent ledger driven by filtered Activation, Memory, absolute transport throughput, and aspect history;
- ensure changing Memory-dependent capacity does not itself force existing Depth to collapse;
- make Resistance respond to burst magnitude/rate while only forming above neutral through sustained, low-burst, coherent activity;
- make Baseline explicitly regional (or clearly separate local baseline from regional baseline);
- connect aspects to the main field and interpretation deliberately, rather than leaving them as a sidecar.

## 2. State meanings and range contract

| Symbol | Meaning | Proposed stored range | Timescale / semantic contract |
|---|---|---:|---|
| `A` Activation | Current local disturbance/response | `[0, 4]` in the hybrid probe; production range must be explicitly versioned | Fast response; one isolated event decays within seconds; repeated events overlap |
| `M` Memory | Medium-term persistence of sustained/replenished activity | `[0, 2]` in the hybrid probe | Forms only after a continuous qualification window; decays over minutes; spatial sharpening is retained but bounded |
| `D` Depth | Historical ledger of accumulated disturbance and throughput | `[0, 5]` in the hybrid probe | Slow accumulation/decay; must not collapse merely because M falls; can exceed 1 |
| `S` Structural Resistance | Resistance to future abrupt forcing; neutral equilibrium at `0.5` | `[0, 1]` | `0` = fully compromised; `0.5` = neutral/recovered reference; `>0.5` = elevated resistance; `1` = maximum resistance |
| `B_local` | Optional local baseline signal | `[0, 2]` if retained from existing design | Must not be confused with regional average |
| `B_region` | Slow aggregate of persistent regional conditions | `[0, 1]` normalized semantic in API | Hours/day response; transient A spikes must have negligible effect |
| `U_i` aspect state | Channel-specific activity/history, e.g. industrial, thermal, arcane | `[0, 1]` per channel in the probe | Each channel has its own mapping, decay and spatial transport |

**Range warning:** the existing archive permits `D > 1` and uses memory-dependent capacity. The candidate probe uses a hard maximum of `5` and a moving capacity that ranges from approximately `2` to `5`; it is not clamped at `1`. Do not silently rescale the raw D consumed by existing actuators. Add a normalized interpretation output while preserving a documented raw-state contract.

The proposed interpretation mapping is:
`deep_history = clamp(D / D_REFERENCE, 0, 1)`, where `D_REFERENCE` is a versioned, calibrated reference value—not automatically the hard maximum. This allows a consumer to reason about “historically deep” without knowing the raw range. A raw `D=0.83` is not inherently hard to reach just because a clamp is `1`; difficulty depends on accumulation coefficients, saturation and input history. In the v9 test, repeated mining at 0.5 events/s produced `D≈0.129` after 3h and `D≈0.413` after 12h. `D=0.83` was not reached in that 12h run, so the time-to-0.83 remains uncalibrated.

## 3. How indirect effects emerge from coupled equations

Indirect emergence is not magic and not arbitrary: it occurs when a state changes another state's rate, and that changed state later feeds back into the first state or into spatial neighbours.

Example chain:
1. Mining raises `A`.
2. Repeated `A` replenishment raises filtered exposure `E_A`; only sustained qualifying activity forms `M`.
3. `M` increases the rate at which `D` accumulates and can reduce its effective decay.
4. `D` and neighborhood organization alter resistance formation and local transport/erosion.
5. `S` attenuates later event injection, changing future `A`.
6. Spatial gradients move or redistribute A/M/D and alter local organization.
7. The region's persistent aggregate updates `B_region`, which can modestly alter susceptibility and memory formation.
8. Interpretation converts the resulting state and aspect signature into semantic outputs; actuators apply bounded effects.

This creates history-dependent feedback. It is richer than a counter because the same new event can have different effects depending on the region's prior history and spatial pattern. However, every feedback loop must be bounded and tested for runaway amplification, permanent lock-in and unintended cross-effects.

## 4. Coupling policy

### Activation
Retain the archive's state-dependent susceptibility/response and spatial transport. Effective injection is attenuated by resistance:
`E_eff = E * (1 - gamma_S * S)`, with `gamma_S` explicitly bounded. The finite-difference Laplacian/gradient terms remain part of the spatial engine; conservative pairwise transport is used as an invariant/reference for their intended net-flow behaviour, not as a replacement architecture.

### Memory
Use a continuous-above-threshold timer `q_M`. If A drops below the qualification threshold, reset or decay the timer according to an explicitly chosen rule. After `T_qual`, ramp formation smoothly over `T_ramp`. Formation still depends on A and may be modulated modestly by B and aspect activity. Retain bounded spatial diffusion/sharpening; do not permit anti-diffusion to create unbounded local spikes.

### Depth
Use an explicit historical drive:
`L_D = k_A * f(E_A) + k_M * f(M) + k_F * f(E_abs_flow) + k_U * f(aspect_exposure) + k_org * organization * f(A) + k_B * B_region * f(A,M)`.
Then apply saturation against a capacity `D_max(M)` and independent slow decay/erosion/diffusion.

Rules:
- `E_A` is a low-pass filtered Activation history.
- `E_abs_flow` is filtered absolute edge throughput, not net flow. Inbound and outbound flow cannot cancel the history of traffic.
- `aspect_exposure` is aspect-specific filtered history.
- `D_max(M)` may raise the rate-limiting capacity as M matures, but must not itself clamp D downward or erase existing ledger values.
- The direct terms and their rates must be calibrated so a single event contributes negligible D while hours of repeated disturbance accumulate measurable D.
- Retain neighborhood organization, erosion, curvature-informed disorder and spatial D diffusion as modifiers, not as substitutes for the explicit ledger.

### Structural Resistance
Define `S=0.5` as neutral. Values below neutral indicate damage/fragility; values above neutral indicate elevated resistance. `S=0` is maximally compromised and `S=1` maximally resistant.

Separate three mechanisms:
1. **Impulse damage:** a sufficiently large event increment damages S immediately.
2. **Burst-rate damage:** a smoothed event-rate signal damages S when forcing is repeatedly bursty.
3. **Stable formation:** only ongoing A, mature M and D, low burstiness, and sustained temporal qualification permit S to build above neutral. Neighborhood coherence should scale formation smoothly, not act as a brittle all-or-nothing gate.

M and D alone must **not** create elevated resistance after an old burst when current Activation is absent. They can be historical prerequisites, but the stable-formation gate requires ongoing, non-bursty activity. Separately, passive recentering may return damaged S toward `0.5` over hours even when A is absent; this is recovery to neutral, not new structural formation. Recenter is not a return to `1.0`, because `1.0` is the maximum-resistance state, not neutral.

### Baseline
Use two explicit concepts if needed:
- `B_local`: local persistent condition;
- `B_region`: regional aggregate of normalized M, D, fragility `(0.5-S)+`, and aspect history.

`B_region` must be computed over a documented region/chunk set, exclude transient A spikes or give them negligible weight, update slowly, and handle unloaded chunks deterministically. A 3x3 toy-grid mean is only a probe proxy; it is not a production region manager. If B feeds back into A/M, keep gains small and include a feedback-stability test.

### Aspects
Keep aspect state independent by channel, with explicit event mappings and separate decay/transport coefficients. Aspects should also modulate main-field formation where justified:
- A susceptibility can receive a small, bounded aspect-context modifier;
- M formation can be modulated by relevant aspect exposure;
- D ledger receives channel-specific exposure;
- S damage/formation should use channel-specific event burst signatures where the event semantics justify it;
- B aggregates normalized aspect history;
- interpretation retains the vector rather than collapsing to a single sum.

Default cross-aspect coupling is zero unless documented and tested. A shared effect may consume multiple aspects, but it should not erase their identities.

## 5. Spatial richness to preserve

The hybrid v9 probe retains a finite-difference stencil for Laplacian, gradient and curvature; local organization and disorder measures; diffusion/erosion; and pairwise conservative edge flux. These features can create:
- localized hotspots and spatial fronts;
- smooth and rough boundaries;
- corridor effects;
- diffusion versus persistence competition;
- coherent patches that form resistance differently from isolated noisy hotspots;
- distinct signatures that travel and decay at different rates.

The probe's coefficients are provisional. “More terms” does not automatically mean richer gameplay. Each term should survive an ablation test showing which pattern or interaction it contributes, and a stability test showing it does not produce unbounded or uninteresting lock-in.

## 6. Compatibility rules

1. Do not change raw ranges without a schema/version migration plan.
2. Do not let actuators depend directly on unversioned raw D thresholds.
3. Expose normalized semantic values and raw diagnostic state separately.
4. Keep the old interpretation pipeline operational while new semantics are introduced behind versioned API additions.
5. Do not port the six aspect channels as six decorative counters; persist them, define their lifecycle, and connect them to field/interpretation in tested ways.
6. The in-memory source provenance map in the research probe is not a persistence design.

## 7. Acceptance tests before Java implementation

- Single event: A decays within seconds; M is negligible; D increment is negligible.
- Sparse repeated events: M remains low if continuous qualification never occurs; D accumulates slowly.
- Sustained activity: M forms after the qualification window.
- Corridor: a node with no direct events can accumulate D from absolute throughput.
- Memory decay: reducing M must not make D collapse.
- S after old burst: M/D without current A do not form elevated S.
- S burst comparison: same total input concentrated into a sharp burst damages S more than distributed low pulses.
- Stable formation: sustained, low-burst, coherent activity gradually raises S above 0.5.
- Passive recovery: damaged S returns toward 0.5 without being forced to 1.0.
- Transport conservation: raw pairwise edge flux sums to approximately zero; any state-dependent non-conservative modifier must be explicit.
- Aspect identity: equal aggregate magnitude with different vectors remains distinguishable.
- Bounds: all state values remain within documented ranges.
- Compatibility: actuator semantics remain stable when raw D range/capacity changes.
- Performance/lifecycle: test loaded/unloaded chunks, save/reload, multiplayer, and large regions in Java.
