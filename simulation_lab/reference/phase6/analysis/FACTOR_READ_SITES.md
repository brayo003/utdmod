# FACTOR READ SITES — production parameter reachability

**Purpose.** Phase 5 F14 cited a `FACTOR_READ_SITES.md` that did not exist in the Phase 5 tree
(F14 finding 5, documentation defect). Phase 6 fulfils that citation here without editing any
Phase 5 artifact. This table records, for each disputed/legacy parameter, whether a production
computation actually reads it.

Method: whole-tree source scan of `src/main/java/com/utdmod` excluding `ParameterSet.java` itself
(declaration, default, copy and config assignment live in that file and are not read sites).
"Read site" means the value participates in a computation, not merely being exported or hashed.

---

## 1. Active read sites (parameters that change dynamics)

| Parameter | Read site(s) | Role |
|---|---|---|
| `memoryFormationGain` | `tension/FieldDerivative.java:117` (anti-diffusion coefficient), `:242` (memory saturation term) | Memory formation rate |
| `memoryDecayRate` | `tension/FieldDerivative.java:247` (via `computeMemoryDecayRate`) | Memory retention/forgetting |
| `v3FieldDepthDecay` | `tension/FieldDerivative.java:156` | Depth self-decay |
| `v3FieldDepthRadius` | `tension/SubstrateTransport.java:81,102,104,163,184,237` | Transport search radius |
| `v3FieldDepthEffectK` | `tension/SubstrateTransport.java:102,104,226,231,237` | Radius saturation |
| `v3DistanceDecay` | `tension/SubstrateTransport.java:118–119,191–192`; `tension/SubstrateState.java:343–344` | Distance weighting |
| `v2ClampMax` | `tension/SubstrateState.java:233–235` | Post-integration state clamp (A, M, D) |
| `readinessMemoryScale` | `tension/SubstrateState.java:353`; `tension/SubstrateObservationModel.java:39` | Readiness memory scaling |
| `depthErosionGain` | `tension/FieldDerivative.java:158` | Erosion of existing depth |
| `depthMaximum` | `tension/FieldDerivative.java:134` (dynamic capacity base), plus clamp ordering in `SubstrateState` | Depth capacity base, not a hard ceiling |

## 2. Inert / compatibility-only parameters

| Parameter | Config key | Observed references | Why it is inert | Disposition |
|---|---|---|---|---|
| `v2ActivationDecay` | `substrateActivationDecay` | Only declaration, default (`0.45`), copy, `applyConfigOverrides` | Activation dissipation is a literal expression in `FieldDerivative.computeUnified` (`(0.015 + 0.025·M̂ + 0.020·D̂)·A + 0.04·A²`); no parameterised decay term exists | Retained for config/binary compatibility; documented as unsupported. Not wired — doing so would change the verified field core |
| `v2MemoryGain` | `substrateMemoryGain` (legacy target) | Only ParameterSet internals + `configuration` export | Live Memory equation reads `memoryFormationGain` | Retained; the same config key now additionally maps to `memoryFormationGain` (P1-2) |
| `v2MemoryDecay` | `substrateMemoryDecay` (legacy target) | Only ParameterSet internals | Live Memory equation reads `memoryDecayRate` | Retained; the same config key now additionally maps to `memoryDecayRate` (P1-2) |
| `v3FieldDepthGain` | `substrateFieldDepthGain` | Only ParameterSet internals | Depth growth is an explicit additive ledger (`depthLedger*Gain`) multiplied by `growthFactor` | Retained; documented unsupported |
| `readinessFieldScale` | `substrateFieldDepthReadinessScale` | Only ParameterSet internals | `computeReadiness()` depends on Memory only | Retained; documented unsupported |
| `depthGrowthGain` | none (not a config surface) | `ExperimentLogger` config export only | Growth is ledger-driven; the field is not read by any equation | Retained; exported value is misleading and is flagged here |

## 3. Contract consequence

`ParameterSet.applyConfigOverrides` was changed for P1-2 to map the two documented Memory keys to
the live fields. The inert assignments are kept and commented. Because the production defaults
(`0.02`, `0.0002`) already equal the config defaults, the effective parameter hash at defaults is
unchanged (`19c3e762…`), and all parity fixtures remain green.

## 4. What this table does **not** claim

- It does not claim the inert parameters are harmless in every possible configuration; it claims
  no production computation reads them in this revision.
- It does not authorise deleting them. Removal is a config-migration decision (P2-1).
- It does not replace runtime evidence. A key may be read yet still be unreachable in live play;
  that is the separate P2-2/P2-6 question.
