# Substrate Variables

All 13 fields exist per grid cell. `Substrate.get_state(pos)` returns them as
floats; `Substrate.field_array(name)` returns an `(H, W)` array where row is
`y` and column is `x`. Grid coordinates follow canonical convention: cell keys
are `(x, y)` with `x in [0, W)` and `y in [0, H)`.

| Field | Observed in 32-D env? | Initial | Clamp / notes |
| --- | --- | --- | --- |
| `activation` | yes (A) | 0.0 | `[0, 4]`; transient; decays quickly when input stops |
| `memory` | yes (M) | 0.0 | `[0, 4]`; production maximum 2.0 in formation term; slow decay |
| `fieldDepth` | yes (D) | 0.0 | `[0, 4]`; erosion/decay slow; contributes degradation reward penalty |
| `baseline` | yes (B) | 0.0 | `[0, 4]`; slow regional baseline |
| `structuralResistance` | yes (S) | 0.5 | `[0, 1]`; attenuates external input by `1 - 0.60*S` |
| `transport` | no | 0.0 | `>=0`; last incoming transport |
| `externalInput` | no | 0.0 | stored impulse |
| `memoryTimerSeconds` | no | 0.0 | resets when activation < 0.012; 10 s qualification |
| `stabilityTimerSeconds` | no | 0.0 | stable-state dwell for S build gate; 120 s qualification |
| `burstEwma` | no | 0.0 | EWMA of impulse, tau 5 s |
| `activationExposure` | no | 0.0 | slow ledger, tau 30 s |
| `flowExposure` | no | 0.0 | slow throughput ledger, tau 20 s |
| `extentE` | no | 0.0 | bounded `[0,1]` monotone extent accumulator |

## Observation block order (32 floats)

For each agent (`FaithfulMARLEnv._obs_single`):

1. Self cell block `[A, M, D, B, S, resource_norm]` — indices 0–5.
2. North neighbor `(x, y-1)` — 6–11.
3. South neighbor `(x, y+1)` — 12–17.
4. West neighbor `(x-1, y)` — 18–23.
5. East neighbor `(x+1, y)` — 24–29.
6. Normalized position `[x/(W-1), y/(H-1)]` — 30–31.

Out-of-bounds neighbors are six zeros. `resource_norm` is
`resource[y,x] / max(1, initial_resource)`. Observation modes:

- `full`: all fields present.
- `m_ablation`: memory entry of every block zeroed (index 1 in each 6-block).
- `resource_only`: A/M/D/B/S entries zeroed; resource and position remain.

## Recovery eligibility and reward

A cell is recovery-eligible in the canonical harness when:

```text
activation < 0.01  and  memory > 0.1
```

If eligible, resting/all actions at that cell receive recovery reward
`0.3 * memory`; every agent also receives survival `0.01`; harvesting adds
`1.0 * yield`; and any positive increase in `fieldDepth` during the step adds
`-0.5 * ΔD`. These are harness semantics, unchanged by the wrapper.

## Producing and observing a trace

`Substrate.apply_interaction(pos, impulse=0.12, extent=1.0)` calls one canonical
integration step with only that cell's impulse/extent map. Repeated production
interaction raises activation and eventually memory once the qualification/
ramp gates are met. Resting lets activation decay while memory persists; for
small 6x6 demonstrations 200 harvest steps at one cell followed by 120 rest
steps produced `A≈0.00506`, `M≈0.3788`, satisfying eligibility. This is an
illustrative deterministic run, not a historical endpoint.

Do not confuse the recoverable **information** (M/D/A pattern) with **practical
recoverability** (A below threshold). Stage 5E D3 specifically shows directional
identification can remain high after consequential recoverability changes.
