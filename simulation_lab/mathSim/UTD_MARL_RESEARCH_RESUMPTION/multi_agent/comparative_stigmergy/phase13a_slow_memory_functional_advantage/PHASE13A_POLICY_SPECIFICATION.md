# Phase 13A — Policy and Observation Specification

Implementation: `phase13a_env.py` (observation), `phase13a_policies.py` (P1–P4).

---

## 1. Common observation (79 dimensions)

Every backend and every policy receives the same layout:

| Slice | Content |
|---|---|
| `[0:25]` | 5×5 local resource fraction |
| `[25:50]` | 5×5 scalar substrate trace, saturated to 0–1 |
| `[50:75]` | 5×5 per-agent last-visit age, `min(age,120)/120`; unvisited = 1.0 |
| `[75]` | trace mask: 1 for A1/A2/B/C, 0 for D |
| `[76]` | x / 31 |
| `[77]` | y / 31 |
| `[78]` | t / 599 |

The 5×5 window is centred on the agent; out-of-bounds cells are zero for resource/trace
and 1.0 for age. Order is row-major: `(dx,dy)` from (−2,−2) to (+2,+2), dy outer.

### 1.1 Trace channel

Each backend exposes exactly one scalar trace:

| Backend | Raw channel | Saturation |
|---|---|---:|
| A1 | pheromone P | 0.7106 |
| A2 | pheromone P | 0.7241 |
| B | T+ | 0.7106 |
| C | UTD memory M | 0.0137978 |
| D | none | 1.0 |

The saturation constants come from a **pre-main pilot** (`calibrate_observation.py`):
seeds 12901–12903, E2/E3, R3, P3, 400 steps; maximum over pilots of the 99.9th percentile
of positive raw trace. The pilot used no main-run outcome. The constants place each
backend's trace on a comparable 0–1 range; they do not change substrate dynamics.

C's activation A, field depth D, baseline B, and structural resistance S are **not**
policy inputs. They are recorded for attribution. A's only field is P; B's policy trace is
T+ (T− is recorded but not exposed). This avoids giving C a five-channel advantage.

### 1.2 Age / timestamp channel

Every agent maintains `last_visit[y,x]`, updated to the current step whenever the agent
occupies the cell. The observation reports steps since the agent last occupied each visible
cell, capped at 120. This is a plain per-agent hash-map-style memory. It is available to
every backend, so D is not disadvantaged by lacking basic task memory. The decisive
comparison is therefore not "substrate vs no memory"; it is **substrate trace vs a plain
timestamp table**, both with the same action space and reward.

## 2. Policies

Policies are deterministic functions of the observation only. They do not receive backend
identity, seed, or environment name. Ties are broken row-major. A slow compass sweep (turn
every 40 steps) is added only in the no-resource exploration fallback; it is identical
across backends and ablation arms and prevents a stationary bootstrap deadlock.

### P1 — substrate-aware resource selection

```
score = resource_fraction + 0.80 * trace - 0.15 * distance/4
target = argmax score
if target == current: HARVEST if resource >= 0.05 else REST
else: move one step toward target
if no visible resource: explore with the compass fallback
```

Mechanism: uses trace as an attraction/priority signal for where to search.

### P2 — depletion-aware revisitation

```
if current resource >= 0.20: HARVEST
else if no visible resource: explore
else:
    score = resource - 1.20 * trace - 0.20 * distance/4
    move toward argmax; if current wins, REST
```

Mechanism: a high trace at a depleted cell is treated as evidence of recent use; the agent
leaves and prefers lower-trace, higher-resource cells.

### P3 — exploration versus revisitation

```
if current resource >= 0.20: HARVEST
else if any visible resource >= 0.20:
    score = 2.0*resource + 0.1*trace - 0.10*distance/4
    move toward argmax
else:
    score = -0.80*trace + 0.30*age - 0.10*distance/4
    explore toward argmax with compass fallback
```

Mechanism: exploit visible resource; otherwise prefer old, low-trace cells. Uses both
substrate trace and timestamp memory.

### P4 — memory-guided revisitation

```
if current resource >= 0.20: HARVEST
else:
    eligible = (resource >= 0.20)
               AND (age >= 60 steps)
               AND (trace <= 0.10 OR trace mask == 0)
    if any eligible:
        score = resource - 0.10*distance/4
        move toward the best eligible cell
    else:
        score = age - 0.80*trace - 0.10*distance/4
        explore toward the best with compass fallback
```

Mechanism: a previously used cell becomes revisitable only after BOTH a minimum waiting
time and decay of its substrate trace. This is the policy that most directly tests slow
memory.

**D + P4 is the cheap explicit-memory baseline.** D has a structural-zero trace, so the
trace test is always true and P4 reduces to: revisit a cell when it has recovered resource
and at least 60 steps have passed since the agent's last visit. That is implementable with
a per-cell timestamp hash map in a few lines. The decisive kill test compares C + P4 with
this baseline.

## 3. Representation audit

| Property | A1/A2 | B | C | D |
|---|---|---|---|---|
| Policy-visible substrate values per cell | 1 (P) | 1 (T+) | 1 (M) | 0 |
| Additional recorded channels | — | T− | A, D, B, S | — |
| Spatial resolution | 1 cell | 1 cell | 1 cell | structural zero |
| Temporal persistence | evaporation/diffusion | evaporation/diffusion | threshold-gated memory | none |
| Normalisation | calibrated saturation | calibrated saturation | calibrated saturation | none |
| Structural zeros | none | T− not exposed | A/D/B/S not exposed | all trace zeros |
| Can infer depletion? | P marks harvested cells; decays | T+ marks harvested cells; decays | M marks qualified repeated harvest; slow | only from resource observation + age |
| Can infer recovery? | only via resource observation | only via resource observation | only via resource observation | only via resource observation |
| Can distinguish substrate identity? | no | no | no | no |

No policy branch tests for UTD variable names or backend identity. The only backend-specific
constant is the observation saturation, which is a documented representation calibration,
not a behavioural rule.

## 4. Ablations of the observation

For attribution, the trace slice is modified while the substrate continues to evolve:

- **zero:** trace values = 0, mask unchanged (for C this means M is present but unreadable);
- **permute:** trace values permuted within the 5×5 window by a fixed roll of 7;
- **uniform:** every trace value = mean of the window;
- **intact:** unmodified.

Resource, age, dynamics, reward, actions, and policy parameters are unchanged. These
interventions test whether an effect depends on the spatial substrate information rather
than on the mere presence of a substrate process.
