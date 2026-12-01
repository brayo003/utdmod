# Hybrid Rich-Field Probe v9 — Results and Interpretation

**Status:** Research probe passed its scripted checks. This is not production Java validation and is not final gameplay calibration.

## Why v9 exists

The simple v3-v7 graph probes established desired behaviours, but they were not intended to replace the richer UTD spatial engine. v9 is a hybrid reference model: it retains finite-difference stencils, gradients, Laplacians, curvature, neighborhood organization, erosion, diffusion and state-dependent feedback while making temporal history and aspect persistence explicit.

The production `utdmod.zip` remains unchanged.

## Important corrections introduced in v9

1. **Depth rates were reduced** after v8 produced too much Depth from repeated low-intensity mining/corridor throughput: v8 reached about `D=0.80` after 3h of sparse mining and `D=0.85` at a corridor center with no direct events. Those values were too aggressive for the intended slow ledger.
2. **Depth remains capable of exceeding 1.** The hybrid probe has `D_HARD_MAX=5` and a memory-dependent capacity around 2–5; it is not clamped to 1. The moving capacity affects additional growth, but does not directly clamp existing D down to the capacity.
3. **Structural Resistance now applies both impulse loss and smoothed burst-rate loss.** The earlier v8 implementation calculated an impulse-loss term but did not apply it in the S update. This was a real implementation bug discovered during review.
4. **S has a neutral equilibrium of 0.5.** Passive recentering can return damaged S towards 0.5 without current A. Building S above 0.5 still requires current, sustained, low-burst activity plus mature M/D and a gradual qualification gate. M/D alone after an old burst do not build S above neutral.
5. **Spatial coherence modulates resistance formation smoothly.** It no longer hard-resets the stability timer solely because local disorder crosses a single threshold.
6. **The Memory qualification threshold was lowered from 0.19 to 0.15** after the previous value sat at the steady Activation level for one sustained-drive scenario and prevented Memory from qualifying. This is a calibration correction, not a universal constant.

## v9 check results

All 10 scripted checks passed:

| Check | Result | Observed value / meaning |
|---|---|---|
| Single event has negligible long-term history | PASS | After 1h, `A≈0`, `M=0`, `D≈0.000135` |
| Sparse mining does not qualify Memory but builds Depth | PASS | 0.5 events/s for 3h: `M≈0.0011`, `D≈0.129` |
| Corridor contributes to Depth without center events | PASS | After 3h, center `D≈0.150`; edge-source node `D≈0.163` |
| Sustained activity forms Memory | PASS | 10m continuous industrial drive: `M≈0.706`, `A≈0.293` |
| M/D without current A do not form elevated S | PASS | Starting S=0.30, after 1h without A it recovers to `≈0.331`, still below neutral 0.5 |
| Sharp burst damages S more than distributed small pulses | PASS | Single sharp impulse proxy: S `0.500 -> 0.486`; eight small pulses stayed at `0.500` under this comparison |
| Stable activity can form resistance | PASS | 3h plateau: `S≈0.701`, `M≈1.105`, `D≈0.202`, `A≈0.256` |
| Equal aspect sums remain distinguishable | PASS | Both sums `0.65`; industrial-dominant and arcane-dominant vectors remain distinct |
| Pairwise raw transport is conservative | PASS | Net flux sum error `0.0` in tested stencil graph |
| Six channels exist and remain bounded | PASS | Industrial, thermal, arcane, entropic, biological, hydrological |

## Extended sparse-mining run

An additional run applied one mining event every 2 seconds (0.5 events/s) across a connected 3×3 probe grid:
- after 3h: center `D≈0.129`;
- after 6h: center `D≈0.233`;
- after 12h: center `D≈0.413`.

This demonstrates gradual accumulation at that chosen event rate. It does **not** establish a universal time-to-Depth value. The probe did not reach `D=0.83` in the 12h run, and a longer time-to-threshold estimate should not be treated as verified from linear extrapolation because saturation, transport and feedback are nonlinear.

## A critical observed failure mode retained as a warning

In a 30-minute mixed industrial/fire-magic high-rate scenario, S reached `0.0`. This is consistent with the intended ability for sustained burstiness to compromise resistance, but it also reveals a balance risk: the current burst-rate loss can fully exhaust S rapidly. That might be desirable for a catastrophic site, or it might make normal mixed gameplay too punitive. It requires parameter sweeps across event rate, burst shape and recovery interval before production adoption.

The v9 `S` sweep currently varies burst gain and impulse threshold over a synthetic 120-second sequence. It is a sensitivity test, not an empirically grounded calibration. Its results should be inspected alongside the CSV.

## What these tests establish

They establish that this specific research implementation can express the targeted qualitative behaviours under the tested scenarios. They do not establish:
- that the parameter values are balanced for Minecraft;
- that the Java production equations match the probe;
- that unloaded-chunk behavior, persistence, multiplayer timing or server performance are correct;
- that six aspects are the final taxonomy;
- that the model is a validated physical theory.

## Recommended decision

Use v9 as a **behavioural specification and test oracle**, not as a replacement for the production spatial engine. Implement the field contract in Java while retaining and calibrating the existing stencil, curvature, organization, erosion and transport mechanisms. For each old term, add an ablation or invariant test that demonstrates which local pattern it contributes and whether it violates the v9 behavioural contract.
