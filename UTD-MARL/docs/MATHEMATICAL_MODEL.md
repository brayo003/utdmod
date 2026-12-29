# Mathematical Model

This document summarizes the validated UTD substrate model embedded in the
canonical `java_faithful_substrate.py` and its bit-identical Numba backend
`accelerated_substrate.py`. It is explanatory documentation only; the canonical
code is authoritative. No equation, coefficient, gate, or integration order was
changed by packaging.

## State variables per cell

Each discrete 2-D grid cell stores 13 scalar fields (`State`):

| Variable | Symbol / field | Role |
| --- | --- | --- |
| Activation | `activation` (A) | transient disturbance/activity field |
| Memory | `memory` (M) | persistent field modified by qualified activation |
| Transport | `transport` | last incoming transport magnitude |
| Field depth | `fieldDepth` (D) | accumulated structural/depth field |
| Baseline | `baseline` (B) | slow regional baseline |
| External input | `externalInput` | last external impulse |
| Structural resistance | `structuralResistance` (S) | resistance to external input, centered at 0.5 |
| Memory timer | `memoryTimerSeconds` | activation-above-threshold dwell timer |
| Stability timer | `stabilityTimerSeconds` | stable-state dwell timer |
| Burst EWMA | `burstEwma` | exponential moving average of impulse |
| Activation exposure | `activationExposure` | slow activation ledger |
| Flow exposure | `flowExposure` | slow throughput ledger |
| Extent ledger | `extentE` | bounded monotone spatial-extent accumulator |

Initial defaults are zero except `structuralResistance = 0.5`.

## Synchronous integration

`Grid.integrate(impulse_fn, extent_fn)` snapshots all states, computes stencil,
transport, regional baseline, gates and derivatives from the frozen snapshot,
then writes staged states. `ProductionEpochScheduler` divisor is 1, so the step
is synchronous. Time step is `INTEGRATION_DT_SECONDS = 0.25` seconds.

### Parameter groups (JParams defaults)

Transport/activation: `v2TransportGain=0.08`, `v2MemoryInfluence=2.0`,
`v2MemoryEffectK=0.1`, `v3DepthTransportGain=0.20`, `v3DistanceDecay=1.0`,
`v3FieldDepthRadius=0.0`, `v3FieldDepthEffectK=0.1`,
`v3DepthGradientGain=0.12`.

Memory: `memoryFormationGain=0.02`, `memoryMaximum=2.0`,
`memoryFormationThreshold=0.012`, `memoryDiffusionGain=0.002`,
`memoryDepthRetentionGain=0.8`, `memoryDecayRate=0.0002`,
`memoryQualificationSeconds=10.0`, `memoryFormationRampSeconds=5.0`.

Depth: `depthMaximum=2.0`, `depthCapacityFromMemory=1.0`,
`depthErosionGain=0.03`, `v3FieldDepthDecay=0.00002`,
`v3FieldDepthDiffusionGain=0.0002`, `depthSelfDamping=0.0001`.

Structural resistance: `sResistanceRho=0.60`, `sNeutral=0.5`,
`sBuildGain=0.0015`, `sImpulseGain=12.0`, `sImpulseThreshold=0.060`,
`sBurstGain=1.5`, `sBurstRateThreshold=0.04`,
`sBurstEwmaTauSeconds=5.0`, `sStabilityQualificationSeconds=120.0`,
`sStabilityRampSeconds=180.0`, stable activation/memory/depth bounds.

Baseline/ledgers: local drive gains, regional pull `0.002`, baseline
relaxation `0.0005`, baseline self-damping `0.01`, region radius 1, exposure
time constants 30 s/20 s, depth ledger gains, `extentK=10000.0`, and related
weights. Exact values are in `java_faithful_substrate.JParams`; the package
never overrides them for reference profiles.

## Derivative structure

For each cell, with 4-neighbour stencil (`activation/memory/depth/baseline`
gradients, Laplacians, curvatures) and incoming transport:

1. **Transport.** Pairwise conductance combines neighbor and local stimulation,
   distance decay, depth gradient, and symmetric state modifier; flux is
   accumulated and modulated by `v2TransportGain`, activation saturation, and
   depth modulation. Absolute throughput is computed similarly with absolute
   fluxes.
2. **Context gates (`Ctx`).** Memory formation gate uses the ramp gate on
   `memoryTimerSeconds` (qualify 10 s, ramp 5 s). Stability gate uses
   `stabilityTimerSeconds` (qualify 120 s, ramp 180 s). Coherence gate is
   `1/(1+erosion)`. Burst EWMA, exposure ledgers, regional baseline target, and
   extent complete the context.
3. **Activation `dA`.** Susceptibility depends on M, D, B, and aspect; external
   input is attenuated by structural resistance; response gain multiplies input
   plus transport/diffusion; dissipation is linear/quadratic in A with M- and
   D-dependent coefficients.
4. **Memory `dM`.** Formation is activation-drive (above 0.012), normalized and
   depth-retention modulated, multiplied by peak/coherence gates and saturation
   `(1-M/2)`. Forgetting uses depth-dependent decay rate, activity factor, and
   shape factor. Anti-diffusion and diffusion terms complete `dM`.
5. **Field depth `dD`.** Ledger contributions from activation exposure, memory,
   flow, aspect, extent, organization, and baseline drive growth, limited by a
   dynamic capacity `2 + M/(1+M)` and growth factor, minus erosion/decay and
   plus depth diffusion.
6. **Baseline `dB`.** Local drive from A, M, D plus regional pull from Moore
   neighborhood and slow relaxation/damping.
7. **Structural resistance `dS`.** Organization build gated by stability and
   coherence, recentering toward 0.5, minus impulse-excess and burst-rate losses.

After each update all fields are clamped to production bounds (`A,M,D,B` in
`[0, v2ClampMax=4]`; `S` in `[0,1]`), and transport/external input are stored.

## Environment dynamics (not UTD substrate equations)

`FaithfulMARLEnv` / `MATwoAgentEnv` define the task harness:

- Grid actions: `0 HARVEST`, `1 REST`, `2 MOVE_N`, `3 MOVE_S`, `4 MOVE_E`,
  `5 MOVE_W`. Simultaneous moves into the same cell are cancelled (agents stay).
- Harvest yields `min(harvest_yield, resource[y,x])` (default yield `0.1`),
  adds impulse `0.12` and extent `1.0` at the cell.
- Resource regeneration: `min(initial_resource,
  resource + resource_regen_rate * 1/(1+A+D))` in base/reference mode
  (`initial_resource=100`, `resource_regen_rate=0.02`).
- Reward per agent:
  `R = 1.0*yield + (-0.5)*max(0, ΔD_step) + 0.01
      + 0.3*M*[A<0.01 and M>0.1]`.
- Observation: 32-D float32 = self block + north/south/west/east blocks, each
  `[A,M,D,B,S,resource_norm]`, plus normalized `(x,y)`.
- Coupling (`succession_fertility`) is an optional harness extension, default
  off. Reference profiles explicitly pass `coupling=false`.
