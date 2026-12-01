# UTD Multi-Aspect Follow-on Gate v5

**Status: PARTIAL PASS — one known design-prototype blocker remains.**

This gate imports and tests `utd_multi_aspect_spatial_probe_v3.py`. It does **not** execute or modify the production Fabric/Java implementation. All parameter values remain research hypotheses, not gameplay-balanced values.

## What v5 tested

| Test | Result | What it establishes |
|---|---|---|
| Low-rate versus sustained input | Pass | Events every 2 s leave `M = 0`; events every 0.2 s for 60 s raise `M` to about 0.0359. The sustained gate distinguishes sparse events from sustained activation under these parameters. |
| Independent modal channels | Pass | With no input, the initialized industrial channel decays, while untouched thermal and arcane channels remain exactly zero. This checks absence of unintended cross-channel leakage in the isolated-node case. |
| Equal aggregate, same subsequent input | Pass | Two vectors both starting at total 0.65 retain different dominant signatures after one hour of identical industrial-machine events: industrial versus arcane. The vector matters; a scalar total is insufficient. |
| Depth persistence | Pass | With no input for 24 hours, `D` changes from 0.2000 to 0.1734, retaining about 86.7%. This supports the intended slow-ledger behaviour in the prototype equation. |
| Graph transport sum | Pass | Pairwise transport sums to numerical zero on line graphs of 10, 100, and 1,000 nodes, and on a four-arm corridor graph. This is a test of the prototype graph-flux function, not production Java transport. |
| Explicit event-jump signal | Concept-only pass | Separating the event increment from the later field derivative produces a signal that can distinguish an abrupt event from a flat plateau. This validates the signal design, not a calibrated damage law. |
| Burst detection in v3 candidate | **Known failure** | The current candidate snapshots `oldA` after applying the event pulse. Its later rise calculation therefore misses the event jump itself. The proposed `S` burst-damage term cannot reliably detect the very injection jump it is intended to detect. |

## Key numerical observations

- **Sparse activity:** event period 2.0 s for 60 s → final `A ≈ 0.00492`, `M = 0`.
- **Sustained activity:** event period 0.2 s for 60 s → final `A ≈ 0.08125`, `M ≈ 0.03591`.
- **Depth persistence:** no input for 24 h → `D ≈ 0.17338` from `0.2`.
- **Equal-aggregate vectors:** both start at `0.65`; after the same one-hour industrial-machine forcing, the first remains industrial-dominant and the second arcane-dominant. Their final totals differ because their channels have different decay rates and the shared industrial input adds to both.

These values are outputs of this specific prototype and its chosen constants. They are not universal predictions for Minecraft gameplay.

## Required correction before the next gate

The candidate needs to retain an explicit per-step **injected activation increment** (or equivalent event impulse signal) before updating `A`. The burst-damage law for `S` should use that impulse signal separately from ordinary activation relaxation and spatial transport.

Then rerun a direct comparison:

1. one sharp burst;
2. a sustained plateau with the same integrated activation exposure;
3. repeated small events with the same total injected amount;
4. identical cases with different starting `S`.

Acceptance should require that the burst case produces greater immediate structural damage than the plateau, while sustained stable activity can still support later recovery. The constants need a sweep; this gate does not choose a final damage coefficient.

## Decision

The evidence supports continuing with the candidate architecture: sparse events can be separated from sustained Memory formation; Depth can persist; aspect vectors preserve distinctions that a scalar sum loses; and the prototype's pairwise graph flux is conservative in the tested graphs.

But v5 is **not a clean pass** because the structural-resistance burst detector has a concrete ordering defect. Fix that in the research prototype first. Do not port this candidate into production Java yet, and do not describe these tests as live Minecraft validation.
