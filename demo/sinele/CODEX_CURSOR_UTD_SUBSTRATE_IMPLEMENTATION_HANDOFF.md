# Codex cursor Handoff: UTD Substrate Field Contract, Multi-Aspect Integration, and Gameplay Validation

**Project root:** `/home/lenovo/Git/new_world`\
**Research-artifact directory:** `/home/lenovo/Git/new_world/demo/hia`\
**Primary objective:** Turn the best-supported parts of the
substrate-field research into a coherent, tested, maintainable
production implementation in UTD, without blindly copying research-probe
coefficients or claiming that toy simulations validate the Java runtime.

------------------------------------------------------------------------

## 1. Mission

You are entering an existing UTD Minecraft/Fabric project with a
substantial research trail. Do not begin by rewriting the system or by
treating every file in `demo/hia` as equally authoritative. First
establish the actual state of the repository, identify which code is
production, which artifacts are exploratory, and which tests are
currently trustworthy. Then make a bounded implementation plan and
execute it.

The target is a field model whose behavior is understandable and
testable during real survival gameplay:

-   **Activation (A):** short-lived response to recent perturbations. A
    single mining action should produce a small, brief response;
    sustained/high-rate input can produce a stronger response. A should
    dissipate quickly when forcing stops.
-   **Memory (M):** medium-term buffer representing sustained
    activation, not a one-event threshold trigger. Formation should
    require activation to persist for a configured duration, with a
    smooth ramp rather than an instantaneous switch. Memory should decay
    over minutes, not instantly.
-   **Depth (D):** long-lived cumulative ledger of field history. A
    single event must contribute negligibly. Repeated local events,
    sustained filtered activation, multi-aspect activity, and
    transport/corridor throughput may all contribute. D must not depend
    only on M: a busy corridor can accumulate many small events without
    any single location sustaining A long enough to form M. D should
    decay much more slowly than M, with no unexplained rapid collapse.
-   **Structural resistance (S):** independent persistent state. Sharp
    bursts can damage it; coherent sustained conditions plus M/D history
    can rebuild it. S must attenuate future forcing where the existing
    model contract specifies that behavior. Avoid making S merely an
    algebraic restatement of M and D.
-   **Baseline (B):** regional/spatial summary of persistent conditions,
    not just another interchangeable local counter. Determine whether
    the production design should use a regional manager/aggregate, local
    estimates, or both, and make their semantics explicit.
-   **Multi-aspect state:** perturbations from mining/extraction,
    combat, industry, thermal events, magic/arcane activity, biological
    systems, fluids/hydrology, dimensional activity, etc. should have
    distinct signatures where supported. Equal total input from
    different aspects must not automatically become identical state if
    the model claims those histories are physically/semantically
    different.

These are intended semantics and acceptance targets, not proof that the
current implementation already satisfies them. Where the current code
and contract disagree, document the discrepancy and resolve it with
tests.

## 2. Repository and artifacts to inspect

Start at the project root. Inspect, at minimum:

-   `START_HERE.md`, `README.md`, `build.gradle`, `gradle.properties`,
    and relevant Gradle settings.
-   Production Java under `src/`, including the actual field
    derivative/integration, chunk state persistence, transport, event
    injection, aspect/modal state, interpretation, and any
    debug/telemetry interfaces.
-   `simulation_lab/`, `tools/`, `analysis/`, `validation_2026-10-25/`,
    `implementation_results_2026-10-25/`,
    `multi_vector_prep_2026-10-25/`, `logs/`, and relevant archived
    material. Determine which are active, stale, or historical; do not
    assume from directory names alone.
-   The research files in `demo/hia/`, including:
    -   `UTD_FIELD_CONTRACT_AND_COUPLING_V1.md`
    -   `UTD_INTERPRETATION_AND_MULTI_ASPECT_API_V1.md`
    -   `UTD_FIELD_IMPLEMENTATION_GATES_V1.md` (if present in the
        directory)
    -   `UTD_HYBRID_RICH_FIELD_PROBE_V9_RESULTS.md`
    -   `utd_hybrid_rich_field_probe_v9.py`
    -   `utd_hybrid_rich_field_gate_v9.json`
    -   `utd_hybrid_rich_field_scenario_summary_v9.csv`
    -   `utd_hybrid_rich_field_S_sweep_v9.csv`
    -   `utd_hybrid_rich_field_trajectories_v9.csv`
    -   earlier V2--V7 reports, scripts, and CSVs where they explain a
        design change or expose a failed hypothesis.
-   `UTD_FIELD_CONTRACT_RESEARCH_BUNDLE_V9/` and its ZIP, if present.
-   The Minecraft event hooks and tests that determine how real gameplay
    actions become input to the field.

Do not edit generated build output, unrelated systems, backups, or
archives merely to make the repository look clean. Do not delete
research history. Keep changes focused and reviewable.

## 3. Evidence hierarchy and research discipline

Use this evidence hierarchy:

1.  **Current production source + tests run against it** determine
    current behavior.
2.  **Current design contract** defines intended behavior, but does not
    prove implementation.
3.  **Python probes and CSVs** are exploratory models useful for
    hypothesis testing and scenario design, not production validation.
4.  **Older reports and lab models** are historical context. Verify the
    script/version/parameters before trusting any result.

In particular:

-   The V9 Python probe is not the production Java implementation. Do
    not copy its constants into Java without dimensional analysis,
    mapping to the actual integration timestep, and tests against the
    intended behavior.
-   Previous reports include incompatible or suspect ranges and model
    variants. Reproduce important claims from the relevant script before
    using them.
-   Preserve the distinction between a negative test result, an
    implementation bug, a failed hypothesis, and a successful
    validation. Do not market any of these as something else.
-   Do not claim a test passed unless you actually ran it and captured
    its result.
-   Do not infer that an event is supported just because an enum value
    or adapter name exists. Trace the event from source hook to input
    accumulator, field integration, persisted state, interpretation, and
    any gameplay effect.
-   Keep units and timescales explicit. If the integration occurs in
    discrete steps, convert rates consistently between seconds,
    Minecraft ticks, and integration steps.

## 4. Required initial reconnaissance

Before changing production code:

1.  Record the current Git branch, working-tree status, recent relevant
    commits, Java/Fabric/Minecraft versions, and baseline build/test
    results.
2.  Map the runtime pipeline for each field component:
    -   event source -\> injection/accumulator -\> integration cadence
        -\> state update -\> transport -\> persistence -\>
        interpretation/telemetry -\> gameplay consumer.
3.  Identify which A/M/D/S/B variables are persisted, clamped, reset, or
    recomputed; identify load/unload behavior and any chunk-boundary
    effects.
4.  Identify existing test coverage, disabled tests, flaky tests, and
    tests that do not actually exercise production code.
5.  Trace every supported perturbation type into the aspect/modal
    system. Verify whether aspect state is coupled into A/M/D/S/B or
    remains a sidecar.
6.  Reproduce relevant baseline scenarios using the existing simulation
    lab and tools. Save commands, environment, parameters, outputs, and
    exit codes.
7.  Write a concise source-grounded gap report with:
    -   verified current behavior;
    -   intended behavior not currently met;
    -   uncertain/untested behavior;
    -   likely regression risks;
    -   proposed implementation sequence.

Do not stop after writing the gap report. Continue into implementation
unless a blocking ambiguity, destructive operation, missing dependency,
or failing baseline makes safe progress impossible. If blocked, make all
independent progress and report the precise blocker.

## 5. Core model requirements

### 5.1 Activation A

Inspect the actual injection magnitude, event-rate multipliers,
integration timestep, saturation, decay, transport contribution, and
resistance attenuation.

Required behavior:

-   A single normal mining event produces a small, short-lived response.
-   Sustained/high-rate activity can raise A substantially but within
    documented bounds.
-   After forcing stops, A falls on the intended short timescale
    (initial design target is a few seconds at low A; validate against
    actual gameplay and avoid treating this target as already
    calibrated).
-   Repeated events must be based on a well-defined rate/window or
    decaying event signal. Avoid an event counter whose effective
    multiplier grows without a clear bound or interpretation.
-   Spatial transport must not create unexplained energy/input or
    numerical instability.

### 5.2 Memory M

Required behavior:

-   M formation depends on **continuous or sufficiently sustained
    above-threshold exposure**, not just on crossing A threshold once.
-   Use a timer/exposure accumulator with explicit reset or decay
    semantics and a smooth formation ramp.
-   M should retain meaningful history after A has declined, then decay
    on a medium timescale.
-   Verify the intended example trajectory (e.g. strong sustained
    activation for roughly a minute yields a moderate, not instantly
    saturated M) against the implementation. Treat numerical examples as
    calibration targets, not sacred constants.
-   Test interruption: a short burst, a gap, then another burst must not
    be mistaken for one uninterrupted sustained interval unless the
    contract explicitly chooses cumulative exposure.

### 5.3 Depth D

Depth is a persistent ledger, not a copy of M.

Required behavior:

-   One isolated event produces a negligible D change.
-   Repeated sparse events can accumulate D gradually even when M
    remains near zero.
-   A corridor/transport scenario can affect an intermediate location
    without direct local events, but the amount must be explainable by
    measured transport/flow and local field exposure.
-   D growth may include separately measured filtered activation
    exposure, M, normalized absolute transport throughput,
    aspect-resolved exposure, and carefully justified spatial
    organization terms. Keep terms separately observable in diagnostics
    so their contributions can be tested.
-   Saturation/capacity and attenuation by S must not cause sudden
    collapse. If capacity is dynamic, changing capacity must not
    silently erase stored D.
-   D decays far more slowly than M. Establish the actual
    half-life/e-folding implied by the discrete update and test it over
    hours/days of simulated time.
-   Avoid double-counting the same event through direct activation,
    modal activity, memory, and transport without an explicit rationale.
-   Test both no-flow and flow cases, and ensure zero flow contributes
    exactly zero through the flow term.

### 5.4 Structural resistance S

Required behavior:

-   S is an independent, bounded, persistent state.
-   Damage responds to **sharpness/burstiness** (for example, a bounded
    measure of positive activation change or a high-frequency impulse
    signal), rather than treating a stable plateau as equivalent to a
    sharp burst solely because A is high.
-   Sustained coherent conditions plus persistent M/D history can
    rebuild S smoothly.
-   Recovery must have explicit semantics. Do not make S permanently
    damaged just because current activation is zero, and do not force
    every region to the same value without a defined neutral/reference
    state.
-   More S should attenuate future injection according to the intended
    contract.
-   Run sensitivity sweeps over burst thresholds/gains and
    recovery/build rates. Avoid coefficients that make S collapse to
    zero after ordinary gameplay unless that is an intentional,
    evidenced design choice.

### 5.5 Baseline B and spatial semantics

Required behavior:

-   Decide and document the meaning of local baseline versus regional
    baseline.
-   If B represents regional conditions, implement it as a real
    aggregate/manager or a rigorously defined approximation---not a
    per-chunk state that happens to be named B.
-   Test spatial heterogeneity: an active mine, a quiet forest, a
    long-lived scar, a high-throughput corridor, and a resilient
    settlement should not be forced into one identical state.
-   Test chunk loading/unloading, region boundaries, and incomplete
    neighbor availability. Ensure that loading a chunk does not create a
    spurious field pulse or erase long-lived history.

### 5.6 Multi-aspect vector and provenance

Audit the current code before choosing a migration. A small precursor
with two modal slots is not equivalent to a full multi-aspect field.

Required behavior:

-   Use a stable aspect identifier/registry or another maintainable
    approach. Avoid scattering raw array indexes across the code.
-   Support extension by other mods through a documented adapter/event
    API, with bounded inputs and validation.
-   Keep the source/aspect contributions distinguishable long enough to
    support interpretation, debugging, and calibration.
-   Persist required aspect state and schema/version information. Test
    save/reload and migration from worlds created before the new state
    existed.
-   Do not make every aspect affect every field component by default.
    Coupling coefficients must be explicit and testable.
-   Preserve compatibility for existing mining/combat events unless a
    deliberate migration is documented.
-   Equal aggregate input tests must compare different aspect signatures
    and demonstrate the expected differences in
    decay/trajectory/classification.
-   Bound aspect state and handle unknown aspect IDs gracefully.
-   Do not introduce unbounded per-event logs or unbounded source-key
    maps in chunk NBT.

## 6. Transport and numerical correctness

Audit the real Java transport implementation, not just the Python graph
probe.

-   If transport is intended to be conservative, compute pairwise edge
    flux once and apply equal/opposite flux to endpoints.
    Destination-specific multipliers applied after summing flux may
    break conservation; prove or correct this with a graph-sum test.
-   If the intended system is deliberately non-conservative, document
    the physical/gameplay meaning of the source/sink terms and test the
    expected balance.
-   Test 1×N, N×N, irregular/corridor graphs, boundaries, and
    missing/unloaded neighbors.
-   Verify boundedness, finite values, timestep stability, no
    NaN/Infinity, and deterministic replay for a fixed event sequence.
-   Check the stability of the actual integration scheme when nonlinear
    feedback and transport are combined.
-   Keep diagnostic contributions for injection, decay, transport,
    memory formation, depth formation/erosion, and resistance
    damage/recovery so conservation and drift can be investigated.

## 7. Gameplay data: collect first-party traces; use public datasets carefully

The implementation must not depend on a huge ML dataset at runtime.
Gameplay datasets are for offline characterization and scenario design.

Build or improve a lightweight **opt-in UTD gameplay telemetry
recorder** that records semantic events, not private unrelated activity.
At minimum, consider:

-   world/session-relative timestamp and elapsed game ticks;
-   dimension and coarse spatial cell/chunk identifier (avoid exposing
    player identity by default);
-   event type and source mod/adapter ID;
-   count/intensity and relevant material/category;
-   field snapshot before/after, plus A/M/D/S/B and aspect vector where
    practical;
-   local neighbor/transport diagnostics when enabled;
-   relevant context such as nearby player count, mining rate, machine
    activity, combat, heat/magic/portal events if those are supported;
-   version, configuration, world-seed handling policy, and schema
    version.

Requirements:

-   Opt-in, documented, local by default, bounded file size, rotation,
    and a clear disable/delete path.
-   No chat contents, account identifiers, unrelated desktop input, or
    raw keylogging.
-   Prefer semantic game events to raw key presses. If raw input is
    necessary for a separate research experiment, it must be a separate
    explicit opt-in with clear disclosure and minimization.
-   Export anonymized aggregate traces to CSV/JSONL for offline replay.
    Provide a replay harness that feeds recorded semantic events into
    the model without requiring Minecraft to run.
-   Include a scenario catalogue from early survival through mining
    networks, villages/bases, Nether/End activity, automation/modded
    machinery, and multi-player hotspots.
-   Keep real observed traces distinct from synthetic stress tests.

Research public Minecraft trajectory/action datasets such as MineRL and
the OpenAI VPT releases. Determine what is actually available, its
license/terms, schema, task coverage, size, and whether it includes
actions, observations, checkpoints, or only video. Do not assume public
gameplay videos contain exact keypresses. Do not download massive data
without checking disk space, license, relevance, and a sampling plan.
The primary target is distributions of **semantic world perturbations**
(mining rate, combat, construction, machinery, travel/corridor use,
magic/thermal events), not imitation learning.

## 8. Tests and acceptance gates

Create or update tests at the lowest appropriate layer, then run the
full project validation. At minimum, test:

1.  Single-event impulse: A responds briefly; M remains negligible; D
    increment is negligible; no state becomes non-finite.
2.  Sustained activation: M begins only after the configured
    sustained-exposure qualification and grows smoothly.
3.  Interrupted activation: exposure timer behaves as specified after a
    gap.
4.  Recovery: A decays quickly, M decays on a medium timescale, D
    persists much longer, S recovers according to its documented rule.
5.  Sparse repeated events: D accumulates gradually even if M never
    forms.
6.  Corridor: a no-direct-input center cell receives only explainable
    flow-related change.
7.  Burst versus plateau: equal/near-equal total input with different
    temporal shape produces the intended S distinction.
8.  Resistance attenuation: otherwise-identical forcing produces less
    effective input when S is higher.
9.  Aspect distinction: equal total input with different aspect vectors
    produces expected different decay, classification, or state
    trajectory.
10. Persistence: save/reload preserves long-lived state and aspect
    values without an artificial pulse.
11. Migration: older world/chunk data loads with safe defaults.
12. Transport: pairwise conservation or explicitly documented balance
    law on multiple graph shapes.
13. Bounds: all states remain within their specified bounds under
    ordinary and stress inputs.
14. Multiplayer/spatial scaling: compare one player, several players
    sharing a hotspot, and many players spread across regions. Use
    **event density and spatial distribution**, not player count alone,
    as the independent variables.
15. Performance: measure integration cost and allocation behavior under
    realistic loaded-chunk counts. Do not claim scalability from a tiny
    toy graph.

For each gate, record exact command, environment/version, pass/fail, key
metrics, and output path. A Python-only pass must not be labelled a Java
production pass.

## 9. Implementation strategy

Proceed in small, reviewable stages. You may implement the full agreed
scope, but do not make one enormous unreviewable rewrite.

### Stage A --- Baseline and contract reconciliation

-   Establish baseline build/tests and repository status.
-   Produce a source map and a discrepancy table mapping contract
    statements to concrete production classes/methods and tests.
-   Identify stale artifacts and conflicting constants without deleting
    them.

### Stage B --- Correct core field semantics

-   Implement sustained-exposure Memory formation.
-   Correct Depth so it is a slow ledger influenced by filtered
    activation, Memory, and measurable flow/corridor throughput;
    preserve justified spatial terms.
-   Correct S burst-damage versus coherent recovery semantics.
-   Resolve local/regional B semantics.
-   Audit transport conservation and timestep stability.
-   Add focused unit/integration tests before proceeding.

### Stage C --- Multi-aspect API and persistence

-   Extend the existing aspect precursor only after tracing
    compatibility and save format.
-   Introduce/complete stable aspect IDs, event adapters, validation,
    persistence, migration, and interpretation.
-   Add equal-aggregate/different-signature tests.
-   Ensure current UTD mining/combat integrations still work.

### Stage D --- Replay, telemetry, and scenarios

-   Build opt-in semantic telemetry and offline replay if not already
    present.
-   Define realistic synthetic scenarios and add replayable event
    fixtures.
-   Compare model outputs with available public dataset statistics only
    where schema and semantics make the comparison valid.
-   Do not tune the field to match a dataset that measures only
    keypresses or video without a defensible mapping to world events.

### Stage E --- Validation and gameplay

-   Run unit tests, integration tests, Gradle build, relevant simulation
    lab scripts, and repository validation tools.
-   Report any failures, including pre-existing failures.
-   If feasible in the environment, launch the game/mod test harness. If
    not, give the exact manual test steps for a real Minecraft survival
    session.
-   Do not claim actual gameplay was tested unless a real session was
    run and its trace inspected.

## 10. Engineering requirements

-   Follow the project's current style, Java/Fabric conventions, and
    supported Minecraft version.
-   Prefer explicit configuration/constants with units and documented
    defaults.
-   Avoid magic numbers and hidden coupling.
-   Keep performance-sensitive per-tick/per-chunk work allocation-light.
-   Keep NBT/data migration backward-compatible where feasible.
-   Do not add large dependencies without demonstrating why they are
    needed.
-   Do not add network calls or remote telemetry.
-   Avoid unrelated refactors.
-   Do not change public APIs casually; document compatibility impact.
-   Keep research scripts as research scripts. If adapting one into
    production, port the *tested behavior and equations*, not its Python
    structure.
-   Add comments explaining model semantics, not narrating obvious code.
-   Keep debug instrumentation controllable and cheap when disabled.

## 11. Deliverables

When finished, leave the repository with:

1.  Production implementation changes.
2.  Unit/integration tests and any replay fixtures.
3.  A short implementation report, preferably under `docs/` or the
    existing project documentation structure, containing:
    -   files changed and why;
    -   equations/units/timescales implemented;
    -   before/after behavior;
    -   tests run and exact outcomes;
    -   simulation-lab and replay results;
    -   performance measurements;
    -   migration/compatibility notes;
    -   remaining calibration risks and known limitations;
    -   exact manual Minecraft test plan.
4.  Machine-readable gate results (JSON or CSV) where that matches
    existing conventions.
5.  A concise list of commands for reproducing validation.

Do not produce a victory report that hides failures. State clearly which
requirements are implemented, tested, partially tested, or not tested.

## 12. Definition of done

The work is ready for a real gameplay validation pass when:

-   A/M/D/S/B have distinct, documented meanings and tested timescales.
-   A single event cannot meaningfully scar a region.
-   Sparse repeated events and corridors can build Depth gradually
    without requiring sustained Memory.
-   S responds differently to sharp bursts and stable plateaus, with
    credible recovery.
-   Aspect signatures remain distinct and persist safely.
-   Transport obeys its stated balance law.
-   Save/reload and older-world migration are tested.
-   The full test/build pipeline has been run and results recorded.
-   A semantic replay can reproduce scenarios deterministically.
-   The report distinguishes simulation evidence from real Minecraft
    gameplay evidence.

**Important:** Passing these gates does not prove that every coefficient
is finally calibrated or that the system is ready for every modpack. It
means the production implementation has a coherent contract and a
credible path into controlled survival-session testing. Gameplay traces
should then inform calibration rather than replace the model's
semantics.

## 13. Final response format

At the end of the task, report:

-   **Implemented:** concrete code changes.
-   **Validated:** exact tests/commands and results.
-   **Not validated:** anything not run in a real game or production
    environment.
-   **Known risks:** especially coefficient calibration, performance,
    mod interoperability, and data migration.
-   **How to run the first gameplay test:** a short, ordered checklist.
-   **Next gate:** the single most important remaining blocker.

Do not merely tell the user what should be done. Make the changes that
can safely be made in this checkout, test them, and give evidence.
