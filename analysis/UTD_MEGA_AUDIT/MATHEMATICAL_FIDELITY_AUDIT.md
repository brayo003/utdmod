# Mathematical Fidelity Audit

## Authority and method

Compared current source (`FieldDerivative`, `SubstrateState`, `SubstrateTransport`, `RegionalBaseline`, `ParameterSet`, `SpatialStencil`) with the repository’s code-derived equation report `docs/architecture_audit/EQUATIONS.md`, memory source audit `docs/SUBSTRATE_AUDIT.md`, and reference fidelity matrix `simulation_lab/reference/EQUATION_FIDELITY_MATRIX.md`. No coefficients were changed and no tests or simulations were run. “Exact” below means source-level correspondence, not physical correctness.

## State and integration

`ChunkTensionData.integrateAllSubstrateStates` uses tick-start snapshots and applies next states after derivative calculation (documented in `docs/architecture_audit/02_LOCAL_FIELD.md`; production method at `src/main/java/com/utdmod/tension/ChunkTensionData.java:511`). `SubstrateState.applyUnifiedFieldStep` uses explicit forward Euler: `x_next = clamp(x + dx, bounds)`. `FieldDerivative.computeUnified` returns derivatives of A/M/D/B/S. The operational step is 0.25 seconds (`ParameterSet.INTEGRATION_DT_SECONDS`, as recorded in fidelity matrix). Per variable clamping makes finite values bounded but does not prove positivity/stability of the uncapped discretized system.

| Variable/operator | Current source correspondence | Numerical choice / limitation |
|---|---|---|
| A | Effective external input is `external*(1-rho*S)`; susceptibility from normalized M/D/B and aspect exposure; response gain, transport + 0.35 activation Laplacian, linear/quadratic dissipation | Euler; clamp `[0,v2ClampMax]`; no physical unit derivation |
| M | Formation helper; sustained timer gate; logistic ceiling; activation peak factor; shaped forgetting; anti-diffusion plus diffusion; endogenous source added | `docs/SUBSTRATE_AUDIT.md` describes older memory details; current source includes `ctx.memoryFormationGate` and `decayShapeFactor` explicitly. See discrepancy register |
| D | Filtered activation/flow, memory, aspect, organization and regional baseline ledger; capacity factor; linear/self/organization-sensitive erosion; Laplacian; endogenous source | Euler with clamp `[0,v2ClampMax]`; low-order explicit scheme; no general CFL/stability proof found |
| B | Weighted saturating local A/M/D drive + regional pull + relaxation/self damping | Current source does not include the resting recovery term shown in current-facing `EQUATIONS.md` §3.4; see discrepancy |
| S | Organization `min(M/(1+M),D/(1+D))`; gated formation; neutral recentering; quadratic impulse/burst loss | External impulse attenuation only; transport unaffected; bounded `[0,1]` |
| A/M/D transport | `SubstrateTransport.computeIncoming`, `SpatialStencil` and derived radius | Distance/state/memory modifiers, incomplete-neighbour semantics and loaded-state filtering affect conservation; A transport is generally not conservative under modifiers |
| Ecological transport | `SpatialEcologyTransport` pairwise litter exchange and propagule pressure | AWE-4 evidence reports pairwise conservation for litter; separate from substrate transport |
| Dormant evolution | `DormantEvolution.plan/step` bounded catch-up in slices | AWE-6/AWE-7 report a 120 s cap and 0.5 s slices/240 max per invocation; deferred remainder requires repeated calls and is not whole-gap one-shot equivalence |

## Correspondence status

`simulation_lab/reference/EQUATION_FIDELITY_MATRIX.md` claims production arithmetic methods are called directly or parity-tested in the reference harness for the five derivatives, Euler update, transport functions and regional baseline formula. The same matrix marks orchestration partial where synthetic grids replace loaded worlds; path mutations and world effects are class D / not verified. This is the appropriate qualification: direct arithmetic reuse can show code fidelity without proving runtime orchestration or physical validity.

## Units and coefficients

Current substrate states and event magnitudes are normalized/dimensionless by code conventions. No coherent physical dimensional system or unit derivation for coefficients was found in the inspected current equation sources. Parameter defaults and many gameplay magnitudes are tuned software constants. They should be labeled as implementation defaults, not theoretically derived constants. `AspectType.defaultDecayRate` is present, but its being declared does not prove each inactive aspect is operational.

See `MATHEMATICAL_DISCREPANCY_REGISTER.md` for concrete document/source conflicts and unsupported claims.
