# WP5 — Structural-Resistance (S) Channel Independence

**Question:** does the ecological S channel add an independent contribution, or is it redundant
with the M/D forcing?
**Method:** four variants at low, developing and high ecological structure. All variants use the
same initial state and 4,000-step external pulse schedule; only the source and the S-gain flag
differ. No coefficient was changed and the channel is **not** enabled by default.

## 1. Variants

| Variant | GM | GD | GS | `substrateEcologicalStructuralResistanceEnabled` | Purpose |
|---|---|---|---|---|---|
| **A — original** | 0 | 0 | 0 | false | uncoupled baseline |
| **B — ecological enabled** | full | full | full | true | full AWE-3 including S |
| **C — ecological without M/D organisation forcing** | 0 | 0 | full | true | S path alone |
| **D — matched total forcing** | redistributed | redistributed | 0 | false | same total forcing routed through M/D only |

Variant D is built by scaling GM and GD by `target/(GM+GD)` where `target = GM+GD+GS`, so the
requested total is preserved. `EndogenousSource` clamps each component to `[0,1]`; at high structure
the requested total (2.62325) exceeds the two-channel capacity (2.0), so D saturates. This is
recorded and handled in the classification rather than hidden.

## 2. Results

Source: `evidence/wp5_structural_independence.csv`. Absolute finals:

| Scenario | Variant | final S | final M | final D | final T |
|---|---|---:|---:|---:|---:|
| low | A | 0.500000 | 0.100038 | 0.182595 | 0.063077 |
| low | B | 0.517185 | 0.125649 | 0.190169 | 0.070426 |
| low | C | 0.517185 | 0.100024 | 0.182584 | 0.063072 |
| low | D | 0.500000 | 0.139644 | 0.194315 | 0.074321 |
| developing | A | 0.500000 | 0.100038 | 0.182595 | 0.063077 |
| developing | B | 0.639131 | 0.387501 | 0.251419 | 0.129413 |
| developing | C | 0.639131 | 0.099906 | 0.182493 | 0.063028 |
| developing | D | 0.500000 | 0.514910 | 0.282707 | 0.151828 |
| high | A | 0.500000 | 0.100038 | 0.182595 | 0.063077 |
| high | B | 0.745469 | 0.680065 | 0.314143 | 0.175301 |
| high | C | 0.745469 | 0.099765 | 0.182385 | 0.062975 |
| high | D | 0.500000 | 0.749962 | 0.329682 | 0.184386 |

Deltas versus A:

| Scenario | Variant | ΔS | ΔM | ΔD | ΔT |
|---|---|---:|---:|---:|---:|
| low | B | +0.017185 | +0.025611 | +0.007573 | +0.007349 |
| low | C | +0.017185 | −0.000014 | −0.000011 | −0.000005 |
| low | D | 0 | +0.039606 | +0.011719 | +0.011244 |
| developing | B | +0.139131 | +0.287463 | +0.068824 | +0.066336 |
| developing | C | +0.139131 | −0.000132 | −0.000102 | −0.000049 |
| developing | D | 0 | +0.414872 | +0.100111 | +0.088750 |
| high | B | +0.245469 | +0.580027 | +0.131548 | +0.112224 |
| high | C | +0.245469 | −0.000273 | −0.000211 | −0.000102 |
| high | D | 0 | +0.649923 | +0.147086 | +0.121308 |

Forcing totals:

| Scenario | Requested total | D applied total | D saturated? |
|---|---:|---:|---|
| low | 0.125875 | 0.125875 | no |
| developing | 1.250375 | 1.250375 | no |
| high | 2.623250 | 2.000000 | **yes** |

## 3. Classifications

Exact numerical difference is used (`> 1e-12`), not a gameplay-significance threshold.

| Scenario | B classification | C result | D result |
|---|---|---|---|
| low | **INDEPENDENT_CONTRIBUTION_SUPPORTED** | `S_CHANNEL_ALONE_EFFECT_PRESENT` | `TOTAL_FORCING_PATH_DIFFERS` |
| developing | **INDEPENDENT_CONTRIBUTION_SUPPORTED** | `S_CHANNEL_ALONE_EFFECT_PRESENT` | `TOTAL_FORCING_PATH_DIFFERS` |
| high | **INSUFFICIENT_EVIDENCE** | `S_CHANNEL_ALONE_EFFECT_PRESENT` | `TOTAL_FORCING_PATH_DIFFERS` |

### Why low/developing are INDEPENDENT_CONTRIBUTION_SUPPORTED

- B differs from A in S, M, D and T.
- B differs from D (the matched-total control) in every outcome. In low: B S=0.5172 vs D S=0.5000;
  B M=0.1256 vs D M=0.1396; B T=0.0704 vs D T=0.0743. In developing the gap is much larger
  (ΔS 0.1391, ΔT 0.0663).
- Routing the same requested total through S is therefore **not** equivalent to routing it through
  M/D. The S path has an independent effect, and it is the only variant that raises S at all.

### Why high is INSUFFICIENT_EVIDENCE

At high structure the requested forcing (2.62325) cannot fit in two channels capped at 1.0 each.
D applies only 2.0, so B-vs-D is no longer a matched-total comparison. The observed difference is
partly the S path and partly D's missing forcing; the experiment cannot separate them. Reporting
`INDEPENDENT_CONTRIBUTION_SUPPORTED` here would over-claim, so the verdict is
`INSUFFICIENT_EVIDENCE`.

### What C proves

C isolates the S channel with no GM/GD. It raises S by exactly the same amount as B
(+0.0172 / +0.1391 / +0.2455), and has only a tiny secondary effect on M/D/T
(≈ −1e-5 to −2.7e-4). This is the expected existing feedback: higher S slightly attenuates external
input. It confirms:

- S forcing is functional and reaches the state;
- S is not merely a relabelled copy of M or D;
- S alone does not reproduce B's M/D response, so M/D forcing is also independently necessary.

### What D proves

D matches B's total forcing in low/developing but produces a **different** trajectory. The
difference is therefore attributable to the *path* (S vs M/D), not to total energy. At high, D's
saturation prevents that attribution.

## 4. Important limitation

The S channel is **not enabled by default**. `ParameterSet.substrateEcologicalStructuralResistanceEnabled`
defaults to `false`; this experiment flips it only inside the offline harness. No configuration
default was changed.

## 5. Conclusions

1. **Low and developing:** independent contribution supported. S is not redundant with M/D.
2. **High:** insufficient evidence because the matched-total control saturates; a valid high-structure
   control would need a third forcing channel or a lower total, which would change the model and is
   out of scope.
3. **S alone** has a real but small effect on the substrate; its main effect is on S itself.
4. **S and M/D are both necessary** to reproduce B; neither path alone is equivalent.
5. No coefficient, rate, threshold or default was changed.

## 6. Reproduction

```bash
./gradlew runOfflineVerification
# evidence/wp5_structural_independence.csv
```
