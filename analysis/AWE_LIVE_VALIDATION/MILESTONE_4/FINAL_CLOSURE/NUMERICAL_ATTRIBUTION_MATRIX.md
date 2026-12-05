# Numerical Attribution Matrix

**Date**: 2026-12-05  
**Purpose**: Isolate the individual contributions of the production threshold change (D-1) and the scenario seed change to the AWE-7 numerical divergence.

---

## 4-way comparison matrix

All runs use: M=0.15, D=0.12, transport=0.0, B=0.15 (unchanged). 60 integration steps. Chunk 100,100 shown as representative.

| Row | memoryFormationThreshold | Seed A | deepHistory | memory | stress | Evaluations | Digest | Verdict |
|---|---|---|---|---|---|---|---|---|
| A — Historical | 0.020 | 0.20 | 1.278188e-01 | 1.335070e-01 | 4.774285e-01 | 0 (FAIL) | `a0163ec5…` | 36 PASS / 1 FAIL |
| B — Threshold only | 0.012 | 0.20 | 1.278189e-01 | 1.338599e-01 | 4.772066e-01 | 0 (FAIL) | `84204c36…` | 36 PASS / 1 FAIL |
| C — Seed only | 0.020 | 0.005 | 1.200725e-01 | 1.318151e-01 | 4.731085e-01 | 9 (PASS) | `a642c663…` | 37 PASS / 0 FAIL |
| D — Corrected candidate | 0.012 | 0.005 | 1.200725e-01 | 1.318151e-01 | 4.731085e-01 | 9 (PASS) | `a642c663…` | 37 PASS / 0 FAIL |

---

## Key findings

### 1. The seed change is the primary driver of the digest change

Rows C and D are **numerically identical** (same deepHistory, memory, stress, same digest `a642c663…`). Changing `memoryFormationThreshold` from 0.020 to 0.012 has no measurable effect on the output when A=0.005.

**Explanation**: At A=0.005, `computeMemoryFormation` computes `activationDrive = max(0, A - threshold)`. With threshold=0.020: `drive = max(0, 0.005 - 0.020) = 0` — zero formation regardless. With threshold=0.012: `drive = max(0, 0.005 - 0.012) = 0` — also zero formation. The threshold change is irrelevant at calm activation levels.

### 2. The threshold change matters only at high activation (seed A=0.20)

Rows A and B differ: threshold 0.020 vs 0.012 at A=0.20 produces slightly different memory accumulation (1.335070 vs 1.338599), yielding different digests (`a0163ec5` vs `84204c36`). At A=0.20: `drive = max(0, 0.20 - 0.020) = 0.180` vs `max(0, 0.20 - 0.012) = 0.188` — a small but real difference in formation rate.

### 3. Zero evaluations is caused entirely by the seed, not the threshold

Both rows A and B (seed A=0.20) produce evaluations=0 regardless of the threshold. Both rows C and D (seed A=0.005) produce evaluations=9 regardless of the threshold. The gate `activation <= 0.03` is a function of the interpreted activation value from the seed, not the threshold.

### 4. The threshold change has no independent effect on the candidate digest

The candidate `a642c663…` is fully determined by the seed correction alone. Adopting the candidate digest does not require the owner to separately account for the threshold change — it has zero numerical impact at the scenario's activation level.

---

## Attribution confidence

| Effect | Confidence | Evidence |
|---|---|---|
| Zero evaluations caused by D-9 gate + old seed | 100% | Rows A/B both fail; C/D both pass |
| Digest change `a0163ec5→a642c663` caused by seed | 100% | Row C (old threshold, new seed) = same digest as Row D |
| Threshold change 0.020→0.012 affects digest at A=0.20 | 100% | Rows A vs B differ |
| Threshold change 0.020→0.012 affects digest at A=0.005 | Not present | Rows C=D |
| Interaction between threshold and seed | None observed | Rows C=D exactly |

---

## Summary

The candidate digest `a642c663…` is produced by the seed correction alone. The D-1 threshold change is correct and owner-approved, but it does not influence the AWE-7 scenario numerics at calm activation levels. The historical digest `a0163ec5…` is reproduced by Row A (threshold=0.020, seed=0.20) — the exact historical configuration.
