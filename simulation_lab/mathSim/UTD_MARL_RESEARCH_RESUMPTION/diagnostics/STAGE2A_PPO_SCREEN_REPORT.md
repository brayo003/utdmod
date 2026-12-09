# Stage 2a — PPO Discovery Screen: result (read-only)

**Status:** read-only. Frozen substrate/env/reward untouched (`52bacdac…`, `e06d3878…`); no
hyperparameter tuning; no Git operations. Harvest structurally disabled (5-action head).
**Execution:** P1 parallel workers, 4 single-threaded processes.
**Wall time:** **277.2 s** (benchmark 66.6 s, projected 210 s, ceiling 600 s). Ceiling respected.
Artifacts: `stage2a_ppo_screen.py`, `stage2a_ppo_screen.json`, per-run files `stage2a_runs/*.json`.

---

## 1. Run accounting (explicit)

| | count |
|---|---|
| Planned runs (2 seeds × 4 arms) | 8 |
| **Completed** (10/10 train, 3/3 eval, 2/2 random, 0 skips) | **8** |
| Failed (exception) | 0 |
| Skipped (deadline) | 0 |

Benchmark-first safeguard: one worker (seed0/armB) ran in 66.6 s; projected campaign
`66.6 × (1 + ceil(7/4)) + 10 ≈ 210 s ≤ 580 s`, so the full campaign launched. Per-run atomic
writes were used; all eight `stage2a_runs/*.json` files are present and complete.

## 2. Controls (all passed)

- **Initial physical state identical across the four arms** for both seeds: `True` (hash of the
  13-field state matrix + resource equal across A/B/C/D at every episode start).
- **Matched policy initialisation:** actor-init hash identical across arms within each seed
  (seed0 `834ad88f…`, seed1 `508a7c11…`).
- **RNG isolation (Correction 2):** independent processes; per-episode `torch.manual_seed`
  re-seeding (action stream recorded per run); independent sham generator; separate baseline
  generators. Seeds recorded per run.
- **Subsequent divergence (Correction 3):** measured — and it is **exactly zero** for activation,
  memory, and resource (end-mean max|Δ| = 0.0000 for B−A, B−C, B−D, both seeds).
  This is **not** a failure: with harvesting disabled and the seeker only moving/resting, no arm
  injects impulse/extent, so the substrate evolves identically regardless of actions. The arms
  therefore differ **only** in the observation the policy reads — a clean isolation of the
  information channel. (It also means the reward landscape is physically identical across arms.)

## 3. Result table (completed runs, means over 2 seeds or 3 eval episodes)

Patch sanity: both seeds have `peakM≈0.381`, `peakA≈0.0016`, **5 recovery-eligible cells**, 2
economically eligible (`M>0.333`). The patch exists and is unchanged.

| arm | train Rec (mean) | train last-3 | eval Rec | eval eligible | eval discovery rate | eval steps on patch | random-baseline Rec | entropy first→last | actor Δw |
|---|---|---|---|---|---|---|---|---|---|
| A | 0.000 | 0.000 | 0.000 | 0.0 | 0.00 | 0.0 | 0.000 | 1.53→1.53 | 0.27 |
| B | 0.000 | 0.000 | 0.000 | 0.0 | 0.00 | 0.0 | 0.000 | 1.50→1.53 | 0.29 |
| C | 0.005 | 0.000 | 0.000 | 0.0 | 0.00 | 0.0 | 0.000 | 1.50→1.54 | 0.31 |
| D | 0.056 | 0.000 | 0.000 | 0.0 | 0.00 | 0.0 | 0.000 | 1.50→1.45 | 0.27 |

Rare patch encounters occurred only in training, for seed 0: arm C 1/10 episodes, arm D 2/10
(max episode recovery 0.888). **Arm B never encountered the patch in any training episode**, and
no arm discovered it in any of the 3 evaluation episodes. The uniform-random baseline (2 episodes
per run) never discovered the patch either.

Entropy stayed near the uniform floor (`ln 5 ≈ 1.61`; observed 1.40–1.57) and actor-weight
change was small and comparable across arms — i.e., **no strong policy collapse toward a
memory-seeking or resting strategy in any arm**, and no distinguishing shift in B.

## 4. Interpretation gate (applied verbatim, not relaxed)

```
opportunity:                         false
learning_evidence:                   true (only because actor weights changed at all)
entropy_drop_B:                      false
weight_changed_B:                    true
B beats A/C/D on eval recovery:      false
B beats random baseline:             false
LABEL: INCONCLUSIVE (task not demonstrably reachable by controls)
```

The prespecified **opportunity check failed**: neither the initial policy nor the random baseline
ever reached the patch on arm B within 500 steps. Per the gate, a negative result under failed
opportunity is **inconclusive**, not evidence against learned memory use.

## 5. Bounded conclusion

**Stage 2a provides no evidence either for or against PPO discovering memory-guided behaviour
under these conditions.** The correct label is **INCONCLUSIVE**.

- This is **not** a negative result about UTD memory or about PPO. The screen could not
  demonstrate that the task was reachable within the fixed 500-step horizon from the chosen far
  start: the random control never found the 5-cell patch, and arm B never received a recovery
  signal during training, so there was essentially nothing to learn from.
- There is **no** support for a positive claim: arm B did not outperform A/C/D or the random
  baseline, and no arm developed a memory-seeking strategy.
- The physical substrate being identical across arms throughout (zero divergence) is a genuine
  property of the harvest-disabled design, not a defect; it isolates the observation channel.

**Likely limiting factors (hypotheses, not results):** sparse reward and a 500-step horizon from
a ~20-cell-distant start. In Stage 1b the scripted blind seeker required 267–858 steps to reach
the patch, so 500 steps is plausibly too short for a random/uninformed policy to demonstrate
opportunity. These are stated as design observations, **not** grounds to relax the gate.

## 6. What a valid follow-up would require (separately authorized)

To turn Stage 2a into an interpretable screen, a future run must first **demonstrate opportunity
under a prespecified control** — e.g., a starting distance / horizon at which the random baseline
reaches the patch in a prespecified fraction of episodes — before any learned-vs-control
comparison is interpreted. That is a new, pre-registered stage; it must not be retrofitted onto
this run's data, and no criterion from this report will be relaxed after the fact.

No claim of learned memory utility, generalization, or substrate capability is made or implied.
