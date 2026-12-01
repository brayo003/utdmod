# Equation and Formulation Catalogue

## Scope and notation policy

This catalogue records formulations, not endorsements. The equation identifier (`F-xx`) is assigned for this audit only. `EQUATIONS.md` says its formulas are extracted from code, while several archived documents are explicitly pre-refactor. HIA and multi-aspect documents mark their equations as research contract/probe/proposal. Exact expressions below are transcribed compactly; source section/line is the reproduction location.

| ID | Source and location | Equation / formulation as written or defined | Variables, parameters, assumptions, provenance |
|---|---|---|---|
| F-01 | `docs/archive/EXTRACTED_EQUATIONS.md:15-39` | `g[n+1]=clamp(g[n]+Δg,0,Tmax)`; `Δg=-Λg*g+Αg*g²+I_inflow+I_ritual` | Historical global scalar G; Λg=.0032, Αg=.002, Tmax=5.0 in that snapshot. Source-extracted, not current substrate. |
| F-02 | Same `:73-126` | `L[i,j,n+1]=L+ΔLdiff+ΔLnonlin+ΔLsat+ΔLfb+ΔLdecay+ΔLstorm`; diffusion uses 4-neighbor Laplacian, nonlinear `αL L²`, saturation `-βL³`, global feedback `Γg` | Historical scalar local-tension model. Assumptions and coefficients belong to old implementation; archive warns it was replaced. |
| F-03 | `docs/archive/PHASE_1_EXTRACTED_EQUATIONS.md:12-58` | `T(t+1)=T(t)(1-λdecay)+M+C+D+R+Sstorm`; `D=αdiff Σ4(Tneighbor-T)` | Historical local scalar equation. λ=.00075; αdiff=.045. Same document also contains different diffusion treatment in extracted-equations versions; requires chronology reconciliation. |
| F-04 | `docs/archive/PHASE_1_EXTRACTED_EQUATIONS.md:135-201` | Regional state `max{T_i}`; regional average `1/64 ΣT`; state from thresholds; regional feedback to local | Derived/threshold model statements; assumed 8×8 region, stage-era implementation. Not a general UTD theorem. |
| F-05 | `docs/archive/PHASE_1_EXTRACTED_EQUATIONS.md:204-297` | `G[n+1]=G[n]+(-λgG+αgG²+I)`; hysteretic storm and amplification rules | Historical global dynamics and state-machine equations; not current per `EQUATIONS.md:204-223`. |
| F-06 | `docs/archive/SPATIAL_FIELD_ANALYSIS.md:72-99, 499-532` | Discrete von-Neumann Laplacian/diffusion; summary PDE `∂T/∂t=-λlocal*T+M+C+αdiff∇²T+...` | Analytical continuum-style interpretation of older scalar code. Lattice, boundary assumptions in document; not proven to describe current five-field code. |
| F-07 | `docs/archive/DYNAMICS_AND_STABILITY.md:27-52,104-195` | No-input equilibrium: `λT=αdiff∇²T`; Fourier perturbation decay `σ=λ+αdiff(k²+l²)>0`; Lyapunov `E=ΣT²/2` | Claimed analysis of historical scalar model; assumes sign convention and boundary conditions (Neumann) stated there. Its diffusion term/sign and numerical coefficients require checking against the actual discrete update; conclusions cannot be transferred to current equations. |
| F-08 | `docs/architecture_audit/EQUATIONS.md:35-49` | `T(x)=[wA A/(1+A)+wM M/(1+M)+wD D/(1+D)]/(wA+wM+wD)` | Derived observation, weights `.40,.25,.20`; dimensionless and below one when nonnegative; B and S excluded. Code-derived definition. |
| F-09 | `EQUATIONS.md:62-81` | `ΔA=Rg*Eeff+0.75*(Tin+0.35∇²A)-diss(A,M,D)`; susceptibility, Eeff, response and dissipation defined at `:68-81` | Source-extracted current-facing equation. Dimensionless state/input conventions, no physical units; current FieldDerivative adds S attenuation/aspect terms in source snapshot. |
| F-10 | `EQUATIONS.md:86-106` | `ΔM=sat+forgetting+anti-diffusion+diffusion`; formation threshold and D modulation; saturation `(1-M/Mmax)*formation*(.30+.70*peak_strength)`; forgetting `-.4*rM(D)*M*(2+3*(1-min(1,A)))` | Document formula omits current sustained context gate and M-shaped decay factor present in source. Keep both statements as competing versions. |
| F-11 | `FieldDerivative.java:158-185` | Actual current source: `formation=computeMemoryFormation(A,B,D,p)*(.30+.70*activationPeakStrength)*ctx.memoryFormationGate`; `saturation=(1-M/max(ε,Mmax))*formation`; forgetting also multiplies `.3+.7*(1-(M/max(ε,Mmax))²)`; `dM=saturation+forgetting+antiDiffusion+diffusionM+gM` | Production-code equation, explicit step derivative; gate/context and clamps matter. This is implementation evidence, not derivation. |
| F-12 | `EQUATIONS.md:110-126` | `ΔD=couplingD+growthD*aD*gD*f_cap-decayD+diffusionD`; `Dmax_eff=Dmax+δD*mD`; `f_cap=max(0,1-D/Dmax_eff)`; coupling terms at `:123` | Equation document version. B2 later specifies ledger from filtered A, M, absolute flow, organization and baseline; document/source must be version-aligned. |
| F-13 | `docs/implementation/FIELD_CONTRACT_STAGE_B2_REPORT.md:10-21` | `L_D` ledger from filtered A, M, absolute flow, organization×A, baseline; positive-growth-only capacity; `E_A`, `E_flow` low-pass histories | Implementation contract claim, units are rates per integration step; report says structural defaults and requires gameplay/replay calibration (`:30-32`). |
| F-14 | `EQUATIONS.md:130-134` | `ΔB=.05*A/(1+A)+.02*M/(1+M)+.01*D/(1+D)-.03B-λB*B+rB(1-B)` | Source-facing document formula. Current B3 source/report instead uses weighted local drive, regional pull `(Bregion-B)*rate`, and relaxation/self damping; conflict is unresolved here. |
| F-15 | `FIELD_CONTRACT_STAGE_B3_REPORT.md:12-25` | `B_local` saturating local A/M/D drive + self-damping; `B_region` Moore mean of persistent M/D/fragility; no A, unloaded omitted; regional pull and D regional-baseline term | Later implementation contract. B3 report declares resting recovery removed; not an independent foundational derivation. |
| F-16 | `EQUATIONS.md:142-177` | `organization=min(M/(1+M),D/(1+D))`; S formation with stability/coherence gates and `(1-S)`; recenter to neutral; quadratic impulse/burst damage; S attenuates input | Formalized operational equation; parameterized, dimensionless. HIA expands behavioral contract; source and report versions differ. |
| F-17 | `EQUATIONS.md:186-200` | `Tin=gT*(1-A/(1+A))*(1+gDT*φD)*Σ_n exp(-d/ℓ)*f_n*κ_n*A_n/(1+A_n)` | Current documented incoming transport. It is destination-side stimulation, not necessarily conservative. B3 separates pairwise net flux from local modifiers. |
| F-18 | `EQUATIONS.md:209-223` | `Gmean=Σ_C T/|C|`, `Gmax=max_C T`, `σG²=Σ_C T²/|C|-Gmean²` | Derived aggregate over loaded chunks with substrate. No separate ODE in current docs. |
| F-19 | `EQUATIONS.md:291-299` | `M_r,t+1=M_r,t+.005(P_r-M_r)`; `P_r=meanTension*sqrt(chunkCount)*densityBonus` | Region maturity smoothing; operational aggregation, not physical field. |
| F-20 | HIA contract v1 `:39-40` | `deep_history=clamp(D/D_REFERENCE,0,1)` | Proposed semantic normalization; D_REFERENCE must be versioned/calibrated, not a law or current production claim. |
| F-21 | HIA contract v1 `:61-106` | Proposed `Eeff=E(1-γS)`; D ledger `L_D=kA f(EA)+kM f(M)+kF f(Eabs_flow)+kU f(aspect_exposure)+korg organization*f(A)+kB B_region*f(A,M)`; channel-dependent coupling policies | Research contract. Terms/coefficient values are proposal-level, and not necessarily the production equation. |
| F-22 | `demo/sinele/UTD_Multi_Aspect_Substrate_Extension.md:113-159` | Conceptual scalar `∂U/∂t=F(U,∇U,…)+S(x,t)`; proposed vector `U=[Uindustrial,Uthermal,Uarcane,Uentropic,Ubiological,Uhydrological,…]` | Explicitly illustrative/proposed; document warns not physical energy units and that channels need chosen semantics/ranges. |
| F-23 | `demo/hia/UTD_HYBRID_RICH_FIELD_PROBE_V9_RESULTS.md:20-60` and bundled Python/CSV | Probe trajectories for scenarios, parameter sweeps, stated gates | Numerical candidate model/probe; reproducibility depends on probe code and supplied data; not derivation or production equation. |
| F-24 | `docs/implementation/FIELD_CONTRACT_STAGE_C_REPORT.md:10-26` | Six provisional aspects; per-channel intensity/inputAccum/exposure; sparse A/D/B-region coupling; zero-exposure compatibility | Implementation design/report, asserts tests; scope explicitly says `modalEnabled` defaults false and live validation absent (`:1-5,35-40`). |

## Coefficients, units, and conditions

Across the identified equations, numeric constants are typically source defaults or candidate parameters. The newer implementation reports explicitly call some gains “structural defaults,” not calibrated constants. Historical scalar documents include per-tick values and inferred half-lives; HIA probe expresses seconds/hours; Stage E itself flags a Java Euler-step versus seconds mismatch. A coherent dimensional scheme tying all state coordinates, event inputs, spatial distances, rates, and elapsed wall/game time was **not found**.

Initial/boundary conditions appear locally in individual analyses: all-zero states, a clean impulse, 3×3 or 4-neighbor grids, Neumann boundaries, loaded-neighbor omission, or synthetic graph fixtures. There is no single corpus-wide boundary/initial-condition specification.

## Conflict index (not resolved in WP1)

- Historical scalar L/G system vs current five-coordinate substrate.
- Historical diffusion and local update formulas are not consistent across extracted equation documents.
- Current `EQUATIONS.md` memory equation vs source context gate/decay shape.
- Current `EQUATIONS.md` B equation vs B3 local/regional contract and current implementation.
- AWE/HIA D ranges and timescales differ by model revision.
- Aspect channel set changes from earlier two-channel source snapshot to six provisional channels; multi-aspect proposal list is open-ended.
- Stability claims in archive assume a scalar model and cannot establish stability of later coupled A/M/D/B/S plus modal/endogenous system.
