# Substrate Dynamics Audit

## State and update

Current production state is `SubstrateState` with A/M/D/B/S and derived fields (transport, readiness, capacity, peak activation, convergence, timers/exposures). `FieldDerivative.computeUnified` computes five coupled derivatives. `ChunkTensionData.integrateAllSubstrateStates` applies them using a snapshot/gather/apply pass every five server ticks through `TensionServerTick.tickSubstrate`.

| Process | What code does | Initiation / sustain / relaxation |
|---|---|---|
| Activation | Input susceptibility × external input, transport and spatial term, minus state-dependent linear/quadratic dissipation; S attenuates external input | Initiated by event or endogenous/transport-derived routes; decreases by dissipation; possible zero-input transport from neighbours |
| Memory | Thresholded formation gated by sustained A timer, logistic ceiling, peak-strength modifier, M-dependent forgetting, spatial anti-diffusion/diffusion, endogenous M | Sustained context qualifies formation; forgotten over time; depth retards decay; clamps at state limit |
| Depth | Ledger of filtered A, M, flow, aspects, organization, regional baseline; capacity factor; damping/erosion/diffusion; endogenous D | Sustained exposure/organization supports it; erosion and damping reduce it; memory adjusts effective capacity |
| Baseline | Local normalized A/M/D drive, slow regional pull, relaxation and self-damping | Persistent neighbourhood state moves target; local state relaxes when inputs cease |
| Structural resistance | Organisation-gated formation, neutral recentering, impulse/burst quadratic damage | Needs stable, coherent activity and M/D organization; attenuates external input, not transport |
| Spatial transport | Neighbour stencil/transport computed from snapshots, modified by state/distance | Regions interact when candidates/neighbours are represented; loaded/persisted boundary semantics need caller-specific interpretation |
| Endogenous ecology | Bounded provider supplies M/D contribution; no direct A/B/S term by explicit contract | Environmental disequilibrium and ecological state feed substrate via provider; stable equilibrium controls are in AWE-3 evidence |
| Dormancy | Bounded `DormantEvolution` slices advance local environment with deferred timestamp remainder | Time is not consumed in one unbounded step; caller must revisit deferred work |

## Zero-input condition

There are distinct meanings of “zero input.” A blank substrate with no external input can still see regional/environmental or neighbour contributions depending on installed providers and context. AWE-1 stationary control tests an environmental initialization case; `ZeroInputBaselineTest` and AWE-3 controls address substrate cases. Neither proves a universal physical vacuum invariant. Exact conditions must name external input, aspect exposure, endogenous provider, neighbours, gates and initial states.

## Preservation and limits

Persistence stores substrate state and history fields through `ChunkTensionData` NBT and separate regional/local ecology records. AWE-6/AWE-7 reports include save/reload and dormant accounting. The reference fidelity matrix qualifies real world save I/O and runtime event hooks as partial/unverified. No live persistence or unloaded-chunk behaviour was performed in this audit.

The equations are explicit Euler with clipping and nonlinear terms. Bounded clamps prevent numerical escape of state but are not a proof of stable equilibria or conservation. Transport modifiers and missing-neighbour rules mean general substrate mass conservation is not established. The ecological litter exchange has separate pairwise conservation evidence.
