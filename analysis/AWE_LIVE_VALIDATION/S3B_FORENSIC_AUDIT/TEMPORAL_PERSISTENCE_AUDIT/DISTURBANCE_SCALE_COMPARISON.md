# DISTURBANCE SCALE COMPARISON
## S3-B Forensic Audit — Phase G

All results in this file are **SIMULATED MODEL TRAJECTORIES** produced by the
source-faithful production integrator (`scripts/substrate_sim.py`, parameters of campaign
build `6a997755`, verified identical to HEAD on the uncoupled path). The historical campaign
never produced a large excavation — 531 mined blocks total, no memory formation — so no
historical large-scale data exists for this phase.

## 1. Scenario setup

- Chunk minable column: 16×16×96 = **24,576 relevant blocks** (surface band to deepslate).
- Mining rate: 4 blocks / game-second (1 block per 5-tick integration step, Baritone-class).
- All blocks stone (impulse base 0.042, escalated by the production rate multiplier
  `1 + 0.12×recentMiningRate`, rate decay 0.980/step — steady-state multiplier ≈ 7 at
  1 block/step, so effective impulses reach ~0.29/step).
- Single-chunk (isolated) integration: no neighbours, no transport. Impulse spreads to
  neighbour chunks (forestry-style) were not modelled; mining is single-chunk.

## 2. Scenarios

| Scenario | Blocks | Mining duration | Total applied impulse |
|---|---:|---:|---:|
| Partial 20% | 4,915 | 1.02 in-game days | 1,408 |
| Extensive 50% | 12,288 | 2.57 in-game days | 3,538 |
| Near-total 90% | 22,118 | 4.62 in-game days | 6,379 |
| Repeated 4×20% (1-day gaps) | 19,660 | ~8.2 in-game days | 5,632 |

## 3. Substrate state at end of mining

| Scenario | A | M | D | B | S | T |
|---|---:|---:|---:|---:|---:|---:|
| 20% | 1.56 | 1.986 | 1.885 | 1.16 | 0.000 | 0.55 |
| 50% | 1.56 | 1.987 | 2.055 | 1.16 | 0.000 | 0.56 |
| 90% | 1.57 | 1.987 | 2.058 | 1.16 | 0.000 | 0.56 |
| 4×20% | 1.56 | 1.986 | 1.989 | 1.16 | 0.000 | 0.56 |

**Memory and Activation fully saturate at 20% excavation.** M is at 99.3% of
memoryMaximum (2.0) after 4,915 blocks; the 50% and 90% scenarios add nothing to M.
Depth continues to grow slightly (1.885 → 2.058, +9%) before hitting the dynamic capacity
(2.0 + M̂ ≈ 2.67). S is driven to 0 in every scenario (impulse excess damage).

## 4. Long-term differences

| Scenario | M @1h | M @6h | M @1d | M @7d | D @1d | D @7d | M @30d | D @30d | S @30d | S @90d |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 20% | 1.968 | 1.853 | 1.255 | 0.00014 | 1.134 | 0.0456 | 0.0 | 0.0 | 0.406 | 0.497 |
| 50% | 1.970 | 1.861 | 1.291 | 0.00017 | 1.221 | 0.0488 | 0.0 | 0.0 | 0.406 | 0.497 |
| 90% | 1.970 | 1.862 | 1.292 | 0.00017 | 1.223 | 0.0488 | 0.0 | 0.0 | 0.406 | 0.497 |
| 4×20% | 1.969 | 1.858 | 1.278 | 0.00016 | 1.187 | 0.0475 | 0.0 | 0.0 | 0.406 | 0.497 |

(1 in-game hour = 50 game seconds; 1 in-game day = 1,200 game seconds.)

## 5. Functional relationship: excavation extent → substrate record

- **Memory: saturating.** 20% of a chunk already drives M to its ceiling (2.0). The
  90% excavation leaves *no* additional memory and *no* longer-lasting memory record.
  (M falls below the ecological threshold 0.0417 at 4,585 s in the 90% scenario; the 20%
  scenario crosses within minutes of that because both start from the same saturated M
  with near-identical D.)
- **Depth: saturating.** +9% at 90% vs 20%. Both scenarios' D decay to 0 by 30 in-game days.
- **Activation/B: saturated** at all scales.
- **S: identical** (fully damaged to 0 in all scenarios; recovers on the fixed 6-h
  game-clock recenter, scale-independent).
- **Tension T: saturating**, ceiling ≈ 0.56 (well below the 0.80 ceiling because
  M̂ ≤ 2.0/3.0 and weights normalise).

**The relationship is saturating, not linear.** A near-total excavation does NOT produce a
five-times (or even 1.1×-lasting) substrate record versus a 20% excavation. The reasons,
exactly, are: (i) M's logistic ceiling (1 − M/Mmax) closes at M=2.0, reached by ~4,900
rapidly-mined blocks; (ii) D's dynamic capacity (2.0 + M̂) caps at ~2.67; (iii) the
excavation *rate* (impulse/step), not the *total extent*, is what the ledger and formation
terms respond to, and all scenarios assumed the same 4 blocks/s.

**Rate sensitivity (additional runs):** at 1 block/step the multiplier escalates to ~7×;
at 0.2 blocks/step (1 block per 25 game-s) the multiplier stays ≈ 2× and A hovers near the
0.02 threshold — memory formation becomes marginal. The substrate primarily encodes
**intensity (blocks/step)**, not **volume**.

## 6. Historical cross-check

Historical mining (531 events, ~0.2 blocks/step at best, magnitudes 0.008–0.052) produced
A ≤ 0.0194 < 0.02, M = 0, D ≤ 0.008 — consistent with the rate-sensitivity finding:
the campaign's mining intensity was below the memory-formation threshold at every moment.

## 7. Forestry comparison (for completeness)

At campaign values (mature tree 0.0085, 42% spread to 4 neighbours), even 2,840 events
spread over months could not lift A past 0.019. The post-campaign increase to 0.025
(HEAD) is calibrated to make *region formation* (T ≥ 0.02) reachable from ~30–50
concentrated cuts — not to form memory.
