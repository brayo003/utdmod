# Phase 9 — Hysteresis and Nonlinear Dynamics: Gameplay-Value Assessment

**Status:** Assessment complete
**Decision:** Preserve existing validated equations/thresholds; do not add continuous-field
bistability in this release.

---

## 1. Existing mechanisms [measured from source and earlier validation]

| Layer | Present? | Evidence |
|---|---|---|
| Environmental memory (M) | Yes | Memory accumulates under sustained activation and decays slowly |
| Nonlinear response | Yes | Saturating/feedback terms in the validated field equations |
| Authored chunk-state hysteresis | Yes | CALM → STRAINED → CALM observed in Phase 8 with a hysteresis margin |
| Storm-state hysteresis | Yes | Hysteretic storm trigger/end telemetry |
| Structural resistance / buffering | Yes | Structural resistance evolves with disturbance history |
| Continuous-field bistability (two stable equilibria under identical external forcing) | **Not established** | No dual-attractor experiment in Phase 8 or Phase 9 |
| Spatial pattern formation | Partially observed | Regions and corridors exist; not proof of bistability |

The Phase 8 CALM → STRAINED → CALM transition is evidence of **authored threshold hysteresis**,
not proof of two stable field equilibria.

## 2. Gameplay distinction

The intended experience is: sustained mining can push an area into a different regime; stopping
does not instantly reverse it; recovery requires conditions that favour restoration.

The existing system already provides:

1. **Ordinary memory:** effects persist for a while after activity stops.
2. **Nonlinear response:** the response is not linear in input magnitude.
3. **Threshold hysteresis:** a chunk does not flip back at the same value that triggered entry.
4. **Regional age/maturity:** history accumulates durably across restarts (Phase 9).

A true continuous bistability extension would add a distinct promise: two different settled
states under the same constant external conditions, with recovery dependent on a separate
restorative threshold.

## 3. Evidence available

- Phase 8: CALM → STRAINED → CALM under mining, with the authored hysteresis margin.
- Phase 9: regional maturity/history persisted across restart (`0.0136 → 0.0202`) and continued
  to evolve with activity (`0.0283 → 0.0341`).
- Phase 9 live resource-regeneration successes occurred after accumulated mining history,
  showing that history changes subsequent actuator behavior.
- No matched-input experiment was run that holds external forcing constant and demonstrates two
  distinct settled states.

## 4. Decision rule applied

A new bistability term is justified only if it produces a distinct, valuable behavior that
memory, nonlinear response and threshold hysteresis cannot provide.

**Assessment:** no concrete gameplay deficiency was demonstrated that requires a new attractor.
The desired "does not snap back immediately" experience is already available through memory and
threshold hysteresis. Adding anti-diffusion or stronger positive feedback solely to obtain a
dual-attractor result would be complexity without demonstrated player value.

## 5. Decision

- Preserve the validated equations, coefficients and defaults.
- Do not add a new ODE term, state variable or feedback loop in this release.
- Close continuous-field bistability as **not currently required**, with the option of a
  separate proposal if a future controlled experiment identifies a gameplay limitation.

## 6. What would justify reopening

A future experiment should hold external input constant, use matched histories, and measure:

- entry and exit conditions;
- persistence after activity stops;
- recovery time;
- response to reversed input;
- sensitivity to small perturbations;
- whether two settled states exist under identical forcing.

Until then, the simpler dynamics remain the release behavior.

## 7. Gate

- Hysteresis/nonlinearity reviewed: **PASS**.
- Continuous-field bistability introduced: **NO** (deliberate).
- Gameplay-value decision documented: **PASS**.

## 8. Measured evidence vs interpretation

**Measured:** the existing mechanisms, Phase 8 transition, Phase 9 maturity/history values.

**Interpretation:** that the existing mechanisms are sufficient for the intended experience.
This is a design judgment based on available evidence, not a proof that no player could ever
want a different regime model.
