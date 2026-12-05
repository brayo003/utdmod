# FINAL ENGINEERING VERDICT

Campaign: UTD substrate architecture correction (Phases 0–9), 2026-12-03.
Implementation: `defect-correction-baseline` working tree over commit
`a63713e` (+ preserved in-flight A-1/succession owner changes). All evidence
in this directory; raw data under `data/`.

## The eleven acceptance questions

**1. Does memory now form under documented realistic disturbance
conditions? — YES (headless).** The formation failure was compound: movement
below the old displacement floor contributed zero input (fixed by the
in-flight A-1 amendment) and θ_M = 0.02 left no margin for sparse
stationary mining (campaign peak A 0.0194). With θ_M = 0.012 and A-1, every
realistic regime forms M: sustained mining M → 0.77; sparse stationary
0.2 bps M ≈ 0.04; walking-only M ≈ 0.8. Negative controls (zero input,
isolated blocks) never form at any candidate threshold. Evidence:
EXP-2.5, V-7.1.

**2. Does memory decay on a measured, defensible timescale? — YES.**
Half-life 8–17 min at rest (D = 0), 11–17 min with D retained, extended to
days under light activity with D ≥ 0.5. Residual M after activity stops: 0
within hours. This matches the documented "intermediate trace" role
(hundreds-to-thousands of ticks); `memoryDecayRate` retained at 2.0E-4 on
measurement. Evidence: EXP-2.4, V-7.1 (M → 0 by day ~12).

**3. Does D preserve structural history longer than M? — YES, by design and
measurement.** The exposure-driven ledger could not (measured: D → 0 within
a day of quiet, and 20× decay sweeps change nothing — the dominant term is
`depthSelfDamping`). The correction adds the E-coupled ledger term: D
equilibrates at ≈ 1.25·E·growthFactor (0.77 saturated) with a ~1.7-day
consolidation approach, and holds it indefinitely (E permanent). Measured:
D = 0.769 constant through 60 in-game days of quiet while M = 0. Evidence:
EXP-3.1, V-7.1, V-7.2.

**4. Can the system distinguish physical disturbance extent? — YES.**
E (bounded [0,1], 1/500 per block-equivalent, monotone): 20/200/400 blocks →
0.04/0.40/0.80; same volume at 16× different rate → identical E with 16×
different peak activation; repeated-small vs single-large with equal totals →
identical E. Volume lives in E, rate in A/M. Evidence: V-7.4.

**5. Does historical state survive the specified persistence conditions? —
YES (headless).** Retention is now world-time-based (base 3 in-game days;
guards 12/15/18): server downtime consumes no budget (measured: prune after
arbitrary "downtime" removes nothing), v4 records migrate with a full budget,
all five fields + E round-trip bit-exactly, TTL fires in world time, guards
reclaim guarded chunks at 13 days. Evidence: V-7.5.1–4.

**6. Can a historically disturbed but currently suitable location recover? —
YES.** deepHistory 0.46, activation 0.000, M ≈ 0 → authorized, establishes
SHORT_GRASS under suitable local vegetation. The D-2 structural
impossibility (M-gate expiring before D) is removed: authorization is D +
calmness, not M. Evidence: V-7.6.

**7. Does recent ongoing disturbance correctly inhibit unsuitable
establishment? — YES.** Interpreted activation 0.16 (current mining/walking)
→ rejected at any D. Re-disturbance during recovery suspends establishment
immediately. Evidence: V-7.6.

**8. Does the five-field system retain its mathematical/architectural
identity? — YES.** A, M, D, B, S equations are unchanged except: θ_M
(0.02→0.012, a threshold correction) and one added D-ledger term
(`depthLedgerExtentGain·E`). B and S untouched. Spatial transport untouched.
E is an additional bounded ledger, not a sixth dynamical field (no
derivative, no transport, no coupling into A/M/B/S). Cross-language parity
re-locked and green; the zero-input invariants, deterministic replay, and
all 1,533 non-preexisting tests pass.

**9. Functional dynamical memory and hysteresis?** Functional memory:
**DEMONSTRATED** — identical future inputs on different histories yield
measurably different futures (M +0.135, D +0.36 at day 10). Bistability:
**ABSENT** in the isolated-chunk sweep (single attractor; zero-input branch
decays to 0; M = 0 and M = 1.5 seeds converge). Hysteresis:
**INCONCLUSIVE** (small path-dependent gaps at the lowest sweep levels,
consistent with slow relaxation; not forced). Evidence: V-7.2, V-7.3.

**10. Mobs and third-party integrations compatible? — YES.** Mob
conditioning, Jade, JustQuests, Scriptor, replay, telemetry, provenance
suites all green. The mob/interpretation channels consumed by modifiers are
unchanged; the only consumer-visible changes are the vegetation gate inputs
and the new E/NBT keys (backward-compatible migration).

**11. Headless vs. live validation.** Established headless: everything above.
Still live-pending: the full E wiring through the epoch scheduler and the
world-clock push on a dev server (one mining session + one restart cycle),
AWE-5 actuator block writes at recovered sites, multi-day vegetation
composition, and bistability under spatial coupling. See
`REMAINING_FAILURES_AND_LIMITATIONS.md`.

## Verdict

The existing five-field architecture now functions according to its
documented semantics. The four central defects (memory formation failure,
temporal-inversion recovery impossibility, missing extent representation,
wall-clock retention) are corrected with minimal, measured changes; the
ecological authorization now expresses the intended D/M/calmness/local-
suitability separation; safeguards (local vegetation condition, stress,
propagules, woody composition) remain intact. The evidence is reproducible
by the commands in the protocol, and the two remaining suite failures are
pre-existing owner in-flight work, recorded rather than concealed.

**Recommendation:** proceed to a short live validation campaign (dev
server, one mining session, one restart, one multi-day observation) before
any live experimental campaign. No coefficient was tuned to produce
favourable graphs; the two changed constants are threshold θ_M and the new
extent gain, each with measured evidence in this directory.
