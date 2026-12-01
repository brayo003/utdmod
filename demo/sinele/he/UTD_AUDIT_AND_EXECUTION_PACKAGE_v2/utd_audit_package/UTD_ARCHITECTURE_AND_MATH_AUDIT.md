# UTD Architecture Decision Record, Mathematical Forensic Audit, and Kiro Execution Contract

**Prepared:** 2026-10-26  
**Project:** UTD Mod — Unified Tension Dynamics  
**Target:** Minecraft 1.20.4 / Fabric / Java 17  
**Production source reviewed:** supplied `utd_java_src.zip` (196 production Java files, 31 Java test files)  
**Public docs reviewed:** `brayo003/utdmod`, public main reference commit `a828d4248ea362228de0ee0ee3929d7fe4f79384` (2026-10-22)  
**Status:** No production source code was modified during this audit.

> This is a source-backed, reproducible audit. It distinguishes actual code, derived mathematics, historical telemetry, counterfactual simulation, and proposed architecture. The included Python script is not a Minecraft runtime test and does not validate Substrate-X as physical theory.

## 0. Executive verdict

UTD has a coherent foundation: a server-side per-chunk nonlinear state, synchronous spatial updates, a derived local-tension observation, a global summary, interpretation and gameplay actuators. It is not yet a reliable multi-aspect substrate system.

The supplied current Java source contains a partial modal implementation even though older Markdown describes multi-aspect as proposed/not implemented. It has exactly two hard-coded channels, `EXTRACTIVE` and `COMBATIVE`. These are persistent per-chunk intensities with transient input accumulators, not merely event metadata. They do not enter the five general substrate equations, but they do affect two gameplay actuators when enabled.

`UTDConfig.modalEnabled` defaults to false. No production assignment that enables it was found in the supplied source, and `utd-mod-config.properties` has no modal-enabled key. The modal pathway is therefore disabled by default in this snapshot; tests that set the flag manually do not prove a user-accessible production feature.

The architecture proposal describes a broader semantic goal: distinguish industrial, thermal, arcane, entropic, biological, hydrological and other causes, preserve provenance, and let independent mod systems interact through one shared substrate. The current two-value enum cannot express that design. Event provenance, general impulse, modal signature, applied result and resulting state change are not joined into one auditable event lifecycle.

### 0.1 Critical mathematical result

The current activation transport is incoming-only: a chunk receives positive activation transport from neighbors, but no corresponding amount is removed from the source chunk. Near zero, the per-neighbor linear coefficient in `dA` is approximately `0.0110363832351` per integration step. Local linear decay is `-0.015`.

For a fully initialized 3×3 grid, the largest eigenvalue of the linearized activation system is approximately `+0.0162495555` per integration step. That is positive: zero activation is linearly unstable on this connected initialized graph. A source-equation Python reimplementation seeded the center of a 3×3 grid with one `0.042` stone impulse, then supplied no more input. After the seed step followed by 1000 no-input integration steps (1001 total integration steps), center activation reached `0.4952335089`; mean memory reached `1.1160214461` and mean depth `1.7594586439`. These values are now reproduced by `utd_spatial_reproducibility.py`.

This does not mean an exact all-zero world spontaneously changes. Exact zero remains a fixed point. It means a small nonzero seed can amplify through the current initialized spatial graph without more external events. This is a P0 issue unless self-amplification is an explicitly intended, bounded, tested behavior.

### 0.2 Critical architecture result

There is no single authoritative input boundary. Inputs can enter through `ResearchPerturbationBridge`, `ChunkTensionManager`, movement fallback, `PlayerStateIntegrator`, `RitualBlock`, and forestry neighbor spreading. `ExperimentLogger.logPerturbationEvent` creates substrate state as a side effect. The integrator only processes positions already in `substrateStates`. Therefore telemetry/state initialization can affect whether a queued input is integrated, and forestry neighbor impulses can be queued for positions that have no state and are not scheduled.

The fix is architectural: one event-ingestion service must validate, gate, initialize, route and record every event. The integrator alone owns state transitions. Telemetry must observe the chain without creating gameplay state.

### 0.3 Critical evidence result

The supplied gameplay package contains 1007 mining events, but every event's logged magnitude is `0.0`. Run metadata has unknown commit/version. Sampled substrate snapshots show nonzero state before any logged mining event for many chunks. All 3817 actuator-decision rows use ticks from 61898 to 76983 while the session final server tick is 15093. These logs are useful historical evidence, but not a clean baseline or exact causal replay.

### 0.4 What is established and what is not

- **Source-backed:** current classes, formulas, direct input paths, modal implementation, configuration and aggregation behavior described below.
- **Numerically reproduced:** clean impulse, movement/mining cadence scenarios, modal recurrence, time conversions, spatial linearization, 3×3 seeded run, and a clean-slate counterfactual replay of recorded mining timestamps.
- **Reported elsewhere but not rerun here:** a prior transcript says 197 Java tests passed. The supplied source archive has no Gradle wrapper/build/settings files, so that suite cannot be rerun from this archive alone.
- **Not established:** live Minecraft runtime correctness, exact replay of the historical world, multi-mod interoperability, thermal/arcane/ice/fire semantics, or physical validation of Substrate-X.

### 0.5 Required order

1. Preserve the working tree and reconcile source snapshots.
2. Adopt the architecture decisions in Section 3.
3. Fix transport stability with a mathematical rationale and regression tests.
4. Centralize event ingestion/state initialization.
5. Repair provenance, effective-parameter reporting and timestep units.
6. Implement a real, extensible modal/provenance vertical slice.
7. Run reproducible Python checks, Java tests in a complete build environment, and controlled Minecraft tests.
8. Only then introduce Antigravity as a second reviewer/execution environment.

## 1. Evidence and source hierarchy

### 1.1 Inspected artifacts

| Artifact | Use | Limitations |
|---|---|---|
| `utd_java_src.zip` | Current supplied Java source, resources and tests | No `.git` metadata or Gradle wrapper/build/settings files; source SHA unknown |
| `UTD_MASTER_HANDOVER.md` | Prior project context and intended workflow | Predates some code in the 2026-10-25 source archive |
| `UTD_Multi_Aspect_Substrate_Extension.md` | Intended multi-aspect/provenance architecture | Describes proposal status, not every partial modal class now in source |
| Public `docs/architecture_audit/EQUATIONS.md` | Published equation summary at public commit | Stale against current source values and variables |
| Public `PARAMETER_CATALOG.md` | Published parameter summary | Must be reconciled against actual constructor, overrides and derivative |
| `utd_math_analysis.zip` | Existing Python model/calibration scripts | Not source-identical to current Java; uses different step semantics |
| `utd_session_2026-10-24.zip` | Historical gameplay telemetry | Unknown commit, zero event magnitudes, nonzero initial states and inconsistent tick clocks |
| `FORENSIC_AUDIT.md` | Earlier technical audit | Some values/timescale claims are stale; rechecked against current source where possible |

### 1.2 Public repository references

- Repository: https://github.com/brayo003/utdmod
- Equations: https://github.com/brayo003/utdmod/blob/a828d4248ea362228de0ee0ee3929d7fe4f79384/docs/architecture_audit/EQUATIONS.md
- Parameter catalog: https://github.com/brayo003/utdmod/blob/a828d4248ea362228de0ee0ee3929d7fe4f79384/docs/architecture_audit/PARAMETER_CATALOG.md
- Multi-aspect proposal: https://github.com/brayo003/utdmod/blob/a828d4248ea362228de0ee0ee3929d7fe4f79384/demo/sinele/UTD_Multi_Aspect_Substrate_Extension.md
- Prototype tests: https://github.com/brayo003/utdmod/blob/a828d4248ea362228de0ee0ee3929d7fe4f79384/demo/sinele/utd_extension_tests.py

### 1.3 Snapshot mismatch rule

The supplied source archive includes files timestamped through 2026-10-25; the public documentation reference is from 2026-10-22. Do not assume these trees are identical. For actual implementation claims, the supplied source archive is authoritative. For public documentation claims, the fetched public file is authoritative. Kiro must inspect the real workspace `HEAD`, branch and dirty status before editing.

### 1.4 Key source locations

| Concern | Source file | Relevant method/range in supplied archive |
|---|---|---|
| General equations | `src/main/java/com/utdmod/tension/FieldDerivative.java` | `computeUnified` ~53–173; memory/organization helpers ~181–230 |
| State/Euler update | `src/main/java/com/utdmod/tension/SubstrateState.java` | `integrateCopy`, `applyUnifiedFieldStep` ~75–121 |
| Spatial stencil | `src/main/java/com/utdmod/tension/SpatialStencil.java` | `fromChunkNeighbors` ~49–103 |
| Incoming transport | `src/main/java/com/utdmod/tension/SubstrateTransport.java` | `computeIncoming` ~25–81 |
| Chunk storage/input/NBT | `src/main/java/com/utdmod/tension/ChunkTensionData.java` | impulse/modal APIs ~155–184; integration ~217–290; NBT ~410–557 |
| Event bridge | `src/main/java/com/utdmod/research/ResearchPerturbationBridge.java` | general/mining/forestry/combat routes ~19–214 |
| Event record | `src/main/java/com/utdmod/research/SubstratePerturbation.java` | fields/constructor ~8–44 |
| Aspect mapping | `src/main/java/com/utdmod/research/AspectContributionTable.java` | mapping ~16–63 |
| Modal state | `src/main/java/com/utdmod/tension/ModalState.java` | accumulator/recurrence ~20–53 |
| Modal parameters | `src/main/java/com/utdmod/tension/ModalParams.java` | decay rates ~10–39 |
| Aspect enum | `src/main/java/com/utdmod/tension/AspectType.java` | two fixed channels ~8–17 |
| Local tension | `src/main/java/com/utdmod/tension/SubstrateObservationModel.java` | `computeLocalTension` ~16–37 |
| Global aggregate | `src/main/java/com/utdmod/core/TensionManager.java` | `recompute` ~50–104 |
| Server scheduler/movement | `src/main/java/com/utdmod/core/TensionServerTick.java` | `tickSubstrate` ~210–265; movement ~292–326 |
| Parameters/cache | `src/main/java/com/utdmod/tension/ParameterSet.java` | defaults ~100–208; cache/overrides ~294–330 |
| Config defaults | `src/main/java/com/utdmod/config/UTDConfig.java` | defaults ~10–45 |
| Modal interpretation | `src/main/java/com/utdmod/interpretation/ModalInterpretationEngine.java` | `compute` ~16–40 |
| Mob modal actuator | `src/main/java/com/utdmod/field/MobBehaviorActuator.java` | threshold ~94–100; modifier ~119–137 |
| Resource modal actuator | `src/main/java/com/utdmod/field/ResourceRegenerationActuator.java` | extractive bias ~109–114 |
| Logger side effect | `src/main/java/com/utdmod/experiment/ExperimentLogger.java` | `logPerturbationEvent` ~483–514 |
| Ritual direct input | `src/main/java/com/utdmod/block/RitualBlock.java` | `onUse` ~51–60 |
| Session fatigue | `src/main/java/com/utdmod/signals/PlayerStateIntegrator.java` | `onServerPlayerTick` ~26–42 |

### 1.5 Build limitation

The uploaded Java archive contains source, resources and tests, but not build scripts/wrapper. No Java build is claimed here. The included Python script re-expresses the current equations independently. It is not a Java execution. Kiro must run Java tests only in a complete, known checkout with existing user work preserved.

## 2. Vocabulary: keep four layers separate

### 2.1 Perturbation event

A discrete, timestamped causal occurrence: block break, mob kill, spell, machine operation, sleep relief, ritual, movement, etc. It records what happened and the intended contributions. It is not persistent state.

### 2.2 Injector / source adapter

A source-specific adapter converts a game/mod callback into an immutable event envelope. It may identify cause, location, magnitude, aspect signature and context. It must not directly mutate `SubstrateState`, `ModalState`, global metrics or telemetry state. It submits the event to the authoritative ingestion boundary.

### 2.3 Provenance metadata

Provenance explains why the state changed: source mod/system, event type, stable event ID, actor/source identity, dimension, coordinates, game tick, requested/accepted contributions, status, and parent event for derived effects. Provenance is not a dynamical field and must not silently alter equations.

### 2.4 Modal signature vs modal vector

The event's aspect signature is immutable metadata describing this event's kinds of influence. The persistent modal vector is a separate state accumulated from accepted signatures over time. They are distinct objects with different lifecycles.

### 2.5 General substrate

The current general dynamical variables are `A, M, D, B, S`: activation, memory, depth, baseline, structural resistance. `transport`, `externalInput`, readiness, radius, capacity, peak activation and convergence are observations/cached diagnostics, not independent canonical equations. Local tension is derived on demand.

### 2.6 Interpretation and actuator

Interpretation turns substrate observations and modal state into semantic conditions/intents. An actuator turns an explicit semantic condition into a bounded server-authoritative gameplay effect. Neither should secretly re-run substrate dynamics or mutate general state outside the approved boundary.

## 3. Architecture decisions (proposed baseline contract)

These are proposed decisions for owner review. They describe what the next implementation should mean; they do not claim current code complies.

### ADR-001 — One authoritative event-ingestion boundary

- All accepted gameplay inputs enter through one `SubstrateEventIngestionService` (name may vary; semantics may not).
- Source adapters construct immutable event envelopes only.
- The service validates numeric fields, IDs, world/chunk, event type and sign policy.
- The service applies config gates and deduplication.
- The service initializes the target state before queuing contributions.
- The service routes general impulse and modal signature independently.
- The service records accepted/suppressed/rejected/duplicate/deferred outcomes.
- Every accepted event is integrated exactly once or explicitly deferred with reason.
- Telemetry is not required for ingestion to work.
- A logger failure must not change the numerical outcome.

Reason: current input paths bypass one another, logger creates state, and neighbor inputs can be queued without integration scheduling.

### ADR-002 — Injectors describe causes; they do not implement dynamics

- An injector does not choose the Euler update, transport or diffusion.
- It does not decide local/global tension.
- It does not mutate modal state directly.
- It does not choose actuator effects.
- It may attach a signature such as `heat=0.8, arcane=0.3` as event metadata.
- General impulse and modal signature are separate because they answer different questions.
- Every event mapping is documented and tested at the ingestion boundary.

### ADR-003 — Provenance is immutable metadata

Required fields: stable `eventId`; namespaced `sourceId`; stable `eventType`; world/dimension; block position and chunk; server tick; integration-step index when consumed; actor UUID or source entity ID; requested and accepted general impulse; sparse aspect signature; status/reason; parent ID for propagated events; schema version. Display names are optional diagnostic text, not identity.

The bounded in-memory recorder may remain a diagnostic ring. Durable experiment logs must be sufficient to reconstruct an event sequence within the documented retention policy.

### ADR-004 — Event signature and persistent modal state are both required

- `event.aspectSignature` is immutable per-event metadata.
- `ModalState` is a persistent per-chunk vector derived from accepted event signatures and decay.
- Modal input accumulation is transient queue state and must have an explicit save/flush/replay policy.
- Equal general state with different modal history must be representable.
- Different sources may share an aspect, while provenance still distinguishes them.
- Do not call both signature and vector “metadata” or both “state.”

### ADR-005 — No implicit modal-to-general coupling in v1

- General impulse updates A/M/D/B/S through the canonical equations.
- Aspect signatures update modal state through the modal recurrence.
- Interpretation may consume both layers.
- Actuators may consume explicitly documented semantic results.
- Modal state does not directly enter `FieldDerivative` in the first corrected release.
- Future coupling must be a named equation term with units/range and stability tests.

Reason: semantic labels should not secretly change the general field's equations. This also allows causal debugging of general intensity vs aspect identity.

### ADR-006 — General substrate variables are A, M, D, B, S

- `A`: activation / short-term response.
- `M`: memory / activity-dependent history.
- `D`: depth / structural consolidation.
- `B`: baseline / background organization.
- `S`: structural resistance / external-input attenuation.

These are the five evolving general variables in the supplied source. Transport and external input are per-step diagnostics; readiness/radius/capacity/peak activation/convergence are derived/cached observations. Local tension is not a stored dynamic variable.

### ADR-007 — Local tension is a defined A/M/D observation

Preserve the current formula during the corrective phase:

`T(x) = [0.40 A/(1+A) + 0.25 M/(1+M) + 0.20 D/(1+D)] / 0.85`.

- The denominator is `0.40+0.25+0.20=0.85`.
- B is baseline, not current strain.
- S is resistance, not current strain.
- Modal intensity is semantic history, not general strain.
- Provenance is metadata.
- `tensionReadinessWeight=0.10` and `tensionCapacityWeight=0.05` exist but are not used by this formula.
- A future resilience/aspect-weighted metric must have a different name and explicit semantics.

### ADR-008 — Local, regional and world tension are observations, not separate ODEs

**Target contract for v1:**

- `T_local(chunk)` is the pure A/M/D observation in ADR-007.
- `T_region(region)` is an explicitly defined aggregate over that region's registered member chunks; publish mean and max separately rather than collapsing both into one number.
- `T_world_dimension(dimension)` is the arithmetic mean of `T_local` over all retained/registered substrate states in that dimension, including unloaded states. Unloaded states remain frozen until loaded again; this metric therefore represents retained world history, not a live-only sample.
- `T_world_loaded(dimension)` may be retained as a separate operational diagnostic over currently loaded registered chunks. It must not share the same name as the persistent metric.
- A server-wide cross-dimension statistic is optional and must state whether it weights each chunk equally or first averages dimensions. World gameplay consumers should use the relevant dimension/region metric by default, not an ambiguous cross-dimension number.
- A missing state is not implicitly created as zero by an observer. Only an accepted event or an explicit, documented world-initialization process may register a substrate state. The denominator is the set of registered states, not every loaded chunk and not every chunk ever visited by a HUD query.
- Keep local/regional/world aggregates derived. No global ODE is added in v1.

Current `TensionManager.recompute()` does not satisfy this target: it pools dimensions and filters to loaded registered chunks, so loading/unloading can change the denominator. A one-state mean equals local tension by arithmetic; that is expected and does not justify a second dynamical variable. Global actuators must state which aggregate they consume and be tested against one-hotspot, many-quiet-chunk and chunk-load/unload scenarios.

### ADR-009 — One component owns each transition

| Transition | Sole owner | Others must not do |
|---|---|---|
| Callback → event envelope | Source adapter | Mutate state |
| Validate/gate/dedupe | Ingestion service | Bypass suppression |
| Event → pending general input | Ingestion service | Call impulse map directly |
| Event → pending modal signature | Ingestion service | Mutate modal state directly |
| Pending input → A/M/D/B/S | General integrator | Partially update neighbors in-place |
| Pending modal input → vector | Modal integrator | Modify general equations |
| State persistence | Serializer | Logger creates state |
| State → local tension | Observation model | Mutate state |
| Local → global/region metric | Aggregator | Add global ODE without decision |
| State → semantics/intents | Interpretation | Mutate substrate |
| Intent → gameplay effect | Actuator | Apply unbounded repeated effects |
| State/event → telemetry | Logger | Change simulation behavior |

### ADR-010 — One integration step is five server ticks

- Derivative coefficients apply per call to the substrate integrator.
- The integrator runs every five server ticks.
- At 20 TPS, one integration step is 0.25 seconds.
- General inputs sum between integration calls.
- Modal inputs sum and then pass through `x/(1+x)` once per integration call.
- Parameter comments and telemetry must state integration-step units.
- A simulation that updates each server tick is not comparable unless it converts `dt` and event aggregation.

### ADR-011 — v1 transport is redistributive, not an unbounded positive source

**Selected target contract for the corrective v1:**

- Use one canonical activation spatial operator made of symmetric pairwise edge fluxes; do not keep two independent spatial mechanisms whose net effect is hard to reason about.
- For each undirected edge `(i,j)`, compute a symmetric conductance `k_ij = k_ji >= 0` from the declared edge weight (distance/radius) and a bounded symmetric state modifier. Use activation difference as the flow driver: `F_ij = k_ij * (A_i - A_j)`. If `F_ij > 0`, activation flows from `i` to `j`; if negative, it flows from `j` to `i`.
- Add `-F_ij` to the source endpoint and `+F_ij` to the destination endpoint. The same flux value must be used on both endpoints. Sum of the spatial activation contribution across participating nodes must be zero before local dissipation and external input.
- Memory/depth may modify symmetric conductance, but may not add a positive source term by themselves. Any dynamic radius or state modifier must be symmetric under swapping `i` and `j`; a source-only radius or destination-only attenuation is not allowed in the conservative operator.
- Ensure positivity by bounding the total outgoing flux per node to available activation for the integration step (or use a proven positivity-preserving update). A post-hoc clamp that destroys flux conservation is not accepted as the stability mechanism.
- Compute all edge fluxes from the same tick-start snapshot and apply synchronously. Do not mutate a source before computing its neighbors' fluxes.
- Only edges whose endpoints are both in the declared integration set participate in v1. Unloaded/unregistered endpoints do not receive invisible queued flux; boundary behavior is explicit.
- No positive transport-only activation creation is permitted in v1. If a later design needs a self-organizing/amplifying regime, it requires a new approved ADR, an explicit nonlinear term/seed threshold and separate stability proof.

Acceptance invariants: (1) the zero state remains zero with no external input; (2) the linearized activation system is stable for 1×1, 1×N, 3×3, 5×5 and irregular graphs; (3) the spatial activation contribution sums to zero over the participating graph up to floating-point tolerance before local reactions; (4) one seed may spread but cannot grow the total activation solely because the initialized graph gains nodes; (5) positivity and bounds hold without relying on clamp-induced loss; (6) all state remains finite and within bounds. This is the default target for implementation; do not ask the coding agent to choose between conservative transport and positive propagation.

### ADR-012 — Aspect IDs must be extensible and bounded

Use namespaced aspect identifiers and a bounded registry/sparse vector rather than enum ordinals as the long-term format. Possible examples include `utd:extractive`, `utd:combative`, `utd:industrial`, `utd:thermal_heat`, `utd:thermal_cold`, `utd:arcane`, `utd:biological`, `utd:hydrological`, `utd:entropic`. Do not add every channel until it has an event mapping, decay, interpretation and consumer.

- Optional mods must register aspects without core compile-time dependencies.
- Unknown aspect IDs must be handled deterministically.
- Bound channel count or use a sparse vector.
- Persist IDs and intensities in a versioned format.
- A single nonnegative `thermal` channel cannot distinguish fire and ice if both influences must remain historically visible. Use separate heat/cold channels or signed net thermal plus cumulative absolute exposure and provenance.

### ADR-013 — Event mapping is part of the contract

- One mapping path produces the complete event signature and general impulse request.
- Every `PerturbationType` has a tested mapping.
- A type with no aspect contribution explicitly maps to an empty signature.
- Table entries that are not used by the production path must be removed or wired.
- Neighbor spread must be explicit child events with parent IDs or removed in favor of documented transport.

### ADR-014 — Telemetry is observational and causally joinable

- One event ID joins accepted event, applied input, integration step, resulting state and actuator outcome.
- Store requested and applied magnitude separately.
- Record effective runtime parameters, not just config defaults.
- Distinguish server tick, world time, integration step and wall-clock time.
- The bridge's immediate post-queue tension is not the post-integration tension; label it as a queue-time observation.
- Telemetry must never create substrate state.

### ADR-015 — Bounds and finite values are invariants

- After every update/restore, A/M/D/B are in `[0,v2ClampMax]`, S in `[0,1]`, modal intensities in `[0,1]`.
- Decide whether `memoryMaximum=2` is a hard bound or a soft equilibrium; current code clamps M only to `v2ClampMax=4`.
- All accepted numeric inputs are finite.
- Modal input is nonnegative unless a signed aspect equation is explicitly designed; `x/(1+x)` is singular at x=-1.
- NBT restore validates ranges, not only finiteness.
- No NaN/infinity may propagate into state or telemetry.

### ADR-016 — Queueing and state creation are atomic

- An accepted event must not target a chunk the integrator will not visit.
- Initialize or schedule target and explicitly propagated neighbor states before queueing.
- Unloaded targets follow a documented defer/persist/reject policy.
- Integration set must include eligible pending-input targets.
- Accepted pending events are persisted with stable IDs and consumed/deferred status; save-before-integration must replay each event exactly once. No transient aggregate queue may silently lose or duplicate accepted input.
- State creation belongs to accepted ingestion or an explicit world-initialization routine, never logger, HUD or interpretation. Read-only getters must not refresh activity TTL.
- Registered state persists across unload/reload and server restart. Unloaded state freezes rather than receiving phantom offline integration. Do not delete a meaningful state solely because it was not touched for 45 minutes. Initial cleanup contract: prune only when every general channel `A/M/D/B/S < 1e-4`, every modal channel `< 1e-3`, no pending event exists, and at least 24 hours of that dimension’s persisted world time have elapsed since the last accepted event. These floors are lifecycle-cleanup thresholds, not equation thresholds; they must be configurable/versioned and covered by tests.
- The global persistent metric includes retained registered states, loaded or not; the loaded-only operational metric is separate.

### ADR-017 — First multi-aspect release is a small vertical slice

Demonstrate: event A/B have distinct provenance; general impulses follow mapping; aspect signatures differ; persistent modal vectors evolve and persist; equal T can coexist with different aspect histories; one actuator consumes modal semantics in a bounded/testable way. Do not claim cross-mod support until two independent providers are tested together.

### ADR-018 — No broad rewrite before proof obligations pass

- Preserve existing user changes.
- Work in bounded phases.
- Change transport only in the transport phase.
- Keep other coefficients fixed during that phase.
- No commit/push/merge/PR/reset/clean without explicit permission.
- Stop when a gate fails; report evidence rather than proceeding silently.
''

## 4. Current equations and parameter facts

### 4.1 Activation equation

Let `m=M/(1+M)`, `d=D/(1+D)`, `b=B/(1+B)`, and `r=S` (structural resistance).

- `E_eff = E_ext * (1 - 0.60*r)`.
- `chi = 0.15 + 0.35*m + 0.20*d + 0.20*b`.
- `response = 0.70 + 0.20*m + 0.15*d`.
- `diffusion_A = 0.20 * laplacian_A`.
- `transport_drive = incoming_transport + 0.35*diffusion_A`.
- `diss_A = (0.015 + 0.025*m + 0.020*d)*A + 0.04*A^2`.
- `dA = response*(E_eff*chi) + 0.75*transport_drive - diss_A`.

`E_ext` is the sum of general impulses consumed on the integration step, plus the state-dependent local-tension bias if gameplay tuning is enabled. It is not equal to the activation delta. At the clean origin, a 0.042 stone input gives `dA=0.00441`.

### 4.2 Memory equation

- `activation_drive=max(0,A-0.02)`.
- If activation_drive is zero, formation is zero.
- Otherwise `depth_mod=1+0.8*min(1,D/(1+D))`.
- `normalized_drive=activation_drive/(1+activation_drive)`.
- `formation=0.02*normalized_drive*depth_mod*(0.30+0.70*peak_strength)`.
- `saturation=(1-M/2.0)*formation`.
- `activity_forgetting_factor=2+3*(1-min(1,max(0,A)))`.
- `decay_shape=0.3+0.7*(1-(M/2.0)^2)`.
- `effective_decay_rate=0.0002/(1+0.8*max(0,D))`.
- `forgetting=-0.4*effective_decay_rate*M*activity_forgetting_factor*decay_shape`.
- `anti_diffusion=-0.15*0.02*(A/(1+A))*laplacian_M`.
- `diffusion_M=0.25*0.002*laplacian_M`.
- `dM=saturation+forgetting+anti_diffusion+diffusion_M`.

Formation reads pre-update A. Crossing 0.02 during one update does not form memory until the next integration step. `memoryMaximum=2` is a soft saturation target, not a hard cap; the state clamp is 4.0. The historical sample reports M≈2.0635, demonstrating small overshoot is possible.

### 4.3 Depth equation

- `activity_gate=A/(1+A)` and `memory_gate=M/(1+M)`.
- `dynamic_D_max=2.0+1.0*memory_gate`.
- `growth_factor=max(0,1-D/dynamic_D_max)`.
- `organization=0.30*spatial_coherence + 0.25*transport_efficiency + 0.20*flow_alignment + 0.15*neighborhood_agreement + 0.10*structural_smoothness`.
- `depth_growth=organization*activity_gate*(0.005+0.04)*growth_factor`.
- `baseline_persistence=0.2*activity_gate+0.8*memory_gate`.
- `coupling_D=0.04*activity_gate*growth_factor + 0.02*memory_gate*activity_gate*growth_factor - 0.0001*D + 0.01*(B/(1+B))*baseline_persistence*growth_factor`.
- Default `depth_decay=0.00002*D + 0.03*erosion`.
- `depth_diffusion=0.0002*laplacian_D`.
- `dD=coupling_D+depth_growth-depth_decay+depth_diffusion`.

D can grow for any positive A because the activity gate has no minimum threshold. One isolated stone impulse produces a small depth transient even though M stays zero. Under defaults, resting D's linear coefficient is `0.00012` per integration step and its discrete half-life is about 5776 steps, or 24.1 minutes at 20 TPS and five-tick integration. The tuned override raises field-depth decay from 0.00002 to 0.0001; with self-damping the corresponding half-life is about 14.4 minutes.

### 4.4 Baseline equation

- `baseline_in=0.05*A/(1+A)+0.02*M/(1+M)+0.01*D/(1+D)`.
- `decay_B=-0.0005*B`.
- `resting_gate=min(1,0.5*(M/(1+M)+D/(1+D)))`.
- `resting_recovery=0.02*(1-B)*resting_gate`.
- `dB=baseline_in-0.03*B+decay_B+resting_recovery`.

At exact A=M=D=0, resting recovery is zero. If B>0 at rest, its standalone decay coefficient is 0.0305 per integration step, half-life about 22.4 steps or 5.6 seconds. When M and D persist, resting recovery can drive B toward a positive equilibrium while A is absent. The “slow baseline” description is not accurate for its standalone decay term.

### 4.5 Structural resistance equation

- `organization_S=min(M/(1+M),D/(1+D))`.
- `growth_S=organization_S*(1-S)/2000`.
- `disruption=max(0,E_ext-0.05)` using raw external input.
- `damage_S=disruption*S/50`.
- `decay_S=0.00005*S`.
- `dS=growth_S-damage_S-decay_S`, then clamp S to `[0,1]`.

At zero organization and no damage, passive S half-life is about 13863 integration steps, or 57.8 minutes. The growth timescale of 2000 is in integration steps (8.33 minutes e-fold), not server ticks. S attenuates external input but does not attenuate incoming transport; that asymmetry needs explicit approval.

### 4.6 Spatial transport and instability derivation

At default radius zero, transport search radius is one chunk and the distance filter leaves cardinal neighbors only. For each neighbor, the source computes a saturated activation stimulus, distance weight, depth-gradient boost, state compatibility, a state modifier clamped to `[0.10,1.20]`, then sums positive incoming contributions. The sum is multiplied by transport gain 0.08, destination attenuation and depth modulation.

There is no equal-and-opposite source loss term. Near the origin, the state modifier is 0.5. One neighbor's linear contribution to destination `dA` is:

`c = 0.75 * 0.08 * exp(-1) * 0.5 = 0.0110363832351`.

For a 3×3 cardinal grid, the largest adjacency eigenvalue is `2*sqrt(2)`. The linearized eigenvalue is:

`lambda_max=+0.0162495555` per integration step for the full 9×9 linearized activation Jacobian, including the source-normalized neighbor-average diffusion term. The earlier shortcut `-0.015+c*(2*sqrt(2))` omitted that diffusion term and is not the exact finite-grid Jacobian, although it happened to give a nearby positive value.

The four-neighbor uniform-mode coefficient is `-0.015+4*c=+0.0291455329`. Both are positive. This is a P0 finding unless positive self-amplification is intentionally specified and bounded. Bounded nonlinear trajectories do not imply a stable virgin state.

### 4.7 Local tension

`T(x)=[0.40*A/(1+A)+0.25*M/(1+M)+0.20*D/(1+D)]/0.85`.

B, S, transport, external input, modal intensity and provenance do not directly contribute. `tensionReadinessWeight=0.10` and `tensionCapacityWeight=0.05` exist in `ParameterSet` but are unused by this formula. Keep T(x) as a pure derived observation during the corrective phase.

With default clamp 4, the theoretical normalized upper bound approaches 0.8. With tuned clamp 1.5, each normalized component is at most 0.6, so T(x) cannot exceed 0.6. Thus the 0.72 decoupled threshold is unreachable in tuned mode, and 0.60 fractured is only the exact all-components-at-clamp corner.

### 4.8 Global tension

`TensionManager.recompute()` computes mean/max/variance/active fraction and mean depth/memory/activation; it does not integrate a global ODE. It pools all `ServerWorld` dimensions, filters to loaded chunks, and iterates only entries already in `substrateStates`.

Consequences:

- One eligible chunk means global mean equals local T by definition.
- Adding a new zero-valued initialized chunk lowers a positive mean.
- Loading/unloading changes the aggregation domain.
- Uninitialized loaded chunks are excluded.
- Nether and Overworld are pooled together.

The active chunk-state thresholds are 0.35 strained, 0.60 fractured and 0.72 decoupled, while `ParameterSet` retains unused legacy thresholds 0.95/1.28/3.0. The public equations document is stale. Global storm uses 0.55 on / 0.40 off; corruption tiers use 0.20/0.40/0.60/0.80. Their meaning depends on the denominator and domain.

### 4.9 Effective parameter defects

`ParameterSet.runtime()` caches one instance and applies overrides only on first creation if gameplay tuning is enabled. `ResearchExperimentManager.applyCouplingPreset()` changes the flag but does not reset the cache, so runtime behavior can depend on initialization order.

`applyConfigOverrides()` assigns `substrateActivationDecay` to `v2ActivationDecay`, `substrateMemoryGain` to `v2MemoryGain`, and `substrateMemoryDecay` to `v2MemoryDecay`. The canonical derivative does not use those fields for its A/M equations. Activation dissipation is hard-coded; memory uses `memoryFormationGain` and `memoryDecayRate`. The coupling matrix is initialized/copied but not read by the canonical derivative. `readinessFieldScale` is assigned but unused in the current readiness calculation.

The run metadata can report a configured override as if it were effective. For example, metadata says field-depth decay 0.0001 while gameplay tuning is false; actual default runtime uses 0.00002. Log both requested config and resolved runtime parameters.

### 4.10 Time constants (discrete, per integration step)

One integration step = five server ticks = 0.25 seconds at 20 TPS.

| Process / assumptions | Coefficient | Approx. half-life | Real time |
|---|---:|---:|---:|
| A near zero, no input/transport | 0.015 | 45.9 steps | 11.47 sec |
| M small, A=0,D=0 | 0.0004 | 1732.5 steps | 7.22 min |
| M=2,D=0, decay shape 0.3 | 0.00012 | 5775.9 steps | 24.07 min |
| M=2,D=2 with depth retention | about 0.00004615 | about 15017 steps | about 62.6 min |
| D at rest, default decay | 0.00012 | 5775.9 steps | 24.07 min |
| D at rest, tuned decay override | 0.00020 | 3465.4 steps | 14.44 min |
| B>0, A=M=D=0 | 0.0305 | 22.38 steps | 5.60 sec |
| S passive decay | 0.00005 | 13862.6 steps | 57.76 min |
| EXTRACTIVE modal decay | 0.001 | 692.8 steps | 2.89 min |
| COMBATIVE modal decay | 0.002 | 346.2 steps | 1.44 min |

These are local linearized estimates, not a single half-life for all nonlinear trajectories. Existing comments/reports that treat each derivative call as one server tick are wrong by a factor of five for real-time conversion.

### 4.11 Input batching

General impulses sum between integration calls, then enter the equation as one `E_ext`. At a fixed pre-step state the general input term is linear in that sum. Modal contributions are summed and passed through `x/(1+x)` once per step, so a burst within one five-tick window is not equivalent to the same total split across multiple windows. Decide whether modal contributions are event impulses or a time-normalized rate; test the choice explicitly.

## 5. Modal implementation status

### 5.1 Implemented in current source

- `AspectType` has `EXTRACTIVE` and `COMBATIVE` only.
- `ModalState` stores fixed `double[2]` intensities and input accumulators.
- `ModalState.integrateStep` applies `I_next=clamp(I+x/(1+x)*(1-I)-lambda*I,0,1)`.
- `AspectContributionTable` maps mining, deep mining, forestry, combat and portal.
- `ChunkTensionData` stores a modal map and persists the two intensities under each substrate state's NBT.
- `InterpretationService` optionally computes modal semantics.
- `ModalInterpretationEngine` selects a dominant aspect.
- `MobBehaviorActuator` consumes combative intensity above 0.4.
- `ResourceRegenerationActuator` adds a fixed 0.1 to ore-selection potential above extractive intensity 0.3.
- Network sync fields are hard-coded to the two values.

### 5.2 Not implemented in current source

- No extensible `ModalSignature` attached to the event record.
- No namespaced aspect IDs or provider registration API.
- No industrial/thermal/arcane/entropic/biological/hydrological channels.
- No source-mod identity in event provenance.
- No modal spatial diffusion or modal-modal coupling.
- No explicit modal-to-general coupling equation (and v1 should not add one implicitly).
- No proven cross-mod integration.
- No modal fields in the supplied historical substrate snapshot schema.
- No production enablement path found for `modalEnabled`; default is false.

### 5.3 Mapping gaps

`AspectContributionTable` contains `DEEP_MINING` and `PORTAL` contributions, but the bridge applies modal contributions only in mining, forestry and combat methods. Generic `applyLocalPerturbation` does not consult the table. A table entry is not evidence of a production effect.

| Event | General path | Modal path in bridge | Gap |
|---|---|---|---|
| MINING | Block-specific amount + rate multiplier | EXTRACTIVE +0.08 | Fixed signature independent of general amount |
| FORESTRY | Target plus four neighbor impulses | EXTRACTIVE +0.05 on target | Neighbor impulses lack modal signature/parent record |
| COMBAT | Entity-dependent impulse | COMBATIVE +0.10, +0.20 for villager detail | Event record magnitude is 0.0 |
| DEEP_MINING | Generic local impulse | None through current generic path | Table's +0.06 is unused |
| PORTAL | Generic local impulse | None through current generic path | Table's +0.03 is unused |
| MOVEMENT | Generic local impulse | None | No aspect mapping |
| SLEEP | Negative relief impulse | None | Relief semantics not attached to event signature |
| RITUAL | Direct impulse in block code | None | Bypasses bridge |
| FATIGUE | Direct impulse in player integrator | None | Bypasses bridge |

### 5.4 Modal recurrence behavior

For one EXTRACTIVE input x=0.08 from I=0, the first value is 0.0740740741. For COMBATIVE x=0.10 it is 0.0909090909. For villager x=0.20 it is 0.1666666667. Under repeated x=0.08 each integration step, the extractive fixed point is about 0.9867; the recurrence saturates quickly and then decays with a 2.89-minute half-life.

This is persistent dynamic state, not merely a label. It may be a useful recent-activity signal, but the owner must approve the rise time and actuator thresholds. Modal values are independent of general impulse magnitudes in the current mapping.

### 5.5 Persistence and actuator defects

Modal `inputAccum` is transient and not serialized. The NBT writer serializes modal values inside the `substrateStates` loop, so a modal-only cell cannot persist independently. The modal NBT schema writes fixed `extractive`/`combative` fields and does not use its version byte for migration.

`MobBehaviorActuator` adds modifiers only if the modifier UUID is absent. It does not update magnitude when intensity changes or remove the modifier when intensity decays. Thus the comment that the boost scales linearly is only true on first application. `ResourceRegenerationActuator` uses a step-function +0.1 bias, not a continuous mapping.

`ModalInterpretationEngine` comments claim a 0.05 hysteresis threshold, but there is no previous-state input or hysteresis. With ext=0.80 and com=0.79 it selects EXTRACTIVE with dominance magnitude 0.01. The class comment says all-zero returns null, while the implementation returns a neutral semantics object for any non-null state. Comments and behavior must be reconciled.

### 5.6 Modal architecture decision

Retain modal state, but call it a persistent aspect field, not event metadata. Store the event signature separately in provenance. Keep modal-to-general coupling off in v1. Use namespaced IDs and a bounded sparse vector; do not add broad channels until each has a mapping, decay rule, interpretation and tested consumer. Fire/ice requires separate heat/cold channels or a signed net plus cumulative exposure if opposing history must remain visible.

## 6. Input-path and provenance findings

### 6.1 Event record weaknesses

`SubstratePerturbation` stores tick, world ID, dimension, chunk, block position, player name, type, detail and magnitude. World ID and dimension are the same string. Actor identity is a display name. There is no stable event ID, source ID, parent ID, modal signature, accepted/suppressed status or requested/applied magnitude split. Mining and combat construct events with magnitude 0.0 even though a later method applies a nonzero impulse. The in-memory recorder is a bounded 2048-event ring, not a durable causal history.

### 6.2 Logger creates state

`ExperimentLogger.logPerturbationEvent` records the event and calls `getOrCreateSubstrateState` before logging a snapshot. That makes telemetry a hidden state-initialization path. Ingestion must initialize state; logger must not.

### 6.3 Movement-disabled fallback

`TensionServerTick.trackPlayerMovement` calls the bridge; if it returns false, the caller directly queues an impulse. The bridge returns false when movement is disabled. The fallback therefore bypasses suppression. Remove it and use a typed ingestion result.

### 6.4 First position is measured from world origin

The movement cache's first value is `[0,0,0]`, then the code calculates a delta from the origin. A first observation at ordinary nonzero coordinates can produce a false movement event. Initialize the cache to the current coordinates and return without injecting movement on first observation.

### 6.5 Forestry neighbor orphaning

`addForestryTension` queues a target impulse and 0.42× impulses for cardinal neighbors without creating neighbor states or separate child events. The integration list comes from `substrateStates.keySet()`. Neighbor impulses can remain queued until another path creates those states, and they do not necessarily touch lifecycle metadata. Either model spread as explicit child events with parent IDs and initialized targets, or remove the manual spread and rely on a tested transport operator.

### 6.6 Direct input bypasses

Active direct paths include movement fallback, `PlayerStateIntegrator` fatigue, `RitualBlock` and forestry neighbor spread. `TensionEvents.addLocal` was found but no active call site was found in the supplied source; do not report it as an active injector without a call path. Manager-level impulse sinks are acceptable only when invoked by the authoritative ingestion service.

### 6.7 State-dependent input bias

When gameplay tuning is enabled, `ChunkTensionData.integrateAllSubstrateStates` adds `substrateLocalTensionBias * localTension` each integration step. Default bias is 0.04, but tuning is false by default. This is an endogenous feedback term, not a player event. If enabled, document and test it as part of the equations and log it as a named endogenous drive.

### 6.8 Pending inputs are transient

General impulse queues and modal input accumulators are not serialized. A save between callback and integration can drop a queued effect. Define a queue transaction policy: persist pending events for exactly-once replay, save only after a barrier consumes them, or explicitly report a discard (not recommended).

### 6.9 Pre-update tension is mislabeled as post-update

The bridge calculates before tension, queues input, then calculates tension again before integration. The state has not changed, so the second value is not the event's post-update effect. Log queue-time observations separately from post-integration state deltas and join them by event ID.

### 6.10 Attempted vs accepted events

The bridge records an event before checking config enablement. This is acceptable only if the record explicitly says “attempted.” Current event records do not clearly distinguish accepted/suppressed/rejected. Add status and reason; do not count every attempt as a substrate perturbation applied.

## 7. Reproducible experiments and historical data

### 7.1 Reproduction environment

- Local/one-chunk script: `utd_reproducibility.py` (Python 3 standard library only); output `results/utd_reproducibility_results.json`.
- Spatial script: `utd_spatial_reproducibility.py` (Python 3 plus NumPy for eigenvalues); output `results/utd_spatial_reproducibility_results.json`.
- Historical inputs: `data/gameplay_events.csv`, `data/historical_perturbations_metadata.json`, `data/substrate_snapshots_sampled.csv`, `data/actuator_decisions.csv`, `data/field_summaries.csv`, `data/interpretation_snapshots_sampled.csv`, `data/session_summary.json`.
- Run from this directory: `python3 utd_reproducibility.py`.
- Model constants are declared in the script from the supplied `ParameterSet` defaults and `FieldDerivative` equations.
- Integration cadence is five server ticks. At 20 TPS, one step is 0.25 seconds.

The script is an independent equation reimplementation, not a Java execution or proof of ground truth. It preserves the historical event timestamps but explicitly labels its replay as counterfactual because the run's commit, initial state and applied magnitudes are missing.

### 7.2 T1 — One clean stone impulse in an isolated chunk

Setup: all state zero; no neighbors; one `E_ext=0.042` integration step, then no input.

- First A update: `0.70*0.042*0.15=0.00441`.
- M remains zero on the first step because formation reads pre-update A=0, below threshold 0.02.
- D/B/S remain zero on the first step.
- Peak A: 0.00441 at step 1.
- Peak M: 0.
- Peak D: 0.0203274516 at step 317.
- Peak B: 0.0130385666 at step 311.
- Peak S: 0.
- D after 10000 integration steps: 0.0064089704.
- B after 10000 steps: 0.0041834259.

Interpretation: one isolated stone impulse does not form memory, but it creates a small depth/baseline transient because D grows from any positive A. This transient is small relative to the scale but decays over tens of minutes. It does not settle the spatial stability question.

### 7.3 T2 — Linearized spatial stability

| Result | Value |
|---|---:|
| Local activation decay | -0.015 per integration step |
| Per-neighbor transport coefficient | +0.0110363832 |
| 3×3 largest adjacency eigenvalue | 2.8284271247 |
| 3×3 largest linearized eigenvalue (full Jacobian incl. diffusion) | +0.0162495555 |
| Four-neighbor uniform-mode coefficient | +0.0291455329 |
| Verdict | zero state is linearly unstable on an initialized connected grid |

Assumptions: constructor defaults; small A; M/D/B/S zero; cardinal neighbors; all nine states exist; no external input. The matrix includes both the incoming-only transport contribution and the actual normalized-neighbor-average activation diffusion operator. Its largest real eigenvalue is +0.0162495555 per integration step. Positive eigenvalue means a sufficiently small perturbation grows in the linearized update. The simpler adjacency-only estimate was close but incomplete because it omitted the diffusion operator. Nonlinear dissipation may bound the eventual value, but boundedness is not stability of the virgin state.

### 7.4 T3 — One seed, 3×3 full equation simulation

Setup: nine zero-state chunks; one 0.042 center impulse; then no input; all nine remain scheduled. The sample step number below counts no-input steps after the seed step.

| No-input steps after seed | Mean A | Max A | Mean M | Mean D | Mean S | Mean T |
|---:|---:|---:|---:|---:|---:|---:|
| 1 | 0.0005127 | 0.0041115 | 0 | 0.0000212 | 0 | 0.0002454 |
| 10 | 0.0007172 | 0.0025125 | 0 | 0.0002031 | 0 | 0.0003848 |
| 20 | 0.0009301 | 0.0018842 | 0 | 0.0006263 | 0 | 0.0005844 |
| 50 | 0.0016081 | 0.0020063 | 0 | 0.0031296 | 0 | rising |
| 100 | 0.0035691 | 0.0042508 | 0 | 0.0116758 | 0 | 0.0043882 |
| 200 | 0.0159560 | 0.0189093 | 0 | 0.0685249 | 0 | rising |
| 500 | 0.3663451 | 0.4291408 | 0.2674693 | 1.3905270 | 0.0084339 | high |
| 1000 | 0.4057786 | 0.4952335 | 1.1160214 | 1.7594586 | 0.1036741 | 0.4391580 |

At 1000 no-input steps after the seed, center A≈0.4952 and center M≈1.6075. This is the most important numerical blocker.

### 7.5 T4 — Human-like movement cadence in one chunk

Setup: one isolated chunk, no neighbors, movement input 0.0015 every server tick, accumulated in five-tick windows, 12000 server ticks (10 minutes).

| Server tick | Time | A | M | D | B | S | T(x) |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 100 | 5 s | 0.013747 | 0 | 0.009997 | 0.006750 | 0 | 0.008711 |
| 200 | 10 s | 0.024176 | 0.000100 | 0.037032 | 0.024826 | ~0 | 0.019540 |
| 400 | 20 s | 0.038676 | 0.003053 | 0.124113 | 0.081034 | 0.000025 | 0.044397 |
| 600 | 30 s | 0.047914 | 0.009140 | 0.235932 | 0.146409 | 0.000140 | 0.069097 |
| 1200 | 60 s | 0.060756 | 0.038539 | 0.604700 | 0.303916 | 0.001461 | 0.126534 |
| 2400 | 120 s | 0.068105 | 0.117220 | 1.210739 | 0.455718 | 0.009837 | 0.189727 |
| 3600 | 180 s | 0.071036 | 0.202611 | 1.602671 | 0.532940 | 0.025807 | 0.225653 |
| 6000 | 300 s | 0.073059 | 0.367804 | 1.999376 | 0.619119 | 0.075106 | 0.267975 |
| 12000 | 600 s | 0.069897 | 0.685608 | 2.274038 | 0.706314 | 0.240755 | 0.313801 |

Crossings: A exceeds memory threshold at tick 160 (8 s); M first becomes positive at tick 165 (8.25 s); D exceeds 0.1 at tick 355 (17.75 s); T(x) exceeds 0.15 at tick 1555 (77.75 s).

This is not a claim that every player occupies one chunk for ten minutes. It tests the actual per-tick movement source under a high-occupancy scenario. The owner must define whether ordinary travel should form memory, how long it takes, and how long the region should retain that history before tuning parameters.

### 7.6 T5 — One stone block per second, base-rate comparison

Setup: isolated chunk; 0.042 stone event every 20 server ticks; no production mining-rate multiplier in this comparison; modal EXTRACTIVE +0.08/event simulated as a counterfactual with modal enabled; ten minutes.

- Final A=0.1016246; M=0.9492429; D=2.3870515; B=0.7780257; S=0.2987848.
- Final T(x)=0.3524665.
- T(x) crosses 0.15 at tick 1080 (54 s).
- A crosses the memory threshold at tick 120 (6 s).
- Modal EXTRACTIVE reaches about 0.9515454 after sustained mining.

Production rate multipliers can increase general input, so this is a base-rate comparison only. The recorded-event replay below applies the current mining-rate rule.

### 7.7 T6 — Modal recurrence

- EXTRACTIVE x=0.08 from zero gives I=0.0740740741 after one update.
- COMBATIVE x=0.10 gives I=0.0909090909.
- Villager combat x=0.20 gives I=0.1666666667.
- EXTRACTIVE passive half-life at lambda=0.001: 692.8 integration steps = 173.2 s = 2.89 min.
- COMBATIVE passive half-life at lambda=0.002: 346.2 integration steps = 86.6 s = 1.44 min.
- Repeated x=0.08 each step approaches about 0.9867 under the current recurrence.

This is a persistent saturating dynamic signal, not a metadata-only label. The `EXTRACTIVE>0.3` and `COMBATIVE>0.4` actuator thresholds can be crossed after a few events; event batching matters.

### 7.8 T7 — Historical gameplay log integrity

| Measurement | Result |
|---|---:|
| Session duration | 764.703 s (12.745 min) |
| Final server tick | 15093 |
| Logged perturbations | 1007 |
| Unique event chunks | 11 |
| First/last event tick | 1393 / 14409 |
| Event gap median | 6 ticks |
| Event gap 95th percentile | 10 ticks |
| Maximum event gap | 3235 ticks |
| Event magnitude zero | 1007 / 1007 |
| Sampled substrate rows | 3261 |
| Unique sampled chunks | 75 |
| First sample per chunk already nonzero | 39 / 75 |
| Nonzero before first event or with no event | 32 chunks |
| Actuator-decision rows | 3817 |
| Actuator-decision tick range | 61898–76983 |
| Actuator decisions after final server tick | 3817 / 3817 |

Metadata reports `git_commit=unknown`, Minecraft version `unknown`, UTD version `dev`. Therefore the run is not a clean baseline: many chunks contain substantial state at ticks 20–660 before any logged mining event. Mining event magnitudes are not actual applied inputs. Actuator tick clocks cannot be correlated to server tick until a mapping is provided.

### 7.9 T8 — Recorded-timing counterfactual replay

The included script replays all 1007 event timestamps from zero state, initializes target chunks on first event, uses the current source's block impulse mapping and `1+rate*0.12` multiplier, decays mining rate by 0.980 per integration step, and integrates every five server ticks. It reconstructs general magnitudes because historical event records all say zero. It treats each mining event as EXTRACTIVE +0.08 only as an optional modal counterfactual; production default disables modal.

- Reconstructed sum of general impulses: approximately 138.0973513.
- Peak A across replay: 1.1837667.
- Peak M: 1.7761529.
- Peak D: 2.1486851.
- Peak B: 1.2321279.
- Peak S: 0.4412141.

These are not an exact historical reproduction. The replay excludes non-event chunks initialized by other paths, historical nonzero initial state, unknown source commit and any unrecorded inputs. Historical reported peaks were A≈1.1749, M≈2.0635, D≈2.5219, S≈0.6094. Activation is broadly similar; M/D/S are higher historically, consistent with missing initial states or inputs. The evidence supports “event timings can produce substantial state under current equations,” not “this exact replay proves the historical cause.”

### 7.10 Existing Python lab status

`utd_math_analysis.zip` includes `utd_substrate_sim.py`, `utd_calibration.py`, `utd_scenarios.py`, `EQUATIONS.md` and parameter/report files. Running the supplied variant simulator produced a report saying all six variants fail its single-block depth criterion (`peak_D=0.01042`) and sustained-high/extreme cases diverge in M/B. This is not a verdict on current production because the script is not source-identical:

- Its single-cell loop updates once per loop iteration as if each iteration were a tick; production updates every five server ticks.
- It omits the production spatial transport/stencil in the single-cell experiment.
- It varies retention/baseline/depth equations across variants that do not match the current canonical Java derivative.
- Historical parameter values and comments differ from current source and published docs.

`utd_calibration.py` did not finish within a 120-second execution limit here, so no fresh grid-search run is claimed. The archive does include a historical `CALIBRATION_REPORT.txt` that reports 150 passing parameter sets. Static inspection of the matching script shows that this result is **not evidence that 150 sets pass the production requirements**:

- The script's `grid_search()` evaluates C1–C6 only. C7 and C8 are described in the header but are not called for the grid candidates.
- The script runs one Euler update per loop iteration, but production integrates once every five Minecraft server ticks. Its 60-minute and 10-day scenarios therefore use a different model clock.
- The calibration recurrence omits the production mining-rate state machine and treats events as per-loop inputs rather than aggregating discrete events over the five-tick integration window.
- Its “single stone no memory” criterion is not actually checked by C1/C2: those checks inspect final A and D, not M. The reported best threshold is 0.003, below the clean single-stone activation increment of 0.00441. With the source's pre-update threshold semantics, that setting produces positive M on the second integration step after a single stone event.
- Its “10 days” test uses the stale one-loop-per-server-tick recurrence and a simplified input schedule; it does not include the production event-rate multiplier, the actual per-chunk distribution of events, chunk-load lifecycle, or current source defaults.

Consequently, the archived “150 passing” count is a count of parameter combinations passing that script's limited criteria under its own model—not 150 validated production configurations. The recommended tuple `(threshold=0.003, memoryDecay=0.0001, depthSelfDamping=0.006, depthDecay=0.00002)` must not be applied to production as-is.

### 7.10.1 Critical retrospective: S06 and the “10 days of veteran play” claim

The archived `utd_scenarios.py` S06 result was reproduced by calling `scenario_06_veteran_10_days()`. It reports `A=0.000117, M=0, D=0.001062, B=0.000539, S=0`, but the same report then claims in its verdict that memory is forming and the field leaves a persistent signature. Those statements contradict the reported state and its own classifier (`TRIVIAL`). The output is not internally consistent.

More importantly, S06 is not a production-equivalent simulation. Its own `Params` class uses the pre-drift values `memoryFormationThreshold=0.05`, `memoryDecayRate=0.001`, `depthSelfDamping=0.008`, and `depthDecay=0.0001`; the supplied current Java constructor uses `0.02`, `0.0002`, `0.0001`, and `0.00002`, respectively. S06 advances the equations once per simulated server tick, while `TensionServerTick` calls `integrateAllSubstrateStates` every five ticks. It also averages input into a continuous per-tick signal, does not implement the production mining-rate multiplier, and simulates three days of “offline decay” by continuing to integrate a zero-input state every tick. These are material model mismatches, not small numerical errors.

A new independent Python reimplementation was created at `utd_reproducibility.py`. It uses the supplied source snapshot’s `ParameterSet` constructor defaults and local equations, the five-server-tick integration cadence, discrete mining events, the `0.980` mining-rate decay, and the `1 + 0.12 × recentMiningRate` multiplier. It does not claim those are the effective parameters in a live workspace if runtime overrides or initialization order differ. It is deliberately a single-chunk, zero-neighbour model; it does not validate Java execution or spatial transport. Its saved output is `results/utd_reproducibility_results.json`.

Selected results from that model:

| Scenario (10 days, 6 gameplay hours/day) | Final A | Final M | Final D | Final B | Final S | Interpretation |
|---|---:|---:|---:|---:|---:|---|
| Mining 20 blocks/min into one chunk; that chunk remains loaded during the rest of the simulated gameplay | ~0 | 0.09495 | 1.27016 | 0.37361 | 0.62352 | Memory and depth do form; state depends on the assumed chunk remaining loaded |
| Same mining schedule, but the target chunk's state is frozen outside its mining windows | 0.02980 | 0.71483 | 2.26006 | 0.67547 | 0.72584 | History persists because no state integration occurs while unloaded; this is not offline decay |
| Same total mining distributed evenly over 2 independent chunks | ~0 | 0.00560 | 0.62310 | 0.22851 | 0.16136 | Some memory forms, but much less per chunk |
| Same total mining distributed evenly over 4 independent chunks | ~0 | 0 | 0.43502 | 0.18122 | 0 | Per-chunk A peak stays below the 0.02 threshold; M/S never form in this no-transport model |
| Same total mining distributed evenly over 8 independent chunks | ~0 | 0 | 0.29094 | 0.13798 | 0 | Per-chunk A peak is still lower; no memory/resistance |
| Mining + combat + building + 80%-rate movement all forced into one chunk | ~0 | 0.42042 | 1.92094 | 0.55106 | 0.76125 | Upper-bound concentration case, not a typical spatial path |

The first A-threshold crossing in the one-chunk mining case occurs around server tick 244 (about 12.2 seconds), and M first becomes positive at integration step 50. These values use the source constructor defaults; actual runtime overrides must be read from the real checkout before using the figures as a live prediction. The model's material mix repeats stone/coal/iron at 60/20/20, and the mining event rate is 20 per minute globally. The multi-chunk runs distribute these same events round-robin and keep each chunk integrated during the simulated gameplay; spatial transport is excluded. These assumptions are explicit and the numbers are reproducible, but they are not a replacement for a live run or a spatially faithful player trace.

The correct conclusion is **not** “the production equations learn nothing after 10 days.” The old S06 numbers do not support that claim. The narrower, defensible conclusion is: under the current local equations, concentrated repeated mining can form M/D/S; spreading the same events across several chunks can leave individual chunks below the M threshold. That concentration sensitivity, plus the known incoming-only transport instability, is a real calibration/architecture issue requiring controlled tests.

### 7.10.2 Movement is a genuine confound, but prior rate arithmetic must respect the integration clock

The current movement path can queue `0.0015` on every server tick with qualifying displacement. Five such events aggregate to `0.0075` external input at the next integration step. In the independent source-equation run, continuous movement at that rate crosses A=0.02 after 32 integration steps, i.e. about 8 seconds at four integration steps per second. After 30 seconds of continuous same-chunk movement the local-only model has approximately `A=0.04791, M=0.00914, D=0.23593, B=0.14641, S=0.00014`.

This is a sustained same-chunk upper bound, not a claim that a player walking through many chunks deposits all movement into one chunk. It proves that movement cannot be treated as negligible if a player repeatedly moves within one chunk. It does **not** prove that all memory observed in prior sessions came from movement. That attribution requires per-event applied-input telemetry and matched movement-only/mining-only runs.

### 7.10.3 The proposed 0.003 threshold violates the “single block leaves no memory” requirement

The current production threshold is 0.02. A clean stone event creates `A=0.00441` on its first integration step and `M=0` at that step because the memory gate reads the pre-update A. At threshold 0.003, the next zero-input step reads `A≈0.00441 > 0.003` and produces `M≈8.4481×10^-6`. Therefore the archived best calibration threshold would let a single stone event create memory, contrary to the claimed criterion. The old calibration script fails to detect this because its C1/C2 test never asserts that M remains zero.

### 7.10.4 Offline behavior is lifecycle-dependent, not “three days of decay” by default

`ChunkTensionData.integrateAllSubstrateStates` only updates loaded/scheduled chunk positions. An unloaded chunk does not receive 3 days of zero-input integration. Separately, `TensionServerTick` invokes `pruneInactive(45 minutes)` every five minutes; the pruning code removes the substrate state and related maps once the real-time age exceeds the effective timeout (with conditional extensions for high tension/contamination). Therefore a chunk left unloaded may be frozen and later deleted by TTL, rather than smoothly decaying to zero. A continuously loaded/force-loaded chunk does decay under zero input. Those are different behaviors and must be tested separately; the S06 offline table proves neither production behavior.

### 7.10.5 Kiro report cross-check

The recovered Kiro report's corrected scenario table says stone mining at 0.2 blocks/second reaches peak A=0.030 with the multiplier, but its row says “below threshold even with mult=2×.” Since the reported active threshold is 0.02, `0.030 > 0.020`; the row's “no memory” label is wrong. The report itself later notices this and explicitly corrects it, saying memory does form. The report also lists a 0.5 blocks/second case with M=0.222 after five minutes. The corrected conclusion is that the 0.2 blocks/second case crosses the threshold in that model; the exact M trajectory still depends on the recurrence, step timing, starting state, and stencil. Do not quote the erroneous table row without its correction.

Kiro's report claims 190 Java tests and 33 Python assertions for that revision. Other handover material reports 197 Java tests and 14 Python assertions. These may refer to different revisions, but the counts must not be merged into one “verified” number. The supplied source archive has no Gradle wrapper/build files and no copy of the reported verifier, so those test claims were not independently rerun from the uploaded archive. They remain report-derived, not independently confirmed.

### 7.11 Established by the experiments

- One clean stone impulse produces A=0.00441 and no first-step memory.
- The five-tick integration cadence materially affects decay and event aggregation.
- Continuous movement concentrated in one chunk can form memory/depth under current parameters; ordinary travel across multiple chunks needs spatially distributed tests.
- A connected initialized grid has a positive small-signal activation eigenvalue.
- One small seed can grow into large A/M/D without further external input.
- Modal intensity saturates quickly relative to its multi-minute decay.
- Historical logs are insufficient for exact causal reconstruction.

### 7.12 Not established by the experiments

- No live Minecraft/Fabric runtime was executed.
- No claim is made that all topologies or every initial condition diverge.
- Positive transport may be intended as propagation, but it is undocumented and destabilizes the zero state in the tested graph.
- Target gameplay calibration still requires approved expected ranges for movement/mining/combat/over-injection.
- Minecraft gameplay does not validate Substrate-X physical theory.

## 8. Defect register and required updates

Severity: **P0** blocks core correctness; **P1** causes silent inconsistency/untraceable behavior; **P2** weakens determinism, persistence or confidence; **P3** documentation/API cleanup. Kiro must recheck each issue against the actual workspace before editing.

### D-001 — P0 — Incoming-only transport is linearly unstable

Evidence: `SubstrateTransport.computeIncoming` adds positive neighbor input and no source-side loss exists; `FieldDerivative` multiplies it by 0.75. T2 derives a +0.0162495555 largest real eigenvalue from the full 3×3 linearized Jacobian, including diffusion.

Required update: choose redistributive flux or explicitly bounded positive propagation. Derive/test 1×1, 1×N, 3×3, 5×5 and irregular graphs. Keep other coefficients fixed while correcting transport.

Acceptance: zero state remains fixed; a small seed behaves according to the approved stability contract; no undocumented amplification crosses memory thresholds without further input.

### D-002 — P0 — Event ingestion is not authoritative

Evidence: bridge, manager, movement fallback, ritual, fatigue and forestry spread can queue input through different routes; logger creates substrate state.

Required update: one ingestion service owns validation, gates, initialization, dedupe, general impulse and modal signature routing. Logger becomes observational only.

Acceptance: static call-site search shows no external direct state mutation outside ingestion/integrator; telemetry on/off gives identical state trajectories.

### D-003 — P0 — Pending inputs can target chunks outside the integration set

Evidence: integration positions come from `substrateStates.keySet`; impulse enqueue does not create a state; forestry neighbor spread queues uninitialized targets.

Required update: initialize/schedule target states or include eligible pending-input targets in integration. Define unloaded target behavior and parent-linked child events.

Acceptance: every accepted input is consumed exactly once on the next eligible step or explicitly deferred/rejected; no orphan queues remain.

### D-004 — P1 — Movement-disabled fallback bypasses suppression

Evidence: when the bridge returns false, `TensionServerTick` directly queues movement input; the bridge returns false when MOVEMENT is disabled.

Required update: remove fallback and use typed ingestion status.

Acceptance: disabled movement produces no general/modal queue entry; enabled movement applies once.

### D-005 — P1 — First player position is compared with world origin

Evidence: first position defaults to `[0,0,0]` before delta calculation.

Required update: cache current coordinates and return on first observation.

Acceptance: first tick at far non-origin coordinates emits no movement event; next real movement emits one.

### D-006 — P1 — Event provenance lacks identity and correct magnitude

Evidence: mining/combat event records use magnitude 0.0; worldId and dimension duplicate; actor is display name; no event ID/source ID/parent ID/aspect signature.

Required update: immutable versioned event envelope with requested/applied amounts, source ID, event ID, signature, status/reason and integration-step linkage.

Acceptance: event → applied input → post-state delta → actuator result are joinable by event ID; no unexplained zero magnitude.

### D-007 — P1 — Historical gameplay trace is not causally replayable

Evidence: 1007 zero-magnitude events; unknown source version; many chunks nonzero before logged events; actuator ticks all exceed final server tick.

Required update: controlled fresh-world run with source SHA, initial snapshot, effective config, actual magnitudes and named clocks.

Acceptance: exact event sequence can be replayed from a known initial state; actuator and server clocks align or have a documented conversion.

### D-008 — P1 — Modal path is disabled by default and not user-configurable

Evidence: `modalEnabled=false`, no production assignment found, no config key in properties.

Required update: supported config/command lifecycle; log effective value in run metadata.

Acceptance: clean startup states effective flag; toggle changes real event→modal→interpretation→actuator path.

### D-009 — P1 — Modal mapping table is only partially wired

Evidence: table has DEEP_MINING/PORTAL entries; bridge applies modal contributions only for mining, forestry, combat.

Required update: route all event types through one mapping service or delete unused entries.

Acceptance: table-driven tests invoke real ingestion for every event type and assert exact modal input.

### D-010 — P1 — Current modal vector is not the intended general multi-aspect vector

Evidence: fixed two-value enum, fixed two-field NBT/network packet, fixed semantics.

Required update: namespaced aspect IDs, bounded registry/sparse vector, versioned persistence/network format, compatibility for existing channels.

Acceptance: third-party providers can register aspects without adding a new core enum constant per provider; unknown IDs fail safely.

### D-011 — P1 — Event signature is not part of provenance record

Evidence: `SubstratePerturbation` has no aspect signature; modal contribution is a separate bridge side effect.

Required update: put signature in immutable event envelope; ingestion routes it to modal accumulator.

Acceptance: every applied modal contribution has a parent event ID; disabled modal still records the event signature in telemetry.

### D-012 — P1 — Mob modifiers do not update or remove

Evidence: `MobBehaviorActuator` only adds modifiers when UUID absent; no update/removal path found.

Required update: track current intensity, update modifier or define timed/cooldown effect and removal.

Acceptance: intensity 0.41→0.8→0.2 follows documented behavior without duplicate modifiers or permanent stale boost.

### D-013 — P1 — Modal “hysteresis” is not implemented

Evidence: no previous state input; ext=0.80/com=0.79 still selects extractive with margin 0.01, despite comment claiming 0.05 hysteresis.

Required update: decide simple dominance margin vs true stateful hysteresis; implement and document exactly.

Acceptance: near-tie and oscillation tests pass against chosen semantics; neutral-state null/non-null contract is consistent.

### D-014 — P1 — Python lab is not source-identical

Evidence: legacy variants differ from Java equations and treat loop iteration as tick; production integrates every five server ticks and uses spatial transport.

Required update: designate this included verifier as a minimal independent reference or bring lab into exact parity; keep historical variants clearly labelled.

Acceptance: each equation/parameter maps to source; parity report covers spatial transport and event aggregation, not just isolated derivatives.

### D-015 — P1 — Effective parameters are not faithfully logged/documented

Evidence: public equation docs stale; metadata can show inactive overrides as effective; some config fields do not affect canonical equations.

Required update: log resolved runtime parameters; update equations/parameter docs; mark dead knobs inactive/deprecated or wire them deliberately.

Acceptance: changing each exposed parameter either changes its canonical term or is explicitly marked inactive; metadata matches runtime object.

### D-016 — P1 — Parameter cache ignores preset changes after initialization

Evidence: runtime `ParameterSet` is cached; preset changes do not reset cache.

Required update: immutable runtime configuration created at a defined lifecycle point or safely recreated on preset changes.

Acceptance: LAB→TUNED and TUNED→LAB order tests yield the same effective parameters.

### D-017 — P1 — Activation/memory config knobs do not control canonical equations

Evidence: overrides set `v2ActivationDecay`, `v2MemoryGain`, `v2MemoryDecay`, but `FieldDerivative` uses hard-coded activation dissipation, `memoryFormationGain` and `memoryDecayRate`.

Required update: wire to named active parameters or mark/remove as legacy.

Acceptance: one-variable perturbation tests prove effect or explicit inactivity.

### D-018 — P1 — CouplingMatrix is disconnected

Evidence: matrix initialized/copied but no canonical derivative reads found.

Required update: make it the single source of coupling or mark it lab-only/legacy.

Acceptance: coefficient mutation changes derivative if matrix is active; otherwise no API claims it is active.

### D-019 — P1 — Timestep and half-life comments are wrong/ambiguous

Evidence: derivative coefficients apply once per five server ticks, but several comments/reports interpret a step as one tick.

Required update: state units per integration step and convert to ticks/seconds in docs and telemetry.

Acceptance: discrete half-life tests cover A/M/D/B/S/modal with assumptions stated.

### D-020 — P1 — Continuous movement can create memory/depth quickly

Evidence: isolated 10-minute movement simulation crosses A=0.02 at tick 160, M begins at 165, T crosses 0.15 at 1555, D reaches 2.274 after 10 minutes.

Required update: define target behavior for travel vs mining/building/combat before tuning.

Acceptance: scenario matrix states acceptable memory/depth/tension after 10s, 30s, 2min and 10min for each activity.

### D-021 — P2 — Baseline standalone decay is fast

Evidence: at A=M=D=0, `dB=-(0.03+0.0005)B`; half-life about 5.6 seconds.

Required update: decide whether B is fast or slow; if slow, adjust only after target timescale is approved.

Acceptance: baseline recovery/decay tests match a stated seconds/minutes target.

### D-022 — P2 — Single impulse creates depth below memory threshold

Evidence: T1 peak D≈0.020327 at step 317 while M stays zero.

Required update: decide whether this transient is acceptable; if not, add a documented activity floor/history condition.

Acceptance: single-event D stays under approved tolerance while sustained activity still consolidates.

### D-023 — P2 — Memory maximum is soft, not hard

Evidence: saturation term uses 2.0 but state clamp is 4.0; historical sample M≈2.0635.

Required update: hard-clamp M at 2.0 or document soft equilibrium and allowable overshoot.

Acceptance: tests reflect the chosen contract.

### D-024 — P2 — NBT restore validates finiteness but not all ranges

Evidence: finite A/M/D/B/S values can be restored outside declared bounds.

Required update: clamp/reject all state ranges on restore; version and migrate modal schema.

Acceptance: negative, over-clamp, S>1, NaN/infinity, missing fields and old schema all restore safely.

### D-025 — P2 — Pending inputs can be lost on save

Evidence: general impulse map and modal input accumulator are transient.

Required update: queue transaction/barrier or durable exactly-once replay.

Acceptance: save immediately after event and before integration; no silent loss or duplicate.

### D-026 — P2 — Modal persistence depends on general state entry

Evidence: modal data is serialized inside the substrate-state loop.

Required update: require a general cell for every modal event or serialize modal cells independently.

Acceptance: modal-only event save/reload follows chosen contract.

### D-027 — P2 — Numeric input validation is absent

Evidence: impulse and modal add methods merge doubles without finite/sign validation.

Required update: reject NaN/infinity and invalid modal signs before mutation.

Acceptance: invalid inputs leave all state unchanged and emit a rejection record.

### D-028 — P2 — Threshold validation ignores effective clamp

Evidence: tuned clamp 1.5 caps T(x) at 0.6 while decoupled threshold is 0.72.

Required update: validate threshold reachability for effective preset.

Acceptance: each preset emits a reachable-threshold report; unreachable states are rejected/disabled or thresholds adjusted by approved decision.

### D-029 — P2 — Modal integration test bypasses production event path

Evidence: `ModalIntegrationLoopTest` manually applies mapping and modal input; it does not call the real bridge/callback path.

Required update: retain unit tests and add ingestion integration tests.

Acceptance: tests fail if a production mapping is not wired.

### D-030 — P2 — Actuator counts do not prove effect

Evidence: historical tick clocks mismatch; high invocation counts do not establish world mutation or calibrated outcomes.

Required update: log eligibility, attempt, cooldown rejection, success and observed effect separately.

Acceptance: every actuator report has a denominator and actual outcome.

### D-031 — P2 — Config metadata can misreport effective values

Evidence: metadata reports depth decay 0.0001 while tuning is false and actual default is 0.00002.

Required update: log requested config and resolved effective values separately.

Acceptance: effective-parameter hash can be recomputed from run metadata.

### D-032 — P3 — Public docs disagree with current source

Evidence: public equations document old thresholds and parameters; current source uses T(x) 0.35/0.60/0.72, M threshold 0.02, memory decay 0.0002, default depth decay 0.00002, S and partial modal state.

Required update: update equations, parameter catalog, state machine, substrate audit and extension status from verified source and ADRs.

Acceptance: every equation/threshold links to active source and a test; historical equations are labelled historical.

### D-033 — P3 — Legacy knobs/unused arguments obscure active model

Evidence: helpers accept unused parameters; legacy t1/t2/t3, coupling matrix and other config fields coexist with hard-coded equations.

Required update: classify every field as active, derived, test-only, legacy/deprecated or removed.

Acceptance: generated parameter usage report has no unexplained field.

### D-034 — P2 — Modal aggregation loses cause

Evidence: several event types collapse to EXTRACTIVE/COMBATIVE; source identity is not preserved in modal state or event signature.

Required update: preserve provenance separately; define aspects by semantics; keep opposite influences distinguishable where required.

Acceptance: equal T but different histories produce different modal vectors and provenance.

### D-035 — P1 — Input scales lack a common documented semantic unit

Evidence: movement fires every tick, mining is block-specific and rate-multiplied, modal inputs are fixed independently, and general events aggregate every five ticks.

Required update: define per-event input units and modal contribution semantics; calibrate at actual integration cadence.

Acceptance: burst-vs-spread, repeated activity and movement/mining/combat comparisons meet owner-approved target ranges.

### D-036 — P1 — The legacy 10-day S06 scenario is not production-equivalent

Evidence: `utd_math_analysis/utd_scenarios.py` uses threshold 0.05, memory decay 0.001, depth self-damping 0.008 and depth decay 0.0001; current supplied Java uses 0.02, 0.0002, 0.0001 and 0.00002. The scenario advances one step per server tick instead of every five ticks and applies continuous averaged input rather than the production event/multiplier pipeline. Its numeric output says M=0 and “TRIVIAL,” while its verdict says memory is forming and history persists.

Required update: mark S06 historical/invalid for current-production calibration. Keep it for provenance; do not overwrite it. Use `utd_reproducibility.py` for transparent source-equation local checks and add spatial/live tests before making gameplay claims.

Acceptance: reports clearly separate legacy-model outputs from current-source replays; every scenario declares its timestep, event scheduling, starting state, chunk loading assumptions, and effective parameters.

### D-037 — P1 — The archived “150 passing parameter sets” claim overstates the test coverage

Evidence: `utd_calibration.py` runs only C1–C6 in `grid_search()`; C7/C8 are not evaluated for candidate acceptance. The reported best threshold 0.003 is below the single-stone A increment 0.00441, but C1/C2 do not check whether M ever became positive. The script also uses the wrong integration cadence and no production mining-rate state machine.

Required update: withdraw “150 production-valid parameter sets.” Re-run a bounded search only after defining testable acceptance criteria and implementing the current Java timestep/event semantics. Include single-stone M=0, sustained-mining M>target, movement-only limits, multi-chunk dispersion, spatial stability and loaded/unloaded lifecycle behavior.

Acceptance: each claimed passing tuple includes a machine-readable row for every criterion actually run, the exact model revision, effective parameters, timestep, event schedule, and a reproducible command. No unexecuted C7/C8 criteria may be described as passed.

### D-038 — P1 — The proposed 0.003 threshold contradicts the single-event no-memory criterion

Evidence: with a clean stone event, A becomes 0.00441. At threshold 0.003, the next source-equation step forms M≈8.4481e-6 because the memory gate reads pre-update A. The archived calibration evaluator does not check M in C1/C2.

Required update: do not apply threshold 0.003 unless the product contract explicitly permits a single stone event to form memory. Otherwise preserve a threshold above the single-event response and solve sustained-input discrimination with an approved event/context rule rather than hiding the contradiction.

Acceptance: a regression test asserts M remains exactly zero after a single stone event plus at least one subsequent integration step under the approved no-memory threshold, while the approved sustained-mining scenario eventually forms memory.

### D-039 — P1 — Offline decay simulation does not match chunk lifecycle

Evidence: state integration is restricted to loaded/scheduled positions, while `pruneInactive` deletes state after a 45-minute default timeout (with conditional extensions). A three-day loop of zero-input integration is not equivalent to an unloaded chunk.

Required update: separately test (a) continuously loaded zero-input decay, (b) unloaded/frozen state, (c) TTL pruning, and (d) restart/reload. Do not call pruning “decay.”

Acceptance: telemetry identifies whether each sample came from a loaded integration, a frozen persisted state, or a pruned/recreated chunk.

### D-040 — P2 — Kiro calibration report contains a corrected but misleading table row

Evidence: the recovered report lists peak A=0.030 with a “below threshold/no memory” label while stating the active threshold is 0.02; it later corrects itself and says M does form. The same report states 190 Java tests/33 Python assertions, while another report version says 197 tests/14 assertions. These may be separate revisions, but they cannot be combined into one verification claim.

Required update: retain the original report as history, explicitly link corrections to the exact scenario and report revision, and quote only the corrected conclusion. Re-run tests in the actual checkout before treating either test count as current.

Acceptance: each test result has an exact commit/worktree identity, command, exit code, and captured output; any corrected numerical row is visibly marked corrected rather than left ambiguous.

## 9. Required implementation phases and stop gates

### Phase 0 — Read-only reconciliation

- Obtain actual workspace HEAD, branch, staged/unstaged/untracked status.
- Preserve all user work; do not reset, clean, overwrite or commit.
- Read this entire document and all active architecture/equation/parameter/state-machine docs.
- Compare actual source against the supplied archive and identify differences.
- Run `python3 utd_reproducibility.py` and compare with `results/utd_reproducibility_results.json`.
- Do not edit production code in Phase 0.
- Stop if the live source differs materially from the reviewed snapshot; reconcile first.

### Phase 1 — Stabilize general substrate

- Resolve D-001 only.
- Choose redistributive flux or bounded positive propagation.
- Keep all other coefficients fixed during the first transport change.
- Add numerical tests for one cell, line graph, 3×3, 5×5 and irregular graph.
- Compare exact zero, one seed, repeated seed, and steady external drive.
- Verify bounds/finiteness and approved no-input stability behavior.
- Do not implement new modal channels in this phase.

### Phase 2 — Centralize event ingestion

- Implement immutable event envelope and central ingestion service.
- Migrate mining, forestry, combat, generic bridge events, movement, sleep, ritual, fatigue and every other active source.
- Remove movement fallback bypass.
- Remove logger-created state.
- Make forestry spread child events with parent IDs or remove hidden neighbor impulses.
- Ensure targets are initialized/scheduled and every accepted input is consumed once.
- Keep general equations unchanged apart from the separately approved transport change.

### Phase 3 — Provenance, telemetry and parameter determinism

- Add event IDs, source IDs, accepted/applied status, requested/applied magnitudes, integration-step IDs and post-state linkage.
- Log resolved runtime parameters and effective modal parameters.
- Fix runtime parameter cache lifecycle.
- Mark inactive config fields or wire them in a separately approved change.
- Update public equation/parameter/state-machine docs from active source.
- Re-run the historical-log integrity audit on a fresh run.

### Phase 4 — Modal/provenance vertical slice

- Keep general and modal dynamics independent.
- Add event signature metadata and persistent modal vector as separate types.
- Expose `modalEnabled` through a supported config path.
- Use namespaced aspect IDs and versioned persistence/network schema.
- Map every event type through ingestion.
- Fix dominance semantics and mob modifier lifecycle.
- Add production-path tests; do not rely only on manually adding modal inputs in a unit test.
- Add no more channels than can be tested with concrete providers/consumers.

### Phase 5 — Controlled gameplay tests

- Start a fresh world and record exact source SHA/version/config.
- Capture a pre-event zero-state baseline.
- Run single event, repeated event, burst-vs-spread, movement, mining, combat, forestry, sleep, ritual and mixed-event scenarios.
- Save/reload immediately after event and before integration.
- Compare telemetry enabled/disabled: numerical state must match.
- Compare modal enabled/disabled: general state must match in v1.
- Record actual world effects, not just actuator invocation.

### Phase 6 — Two-provider cross-mod proof

- Provider A only; provider B only; A+B same chunk; A+B adjacent; A+B distant.
- Same general impulse but different signatures.
- Same signature but different provenance.
- Opposing heat/cold or fire/ice events.
- Reverse event order and explain any difference.
- Test missing optional provider and unknown aspect ID.
- Confirm one shared substrate receives both event sources while provenance remains distinct.

### Phase 7 — Independent verification and final gate

- Reviewer checks diff against each ADR and defect acceptance criterion.
- Run the complete Java suite in the actual repository environment.
- Run the independent Python verifier and compare outputs.
- Run a fresh Minecraft integration test with event IDs and modal snapshots.
- Audit for zero magnitudes, clock mismatch, missing IDs, uninitialized targets and duplicate application.
- Do not proceed to Antigravity until no P0/P1 blocker remains and Kiro's claims are independently reproducible.

## 10. Acceptance test registry

These are required tests, not claims that current source already passes them. Convert each into an automated test or documented manual runtime experiment with captured evidence.

### 10.1 General state and equations

- **G-001:** exact zero, isolated cell, no input → A/M/D/B/S remain zero.
- **G-002:** one 0.042 stone input → first A update is 0.00441 within tolerance.
- **G-003:** one stone input → M remains zero on first update because threshold uses pre-step A.
- **G-004:** isolated one-stone run for 10000 steps → D/B peaks match approved baseline.
- **G-005:** A just below 0.02 → no memory formation.
- **G-006:** A exactly 0.02 → strict-threshold behavior matches specification.
- **G-007:** A just above 0.02 → positive memory formation on following step.
- **G-008:** M=0, no input → M remains nonnegative and finite.
- **G-009:** M at 2.0, no spatial input → saturation term approaches zero.
- **G-010:** M slightly above 2 due diffusion → soft/hard maximum contract is explicit.
- **G-011:** D below dynamic capacity → growth requires documented activity/organization.
- **G-012:** D at dynamic capacity → positive growth term is zero.
- **G-013:** D above dynamic capacity → positive growth remains zero; damping/decay remain active.
- **G-014:** B=0, M=D=0 → resting recovery is zero.
- **G-015:** B>0, M=D=A=0 → decay follows documented coefficient.
- **G-016:** S=0, no organization → S does not grow.
- **G-017:** M and D positive, no disruption → S grows as specified.
- **G-018:** input above S damage threshold → damage uses approved raw/effective input.
- **G-019:** S=1 and positive external input → effective input is 40% of raw at rho=0.6.
- **G-020:** S=1 and negative relief input → sign/attenuation behavior follows approved contract.
- **G-021:** state at lower bounds → no negative state after integration.
- **G-022:** state at upper clamp → no value exceeds effective clamp.
- **G-023:** derivative returns NaN → no state mutation; diagnostic rejection/reset.
- **G-024:** derivative returns infinity → no state mutation; diagnostic rejection/reset.
- **G-025:** `integrateCopy` → original state remains unchanged.
- **G-026:** two-cell synchronous update → neighbors read tick-start state.
- **G-027:** one event before boundary → input consumed exactly once next eligible step.
- **G-028:** multiple general impulses in one window → consumed sum equals accepted sum.
- **G-029:** positive and negative general impulses → sign policy and A lower clamp hold.
- **G-030:** persisted state outside range → restore clamps/rejects to declared bounds.

### 10.2 Spatial stability and transport

- **S-001:** one cell, no neighbors → incoming transport is zero.
- **S-002:** two cells, one source A>0 and target A=0 → kernel matches formula.
- **S-003:** equal neighbor states → compatibility modifier is neutral.
- **S-004:** missing neighbor entry → missing-neighbor policy is explicit.
- **S-005:** 3×3 exact zero, no input → exact zero remains fixed.
- **S-006:** 3×3 one seed, no later input → approved stability behavior holds.
- **S-007:** 3×3 tiny uniform A → measured growth matches linearized eigenvalue.
- **S-008:** 5×5 one seed → graph-size behavior is stable and documented.
- **S-009:** 1×N line graph → tested separately from 2D grid.
- **S-010:** irregular graph → degree-dependent stencil scaling is documented.
- **S-011:** same values, different initialized graph → difference matches declared graph semantics.
- **S-012:** redistributive transport → total source/destination flux balances within tolerance.
- **S-013:** positive propagation → gain bound and stability criterion are proven/tested.
- **S-014:** transport at clamp → no negative/nonfinite transport.
- **S-015:** neighbor D greater than center → depth-gradient boost matches equation.
- **S-016:** neighbor D lower than center → no positive depth-gradient boost.
- **S-017:** high neighbor M → memory influence saturates as specified.
- **S-018:** center A near clamp → destination attenuation behaves as specified.
- **S-019:** neighbor state loads/unloads → no silent input drop or unexplained graph jump.
- **S-020:** no-input 10000-step run → bounds, finiteness and stability criteria pass.

### 10.3 Modal recurrence and interpretation

- **M-001:** empty vector → every registered intensity is zero.
- **M-002:** EXTRACTIVE x=0.08 from zero → first value 0.0740740741.
- **M-003:** COMBATIVE x=0.10 from zero → first value 0.0909090909.
- **M-004:** villager x=0.20 → first value 0.1666666667.
- **M-005:** extractive passive decay → half-life approximately 693 integration steps.
- **M-006:** combative passive decay → half-life approximately 346 integration steps.
- **M-007:** repeated x=0.08 → fixed point approximately 0.9867 before clamp.
- **M-008:** two aspects injected → both coexist without erasing each other.
- **M-009:** empty signature → no input-driven modal change.
- **M-010:** burst in one five-tick window → one saturation application per step.
- **M-011:** same total input spread across steps → timing difference matches declared contract.
- **M-012:** input accumulator → consumed/reset exactly once.
- **M-013:** negative modal contribution → rejected unless signed aspect model is approved.
- **M-014:** modal NaN → rejected before mutation.
- **M-015:** modal infinity → rejected before mutation.
- **M-016:** restore intensity above one → clamp/reject.
- **M-017:** unknown aspect ID → safe rejection or registry behavior.
- **M-018:** large aspect count → bounded memory and update time.
- **M-019:** modal disabled → no modal effects; general trajectory unchanged.
- **M-020:** modal enabled → actual production path creates and updates modal state.
- **M-021:** ext=0.80/com=0.79 → dominance/margin matches approved semantics.
- **M-022:** intensity rises 0.41→0.8→0.2 → mob modifier follows/removes as specified.
- **M-023:** extractive intensity crosses 0.3 → resource bias activates once according to policy.
- **M-024:** neutral modal state → null/neutral semantics contract is consistent across engine and DTO.
- **M-025:** event signature remains in provenance when modal updates are disabled.

### 10.4 Event ingestion and provenance

- **E-001:** mining → one event ID, one general impulse, one modal signature.
- **E-002:** combat → actual entity-dependent impulse is recorded and joined.
- **E-003:** forestry target → target impulse/signature share event ID.
- **E-004:** forestry neighbors → child events have parent ID and scheduled state.
- **E-005:** deep mining → table and production path agree.
- **E-006:** portal → table and production path agree.
- **E-007:** movement → general impulse follows configured mapping; no accidental signature.
- **E-008:** sleep relief → signed event is named and recorded.
- **E-009:** ritual → central ingestion owns impulse.
- **E-010:** fatigue → central ingestion owns impulse/provenance.
- **E-011:** disabled movement → suppressed, no fallback injection.
- **E-012:** disabled mining → no general or modal input.
- **E-013:** duplicate event ID → exactly once.
- **E-014:** missing source ID → rejected with reason.
- **E-015:** invalid world/dimension → rejected without mutation.
- **E-016:** invalid position → rejected without mutation.
- **E-017:** nonfinite general magnitude → rejected without mutation.
- **E-018:** nonfinite modal value → rejected without mutation.
- **E-019:** zero general impulse plus signature → allowed only if explicitly supported.
- **E-020:** general impulse plus empty signature → valid and explicit.
- **E-021:** multi-aspect event → every signature component applied once.
- **E-022:** unknown provider aspect → safe behavior.
- **E-023:** telemetry disabled → same numerical result.
- **E-024:** logger failure → no physics change.
- **E-025:** logger startup → no substrate state created.
- **E-026:** first player tick far from origin → no false movement.
- **E-027:** event on virgin chunk → target state exists before queueing.
- **E-028:** event on unloaded chunk → explicit deferred/rejected policy.
- **E-029:** save before integration → exact-once queue policy holds.
- **E-030:** prune with pending input → no orphan queue.

### 10.5 Telemetry, persistence, metrics and gameplay

- **T-001:** mining record contains requested/applied magnitude, not unexplained zero.
- **T-002:** event IDs join accepted event, applied input, integration and post-state.
- **T-003:** world/dimension fields are distinct and correct.
- **T-004:** stable actor UUID/source ID is present.
- **T-005:** suppression/duplicate/deferred status has reason.
- **T-006:** server tick, world time, integration step and wall-clock are distinct.
- **T-007:** run metadata records source SHA, versions and effective parameters.
- **T-008:** actuator eligibility, attempt, cooldown rejection and actual outcome are distinct.
- **P-001:** general state save/reload preserves values.
- **P-002:** modal vector save/reload preserves every registered aspect.
- **P-003:** save immediately after event preserves exact-once semantics.
- **P-004:** old `localTensions` NBT key remains compatible.
- **P-005:** missing baseline/S/modal fields default safely.
- **P-006:** unknown modal schema migrates or falls back explicitly.
- **P-007:** NaN/infinity/negative/over-clamp NBT values are sanitized.
- **P-008:** separate dimensions with same chunk coordinates remain isolated.
- **L-001:** one tracked chunk → global mean equals local T.
- **L-002:** values 0 and 0.8 → equal-weight mean 0.4.
- **L-003:** adding zero chunk changes mean according to declared denominator.
- **L-004:** load/unload behavior matches chosen aggregation domain.
- **L-005:** Nether/Overworld per-dimension metrics remain isolated.
- **L-006:** tuned clamp 1.5 flags threshold 0.72 unreachable.
- **L-007:** hysteresis transitions match documented boundaries.
- **W-001:** fresh chunk before first event is neutral.
- **W-002:** one stone creates small A pulse, no first-step M.
- **W-003:** 10 rapid stone breaks stay within approved bounds.
- **W-004:** one stone/second matches approved memory/depth target.
- **W-005:** 30 seconds movement matches approved travel target.
- **W-006:** 10 minutes movement matches approved high-occupancy target.
- **W-007:** combat sequence reaches modal threshold at intended event count.
- **W-008:** forestry target/neighbors behave according to explicit propagation policy.
- **W-009:** sleep relief is not over-applied by event cadence.
- **W-010:** ritual input is logged and applied once.
- **W-011:** modal off leaves general A/M/D/B/S trajectory unchanged.
- **W-012:** modal on visibly reaches an intended consumer.
- **W-013:** two equal-T chunks with different signatures produce distinct modal semantics.
- **W-014:** fire/ice history remains distinguishable if required.
- **W-015:** optional provider missing does not break core UTD.
- **W-016:** two providers can submit events to the same shared substrate.
- **W-017:** no-input long run has no unexplained activation growth.
- **W-018:** over-injection and recovery meet approved target behavior.

## 11. Documentation and source files that must be reconciled

Kiro must inspect and update, where present in the actual workspace:

- `docs/architecture_audit/EQUATIONS.md`
- `docs/architecture_audit/PARAMETER_CATALOG.md`
- `docs/architecture_audit/STATE_MACHINE.md`
- `docs/architecture_audit/00_EXECUTION_PIPELINE.md`
- `docs/architecture_audit/02_LOCAL_FIELD.md`
- `docs/architecture_audit/04_GLOBAL_SYSTEM.md`
- `docs/SUBSTRATE_AUDIT.md`
- `docs/AUDIT_REPORT.md`
- `demo/sinele/UTD_Multi_Aspect_Substrate_Extension.md`
- `analysis/utd_independent_verification.py` or current equivalent
- `simulation_lab/` and parity tests
- `README.md` and current project status/handover files

Do not delete historical lab files. Label each artifact as current production equation, independent verifier, historical model or proposed extension. Where the lab differs, document differences rather than making production source appear to match the lab.

## 12. Completion definition for Kiro

Kiro may report a phase complete only if all apply:

1. The diff is bounded to that phase.
2. Every changed file maps to an ADR or defect ID.
3. Approved ADRs are implemented or a deviation is separately proposed and approved.
4. Automated tests cover the relevant invariants and pass.
5. The independent Python model agrees with intended equations.
6. Effective runtime parameters and telemetry are causally joinable.
7. The phase acceptance matrix is marked PASS with evidence or BLOCKED with reason.
8. No P0/P1 issue in that phase remains open.
9. Another reviewer can reproduce the claim from the command and artifacts.
10. No user work was overwritten and no unauthorized Git operation occurred.

## 13. Final architecture summary

The intended architecture is not “injector classes each add numbers to a global pool.” It is:

`game/mod callback → immutable event + provenance + aspect signature → central validation/gating/initialization → general impulse queue + modal signature queue → synchronous general integrator + modal integrator → derived local/world/region metrics → interpretation → bounded server-side actuators → telemetry/client presentation`.

The event record preserves causality. The modal vector preserves accumulated semantic history. The general substrate preserves shared dynamics. The observation model measures local strain. The global metric summarizes a declared domain. Interpretation gives those values meaning. Actuators make controlled gameplay changes. Telemetry records the chain without influencing it.

The immediate goal is not to enlarge the feature list. It is to make the current model stable, deterministic, causally traceable and reproducible, then add aspects without reintroducing hidden side effects. The legacy S06 scenario and archived 150-set calibration count are explicitly not production validation.


## 14. Recheck addendum — 2026-10-27 (supersedes affected numerical statements above)

This addendum records a fresh pass over the exact mounted `utd_java_src.zip`, the archived math lab, the historical gameplay package, the public GitHub `main` documentation, and both reproducibility scripts. It does not imply production source has been changed.

### 14.1 Source identity and counts

- Uploaded Java archive SHA-256: `68e7b402b8be0d082d8cd2ec446450aa2693bc70da7f8e8ccbc6837713a73238`.
- Uploaded math archive SHA-256: `5a07e25b15c563dd5831044d6786fe1f257d07ccea81470bda2f6416593a4615`.
- Uploaded gameplay archive SHA-256: `c382dc5f403ae906fdda3f060690caf4c87c11ce4b8e15b82e06bc98488aea09`.
- The Java ZIP contains 196 files under `src/main/java` and 31 Java files under `src/test/java` (227 Java files total). One production-path file is named `src/main/java/com/utdmod/debug/AIDebugLoggerTest.java`, but it defines `AIDebugLogger`, not a test class. The source-count headline of 196 production + 31 test files is correct; a naïve filename-only `*Test.java` count returns 32 because of this misplaced/misnamed production class.
- The archive contains no Gradle wrapper, `build.gradle`, `settings.gradle`, or Maven `pom.xml`. The full Java test suite cannot be built from this archive alone. No Java compilation or Java test pass is claimed here.

### 14.2 Corrected spatial Jacobian calculation

The previous version used the adjacency-only expression `-0.015 + c × 2√2` as the finite 3×3 eigenvalue. That omitted the actual diffusion term. The conclusion remains correct, but the reported finite-grid eigenvalue must be replaced by the full Jacobian result.

At zero state, the exact source-derived first-order coefficients are:

- Per-neighbor transport contribution to `dA`: `c = 0.75 × 0.08 × exp(-1) × 0.5 = 0.01103638323514327`.
- Activation diffusion coefficient multiplying the stencil `mean(neighbor A) − local A`: `q = 0.75 × 0.35 × 0.20 = 0.0525`.
- Local linear activation term: `−0.015 A`.
- On the finite 3×3 cardinal grid, the full 9×9 linearized activation Jacobian, including normalized-neighbor diffusion, has largest real eigenvalue `+0.016249555531708544` per integration step.
- The uniform mode of an ideal four-neighbor regular lattice has zero diffusion Laplacian and coefficient `−0.015 + 4c = +0.02914553294057308` per integration step.

The result remains **linearly unstable**. The corrected finite-grid eigenvalue is computed by `utd_spatial_reproducibility.py`, using NumPy's eigensolver over the explicit matrix.

### 14.3 Corrected seeded-grid reproduction

The spatial script now defines the experiment as one `0.042` stone impulse on the center of a fully initialized 3×3 grid, followed by 1000 integration steps with no further external input (1001 total integration steps including the seed). It transcribes the source's cardinal stencil, transport modifier, incoming transport, field organization/erosion, all five general equations, synchronous snapshot/update ordering and clamps.

Reproduced result:

| Quantity after seed + 1000 no-input steps | Center | Grid mean | Grid max |
|---|---:|---:|---:|
| A | 0.4952335089 | 0.4057785953 | 0.4952335089 |
| M | 1.6075132105 | 1.1160214461 | 1.6075132105 |
| D | 1.2770174681 | 1.7594586439 | 1.9249636344 |
| B | 1.0925196995 | 1.0141259177 | 1.0925196995 |
| S | 0.1281068562 | 0.1036740712 | 0.1281068562 |

No additional event is supplied after the seed. At 4 integration steps/second, 1000 no-input steps take 250 seconds (4 minutes 10 seconds). This is a controlled finite-grid experiment, not a live Minecraft world run. It does not model chunk unloading/pruning, persistence boundaries, tuning-mode local-tension bias, or arbitrary loaded-neighbor topology.

### 14.4 Ambient/noise injector sweep

The uploaded source contains `RandomNoise` and `NoiseSignal`, but a repository-wide source-reference search found no production call site constructing/consuming `NoiseSignal` or calling `RandomNoise.next()` outside those utility classes. They are not shown to inject into the substrate. `CouplingSplit` contains `ambientInflow` and describes an old chunk-to-global coupling, but no construction/use call site was found in `src/main/java`; `TensionManager.tickGlobalDynamics(...)` is a deprecated no-op. The `ambient` label in `FieldActuatorRegistry` is a default intent name, not a substrate input.

Therefore the current evidence does **not** support the claim that a live ambient/noise injector is secretly feeding the general substrate. It does support a cleanup/documentation task: label these as unreferenced legacy utilities/stubs and remove them only after a whole-repository reference check in the actual checkout. Do not delete them blindly based on names alone.

Actual non-bridge mutation paths remain more consequential: movement fallback, session-fatigue insertion, `RitualBlock` direct insertion, and forestry neighbor spread. The local-tension bias is a separate endogenous input that is off by default but active when tuning is enabled. Sleep relief is currently sent as a signed negative impulse through the bridge every server tick while sleeping; because impulses are summed until integration every five ticks, this is sustained relief, not a one-time sleep event. Its intended rate and gate behavior still need approval and a cadence test.

### 14.5 Public GitHub is not the same source snapshot

The linked public repository `main` still exposes the four-variable `FieldDerivative` (`A/M/D/B`) and the public `EQUATIONS.md` documents the older `0.05` memory threshold and `0.001` memory decay. The uploaded ZIP has a fifth state variable `S`, threshold `0.02`, decay `0.0002`, and modal implementation. The ZIP has no `.git` metadata, so its exact source commit/patch provenance cannot be established. Public GitHub should be used as historical/reference evidence, not as a replacement for the uploaded source. Do not reset the user's working tree to public `main` to make the files match.

### 14.6 Architectural interpretation reaffirmed

The architecture decision remains a **target contract**, not a claim that the current implementation is already correct. The intended flow is:

`game/mod callback → immutable event envelope (source, event ID, location, requested general impulse, aspect signature) → central validation/gating/deduplication and target-state scheduling → separate general-input and aspect-input queues → synchronous general integrator and modal integrator → derived local observations and declared-domain aggregates → interpretation → bounded server-authoritative actuators → joined telemetry`

Event provenance and event aspect signature are immutable event metadata. The persistent modal vector is a separate accumulated regional state. In v1, aspect metadata updates modal state but does not silently enter `FieldDerivative`; only a separately approved future coupling equation may do so. General state is `A/M/D/B/S`. Local tension remains the specified A/M/D observation. Global tension remains a declared aggregate over a clearly specified domain, not a duplicate ODE.

### 14.7 What is now reproducible versus still blocked

**Reproducible in this package:** source-default isolated equations, single-stone threshold comparison, synthetic mining cadence scenarios, finite-grid linear stability, and the seeded 3×3 no-input run. The spatial script and its JSON output are included in the ZIP.

**Still not validated:** Java/Fabric execution; the actual user's working-tree revision; effective live parameter values; exact replay of historical gameplay; long-session chunk-load/prune behavior; modal persistence through save/reload; a production-accessible aspect registry; two independent mods using one substrate; and actuator effects under a real modpack. These are not cosmetic polish. They are the remaining acceptance gates.

### 14.8 Required decision before implementation

The owner should approve the semantic contract and specifically choose whether transport is (a) redistributive flux with source-side loss, or (b) positive propagation with a deliberate nonlinear seed threshold and a proven bounded regime. Until this choice is made, the correct action is not to tune the gain by guesswork. Kiro/Antigravity must preserve the source and artifacts, run read-only reconciliation first, then implement one approved phase at a time with the listed falsifiable tests.


### 14.9 Additional state-lifecycle and player-cache defects found in the recheck

These findings were discovered by following every `getOrCreateSubstrateState`, `getSubstrateState`, `getOrCreateModalState`, `touch`, and player-cache call site in the uploaded source. They were not covered explicitly in the original 40-item defect register and are added here rather than hidden in prose.

#### D-041 — P1 — HUD/telemetry/observation can create or refresh substrate state

- `ChunkTensionData.getOrCreateSubstrateState(pos)` both creates a zero state if absent and calls `touch(pos)`, updating the TTL timestamp.
- `TensionServerTick`'s HUD path calls `ChunkTensionManager.getOrCreateSubstrateState(world, playerChunk)` every 40 server ticks for each player. This means a read/display path can create a substrate state for a chunk that has had no accepted perturbation.
- `ExperimentLogger.logPerturbationEvent` calls `getOrCreateSubstrateState` before checking whether the event was enabled in `ResearchPerturbationBridge`. Therefore a suppressed/disabled attempted event can create a zero-state node and produce a snapshot.
- `InterpretationService.interpretWorld` contains a fallback that creates states for any passed position absent from its snapshot. The current primary caller passes `loadedSubstrateChunks` derived from existing states, so that fallback does not appear to create new states in that normal path; retain it in the static audit but verify all callers before changing it.
- `ChunkTensionData.getSubstrateState` and `getModalState` also call `touch(pos)` despite being read-shaped APIs. Calls can extend TTL even when the caller is only observing state; `getSubstrateState` touches the timestamp even if the returned state is absent.

Why it matters: adding a zero-state chunk changes the eligible denominator of the global mean and changes the initialized spatial graph over which transport is calculated. Touching a state from a read path can keep it alive and delay TTL pruning. This does not itself add positive activation, but it changes the state topology, aggregation domain, and lifecycle. It also undermines the ADR-016 requirement that accepted ingestion owns state creation.

Required correction: separate `peek`/read-only APIs from `touch`/write APIs. Only accepted ingestion, controlled initialization, or persistence restore should create a state. Telemetry must never create a state. HUD/interpretation must use non-mutating reads and show zero/unknown without creating a substrate node. Replace access-time TTL with the explicit lifecycle policy in ADR-016. Add a test proving that enabling HUD, telemetry, or observation does not change the state-key set, global denominator, TTL timestamps, or numeric trajectory.

#### D-042 — P1 — Session fatigue is not scoped to an actual login session

`PlayerStateIntegrator.sessionTicks` is a static map keyed by player UUID. The source increments it on player ticks and injects fatigue after 72,000 accumulated ticks, then every 1,200 ticks. A source-wide search found no logout/removal path for `sessionTicks`. The name/comment says “session,” but the counter can accumulate across disconnect/reconnect periods while the server process remains alive. The map is also not bounded by active players.

Required correction: choose and document the intended semantic: per-login session, cumulative world-play time persisted per UUID, or per-world active ticks. Implement the corresponding lifecycle and persistence deliberately. Do not call it session fatigue if it silently counts across separate sessions. Test logout/rejoin, server restart, and two worlds.

#### D-043 — P1 — Movement cache is not cleared for disconnected players

`TensionServerTick.lastPlayerPos` is a static UUID→coordinate map. The inspected source removes disconnected players from `lastKnownRegionByPlayer`, but no equivalent cleanup of `lastPlayerPos` was found. On first-ever survival observation, `computeIfAbsent(..., new double[3])` starts at the world origin and can create a false movement event. On reconnect, a retained old position can instead create a large synthetic displacement from the previous session's last position. These are two variants of the same cache-lifecycle defect.

Required correction: use an explicit “position initialized” record, seed it with the current position and emit no movement event on first observation. Remove entries on logout and world/session transitions. Add tests for first tick at nonzero coordinates, logout/rejoin at a distant position, dimension change, teleport, and creative/spectator transitions. If teleports should not count as walking, detect them explicitly.

### 14.10 Final completeness boundary

The source sweep now covers: active general impulse sinks; generic and specialized bridge paths; movement and fatigue; ritual; forestry fan-out; sleep relief; logger and HUD state creation; read APIs that refresh TTL; session/player caches; modal contributions; global aggregation and actuator consumers; unused noise utilities and legacy global-coupling stubs. This is materially broader than a math-only audit, but it is not a mathematical proof that no defect exists anywhere in 196 production Java files.

The responsible claim is: **the listed findings are reproducible and the package provides an executable path to retest them; exhaustive correctness remains unproven until the actual checkout is reconciled, the Java build/test suite is run, and the acceptance matrix passes.** Do not describe the current system as near-complete or “only needing polish” while D-001 through D-043 include open P0/P1 issues.


### 14.11 Architecture choice locked for the implementation prompt

To prevent the agents from treating a central design choice as an open question, the intended v1 default is now explicit: **the activation spatial dynamics are one pairwise redistributive edge-flux operator**. The source must pay for the activation the destination receives; the spatial contribution must have zero graph-sum over the active edge set before local reactions. The flux is conductance times activation difference, with symmetric state-dependent conductance and a positivity-preserving bound. Positive spatial amplification is out of scope for the corrected v1. Any later amplifying regime must be a separately approved extension with an explicit threshold and bounded stability analysis.

The target metric domain is also explicit: local tension is per chunk; regional metrics are over registered region members; persistent per-dimension world tension is the mean over retained registered states including unloaded states; a loaded-only mean is a separate operational diagnostic. Cross-dimension aggregation is optional and never silently substituted for a dimension-local value in a world actuator. This eliminates the current ambiguity where a single `globalTension` name can mean a loaded-only mean across multiple dimensions.
