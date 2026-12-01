# UTD Multi-Aspect Follow-on Gate v6

**Status: PASS for the targeted research-prototype regression gate; not production validation.**

## Change made

The v5 audit found that the v3 candidate applied an event pulse before taking the `oldA` snapshot. The subsequent rise calculation therefore missed the injection jump. A separate candidate file, `utd_multi_aspect_spatial_probe_v6.py`, now records the injected activation increment before integration and feeds that increment to the structural-resistance (`S`) burst term.

The original v3 file and production Java files were not modified.

## Results

- Targeted v6 regression gate: **5/5 checks passed**.
- Full spatial candidate probe: **acceptance checks passed**, 57,258 trajectory rows.
- Single mining event peak Depth: `0.00001244` — negligible at this candidate scale.
- Repeated low-rate mining: peak Memory `0`.
- Repeated mining, isolated versus connected: final center Depth `0.011802` versus `0.033500`.
- Corridor-only center, with activity at both ends and no center events: Depth `0.029764`.
- Sustained mixed site: peak Memory `0.356932`.
- Equal aggregate modal vectors remain distinguishable; dominant signatures are industrial versus arcane, with hybrids `industrial_thermal` versus `arcane_entropic`.
- Graph-flux sum error on the four-arm corridor is approximately `2.8e-17`, numerical zero.

## Structural-resistance caveat

The explicit impulse is now visible to the `S` update. In the tested single-event case, `A`'s injected increment is `0.01625` and `S` drops by about `9.77e-7`. That is a detectable, correctly directed response in the model, **not evidence that the effect size is perceptible or well-balanced**. The coefficient and threshold remain provisional and need a parameter sweep against sharp bursts, sustained plateaus, repeated small events, and different initial `S`.

The equal-total sharp-versus-fragmented test is a damage-law unit test, not a claim that the current Minecraft event adapters produce arbitrary-sized impulses.

## Decision and next gate

The known event-ordering defect is corrected in the research candidate, and the previous spatial acceptance checks still pass. The next meaningful step is a focused parameter sweep for `S`, alongside checks that Depth remains a slow ledger under quiet periods and that Memory only forms under the intended sustained exposure.

Do not port this candidate to production Java yet. These are deterministic research-prototype results, not Fabric runtime, multiplayer-server, or survival-balance validation.
