# UTD Multi-Aspect Follow-on Gate v7

## Purpose
Stress-test Structural Resistance (S) sensitivity before treating the research candidate as an implementation specification. This stage compares event-rate regimes, burst thresholds, burst gain, equal-total injected activation, a controlled activation plateau, and recovery.

## Scope and limits
- This imports and exercises the v6 Python research candidate. It does not edit or run production Java/Fabric code.
- Parameter values are hypotheses, not calibrated gameplay values.
- The controlled A plateau is an artificial input used to isolate burst damage from sustained-state effects; it is not an in-game event adapter.
- Equal-total injected activation is a discrete mathematical test of the current thresholded burst-loss rule, not a claim that all Minecraft actions have equivalent physical impact.

## Key sensitivity findings
- At K_S_BURST=0.025, threshold=0.010, 5 mining events/s for 60s: S 0.50000000 → 0.49982362; M=0.03591204; peak A=0.08126524.
- At K_S_BURST=0.25, threshold=0.010, 5 mining events/s for 60s: S 0.50000000 → 0.49770215; M=0.03596002; peak A=0.08144620.
- At K_S_BURST=2.5, threshold=0.010, 5 mining events/s for 60s: S 0.50000000 → 0.47501994; M=0.03646185; peak A=0.08337773.
- At K_S_BURST=25, threshold=0.010, 5 mining events/s for 60s: S 0.50000000 → 0.00000000; M=0.04564300; peak A=0.12497421.
- Equal-total test, threshold=0.005, K=2.5: sharp drop=0.01376362, fragmented drop=0.00048011; sharp-more-damage=True.
- Equal-total test, threshold=0.010, K=2.5: sharp drop=0.01197118, fragmented drop=0.00000000; sharp-more-damage=True.
- Equal-total test, threshold=0.015, K=2.5: sharp drop=0.01030374, fragmented drop=0.00000000; sharp-more-damage=True.

## Recovery
The candidate's recovery term pulls S toward 0.5, not toward 1.0. That is a deliberate consequence of the current equation and a semantic decision that must be made explicitly: is 0.5 a neutral regional baseline, or should Structural Resistance recover toward full resistance?

- 0 h without input: S=0.35000000.
- 1 h without input: S=0.37302786.
- 3 h without input: S=0.40902066.
- 6 h without input: S=0.44481840.
- 12 h without input: S=0.47969994.
- 24 h without input: S=0.49725272.

## Interpretation
1. The current default burst gain (0.025) produces a very small per-event S change. It is unlikely to be meaningfully visible without many events or a higher gain.
2. Raising the gain changes outcomes by orders of magnitude. This makes S tuning a real gameplay decision, not a harmless implementation detail.
3. The thresholded squared loss distinguishes concentrated impulses from small fragments, but it can create a sharp cutoff: if each fragment is below threshold, the model assigns zero burst loss to all of them.
4. The controlled plateau does not trigger impulse damage, but it can build M after the sustained-exposure timer and therefore may indirectly build S. Burst damage and long-term reinforcement are separate mechanisms.
5. Recovery currently targets 0.5. If S is intended as a persistent capacity that can recover toward 1.0, the equation must change before production implementation.

## Gate result
- Bounds: PASS
- Equal-total concentration sensitivity: PASS
- Overall: **DIAGNOSTIC PASS, CALIBRATION NOT PASSED**. The test harness runs and exposes the sensitivity/semantic decisions; no parameter set is endorsed for production.

## Files
- `utd_multi_aspect_structural_resistance_sweep_v7.csv` — 37 scenario rows.
- `utd_multi_aspect_equal_total_impulse_v7.csv` — equal-total impulse comparison.
- `utd_multi_aspect_resistance_recovery_v7.csv` — recovery trajectory.
- `utd_multi_aspect_structural_resistance_sweep_v7.py` — reproducible harness.

## Next gate
Decide the intended S equilibrium (0.5 vs 1.0), replace the hard threshold with a smooth burst response if desired, and test S under realistic mining/combat/magic event streams before touching production Java.
