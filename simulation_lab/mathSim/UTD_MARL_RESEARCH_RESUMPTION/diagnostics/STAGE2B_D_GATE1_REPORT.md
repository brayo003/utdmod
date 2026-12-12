# Stage 2b-D — Gate 1 Consolidated Report

**Gate:** Stage 2b-D Gate 1 — Registered Learnability Control (arm A).
**Arm:** A (resource-only control).
**Basis:** preregistered in `STAGE2B_D_PREREGISTRATION.md` (§2 Gate 1 criteria; §4 budget;
§6 reporting), governed by the authorization for *"Stage 2b-D Gate 1 — Registered Learnability
Control Execution."*
**Run date:** 2026-12-10.
**Runner:** `stage2b_d_gate1_runner.py` over `stage2b_d_ckpt_harness.py --mode block`.
**Decision artifact:** `stage2b_d_gate1_runs/gate1_decision.json`.

> **Determination: `Gate1 = PASS`** — G1-a, G1-b and G1-c each met by **5/5** registered seeds.
> This report is a **measured-results** document. Interpretation is confined to §7 and is labelled
> as such. No scientific parameter, coefficient, reward, observation, action, PPO setting, budget,
> seed, geometry, evaluation method or threshold was altered before, during, or after the campaign.

---

## 1. What was executed (completeness)

| item | registered | executed | status |
|---|---|---|---|
| Arm | A (resource-only) | A | complete |
| Seeds | 5 (0, 1, 2, 3, 4) | 0, 1, 2, 3, 4 | complete |
| Episodes / seed | 500 | 500 | complete |
| Total episodes | 2,500 | 2,500 | complete |
| Workers | 1 (sequential seeds) | 1 | complete |
| Arms B/C/D | not launched | not launched | respected |
| Gate 2 | not launched | not launched | respected |

All five registered runs reached exactly 500 episodes (`episodes_done = 500` in each
`seed_{0..4}/gate1_seed.json`). No run was truncated, skipped, or restarted from a fresh
initialization; every non-initial block resumed from a valid episode-boundary checkpoint (§6).

**Registered configuration reconfirmed by the runner (all seeds identical):**

- `arm = A`, `target_eps = 500`
- `config_fingerprint = 937f907e6175fdc2ff875179fe1378d9cc6a34600b991b84b7fd3f03e116b57e`
- `snapshot_hash = 5889ebc7e3ee20b5`
- `schema_version = stage2b_d-ckpt-1`
- G1-b threshold `= 0.51` (`g1b_threshold_registered = true`)
- Eval starts: registered N/E/S compass ring at D=6 (indices 0,2,4); training starts: cyclic
  8-compass.
- `harvest_used_total = 0` in every eval record (harvesting structurally disabled — observation/action
  contract preserved).

---

## 2. Gate criteria — exact comparison

Rules are taken verbatim from `gate1_decision.json` (`decision` block). "Recovery" is the sampled
eval recovery mean over the three registered eval starts.

**Baselines used by the decision (LIVE OBSERVED):**

| baseline | value |
|---|---|
| Random-policy recovery mean (eval starts) | `0.3781239967944126` |
| Random-policy discovery rate (eval starts) | `0.48833333333333334` |
| G1-b calibrated threshold (registered) | `0.51` |

### G1-a — *"final sampled eval recovery > initial-policy baseline AND > random baseline"*

| seed | final sampled recovery | initial-policy sampled recovery | > random (0.378)? | pass |
|---|---|---|---|---|
| 0 | 19.7103 | 1.2669 | yes | ✅ |
| 1 | 12.7610 | 0.0000 | yes | ✅ |
| 2 | 31.4864 | 0.1688 | yes | ✅ |
| 3 | 14.5206 | 0.2121 | yes | ✅ |
| 4 | 17.9247 | 0.0000 | yes | ✅ |

**G1-a count = 5/5 → `pass = true`.**

### G1-b — *"final sampled eval discovery rate ≥ calibrated blind-opportunity value (0.51)"*

| seed | final sampled discovery rate | ≥ 0.51? | pass |
|---|---|---|---|
| 0 | 1.00 | yes | ✅ |
| 1 | 1.00 | yes | ✅ |
| 2 | 1.00 | yes | ✅ |
| 3 | 1.00 | yes | ✅ |
| 4 | 1.00 | yes | ✅ |

**G1-b count = 5/5 → `pass = true`.**

### G1-c — *"sampled eval recovery at final checkpoint ≥ at the 16-episode checkpoint"*

| seed | recovery @ ep16 | recovery @ final (ep500) | ≥ ep16? | pass |
|---|---|---|---|---|
| 0 | 0.0000 | 19.7103 | yes | ✅ |
| 1 | 0.0000 | 12.7610 | yes | ✅ |
| 2 | 0.0000 | 31.4864 | yes | ✅ |
| 3 | 0.1334 | 14.5206 | yes | ✅ |
| 4 | 0.8613 | 17.9247 | yes | ✅ |

**G1-c count = 5/5 → `pass = true`.**

### Determination

`n_required = 4`; G1-a = 5, G1-b = 5, G1-c = 5, each ≥ 4.

> **`Gate1 = PASS`.**

---

## 3. Sampled-policy learning curves (primary estimator — sampled)

Recovery mean (sampled) at the five registered checkpoints (16 / 64 / 128 / 256 / 500):

| seed | ep16 | ep64 | ep128 | ep256 | ep500 |
|---|---|---|---|---|---|
| 0 | 0.000 | 0.240 | 0.526 | 2.183 | 19.710 |
| 1 | 0.000 | 0.000 | 0.131 | 0.356 | 12.761 |
| 2 | 0.000 | 0.647 | 3.765 | 11.119 | 31.486 |
| 3 | 0.133 | 0.157 | 0.034 | 3.093 | 14.521 |
| 4 | 0.861 | 0.000 | 0.000 | 4.863 | 17.925 |

Every seed shows a monotone-in-the-large rise concentrated in the final segment (ep256 → ep500),
consistent with delayed onset of task competence rather than early collapse.

---

## 4. Secondary (greedy) reporting and policy shift

Preregistration §6 requires sampled **and** greedy reporting plus a policy-shift TV. Greedy is
secondary; sampled is primary.

**Final greedy recovery / discovery:**

| seed | greedy recovery | greedy discovery | greedy entropy |
|---|---|---|---|
| 0 | 32.769 | 0.667 | 1.509 |
| 1 | 48.375 | 1.000 | 1.592 |
| 2 | 51.176 | 1.000 | 1.443 |
| 3 | 21.402 | 0.333 | 1.452 |
| 4 | 43.205 | 1.000 | 1.501 |

**Policy-shift TV (final vs initial policy; §6):**

| seed | TV (sampled) | TV (greedy) |
|---|---|---|
| 0 | 0.2533 | 1.000 |
| 1 | 0.1292 | 0.5013 |
| 2 | 0.2629 | 1.000 |
| 3 | 0.2804 | 1.000 |
| 4 | 0.2700 | 1.000 |

**Final sampled action distributions (REST, N, S, E, W):**

| seed | REST | N | S | E | W | sampled entropy |
|---|---|---|---|---|---|---|
| 0 | 0.168 | 0.137 | 0.148 | 0.275 | 0.272 | 1.483 |
| 1 | 0.159 | 0.228 | 0.225 | 0.197 | 0.191 | 1.559 |
| 2 | 0.210 | 0.118 | 0.134 | 0.251 | 0.287 | 1.393 |
| 3 | 0.176 | 0.088 | 0.088 | 0.315 | 0.333 | 1.424 |
| 4 | 0.127 | 0.293 | 0.288 | 0.153 | 0.140 | 1.468 |

Sampled occupancy ratio on the patch = **1.00** for all five seeds; greedy occupancy ranges
0.333–1.000. Sampled entropy stays high (1.39–1.56 against the 1.609 maximum), so the sampled
policy did **not** collapse to a near-deterministic constant action.

---

## 5. Execution accounting (block scheduling, resource use)

One worker, sequential seeds. Each seed ran as five fresh-process blocks under
`--block-secs 570` / ceiling 600 s; blocks stop at an **episode boundary** (`stop_reason ∈
{ceiling, complete}` — never mid-episode). `resumed_from_checkpoint` is `false` for block 0 only
and `true` for every subsequent block, i.e. each resume was taken from a validated
episode-boundary checkpoint with preserved optimizer and both RNG streams.

| seed | block | episodes (start→end) | eps | stop_reason | resumed | wall (s) | peak RSS (MiB) | MemAvail (MiB) |
|---|---|---|---|---|---|---|---|---|
| 0 | 0 | 0→100 | 100 | ceiling | false | 573.490 | 725.3 | 2222.4 |
| 0 | 1 | 100→207 | 107 | ceiling | true | 574.744 | 724.4 | 2208.1 |
| 0 | 2 | 207→315 | 108 | ceiling | true | 572.408 | 725.5 | 2157.4 |
| 0 | 3 | 315→428 | 113 | ceiling | true | 573.192 | 724.6 | 2203.6 |
| 0 | 4 | 428→500 | 72 | **complete** | true | 393.870 | 725.4 | 2202.9 |
| 1 | 0 | 0→102 | 102 | ceiling | false | 570.025 | 725.1 | 2272.8 |
| 1 | 1 | 102→207 | 105 | ceiling | true | 571.510 | 725.0 | 2314.4 |
| 1 | 2 | 207→315 | 108 | ceiling | true | 570.639 | 725.4 | 2324.8 |
| 1 | 3 | 315→427 | 112 | ceiling | true | 572.954 | 724.8 | 2324.9 |
| 1 | 4 | 427→500 | 73 | **complete** | true | 406.675 | 725.2 | 2331.6 |
| 2 | 0 | 0→101 | 101 | ceiling | false | 570.611 | 725.0 | 2310.8 |
| 2 | 1 | 101→206 | 105 | ceiling | true | 571.087 | 725.2 | 2206.8 |
| 2 | 2 | 206→314 | 108 | ceiling | true | 574.052 | 725.1 | 2196.0 |
| 2 | 3 | 314→428 | 114 | ceiling | true | 572.164 | 724.6 | 2209.8 |
| 2 | 4 | 428→500 | 72 | **complete** | true | 390.537 | 725.5 | 2201.0 |
| 3 | 0 | 0→102 | 102 | ceiling | false | 574.285 | 725.0 | 2175.4 |
| 3 | 1 | 102→208 | 106 | ceiling | true | 570.015 | 725.2 | 2192.5 |
| 3 | 2 | 208→310 | 102 | ceiling | true | 573.406 | 725.3 | 2263.8 |
| 3 | 3 | 310→423 | 113 | ceiling | true | 572.884 | 724.6 | 2181.6 |
| 3 | 4 | 423→500 | 77 | **complete** | true | 420.372 | 725.3 | 2148.7 |
| 4 | 0 | 0→103 | 103 | ceiling | false | 574.132 | 725.3 | 2161.7 |
| 4 | 1 | 103→212 | 109 | ceiling | true | 574.810 | 725.4 | 2129.4 |
| 4 | 2 | 212→318 | 106 | ceiling | true | 571.124 | 725.5 | 2156.7 |
| 4 | 3 | 318→430 | 112 | ceiling | true | 573.240 | 724.4 | 2138.4 |
| 4 | 4 | 430→500 | 70 | **complete** | true | 390.249 | 725.5 | 2070.8 |

**Aggregate:** 25 blocks; 25/25 valid episode-boundary stops; resume pattern
`[false, true, true, true, true]` per seed.

| seed | per-seed training wall (s) |
|---|---|
| 0 | 2687.704 |
| 1 | 2691.803 |
| 2 | 2678.451 |
| 3 | 2710.962 |
| 4 | 2683.555 |
| **total** | **13452.475 s = 224.21 min = 3.74 h** |

Peak RSS across the whole campaign ≈ **725.5 MiB** (single worker); minimum MemAvailable observed
≈ **2070.8 MiB**. Both are inside the validated single-worker safety envelope (X5). The 3.74 h
actual wall is below the earlier single-worker projection (≈19.8 h) because the machine was freed
(browser closed; MemAvailable ≈ 2.07–2.33 GiB throughout).

Compatibility / integrity checks that passed for every resumption:
`config_fingerprint` and `snapshot_hash` matched across all blocks of all seeds;
`integrity.substrate_fields_zero = true` (arm A resource-only setup);
`env_episode_index = null` (fixed-centre geometry, i.e. no per-episode randomized centre, as
registered for Gate 1); each block's `first_obs_state_hash` is the deterministic start-state hash.

---

## 6. Artifact inventory

All paths relative to `diagnostics/`.

| artifact | role |
|---|---|
| `stage2b_d_gate1_runs/gate1_decision.json` | registered decision (`Gate1 = PASS`, G1-a/b/c, baselines, thresholds, per-seed recovery) |
| `stage2b_d_gate1_runs/seed_{0..4}/run_meta.json` | per-seed identity (arm, seed, target_eps, config fingerprint, snapshot hash, schema) |
| `stage2b_d_gate1_runs/seed_{0..4}/latest.ckpt.pt` | final episode-boundary checkpoint (schema `stage2b_d-ckpt-1`) |
| `stage2b_d_gate1_runs/seed_{0..4}/blocks/block_{0000..0004}.json` | per-block execution accounting, RNG hashes, trajectory/state/resource hashes |
| `stage2b_d_gate1_runs/seed_{0..4}/curve/curve_ep{0016,0064,0128,0256,0500}.json` | per-checkpoint eval curves (sampled + greedy) |
| `stage2b_d_gate1_runs/seed_{0..4}/gate1_seed.json` | per-seed final/initial sampled & greedy eval, discovery, entropy, policy-shift TV, curves |
| `stage2b_d_gate1_runner.py`, `stage2b_d_gate1_eval.py`, `stage2b_d_ckpt_harness.py` | Gate-1 execution + evaluation machinery (frozen-source-free) |
| `STAGE2B_D_PREREGISTRATION.md`, `STAGE2B_D_DESIGN_AUDIT.md` | governing spec + design audit |
| `STAGE2B_D_RUNTIME_GATE.md`, `STAGE2B_D_CHECKPOINT_RESUME_VALIDATION.md` | prerequisites (block-scheduled PASS; CHECKPOINT/RESUME VALIDATED) |

**Preservation:** this campaign wrote only under `stage2b_d_gate1_runs/`. Stage 2b-B
(`stage2b_b_runs/`) and Stage 2b-C (`stage2b_c_runs/`) were not touched; the Stage 2b-D validation
artifacts (`stage2b_d_checkpoint_validation/`, `stage2b_d_gate1_selftest/`) were not overwritten.
No artifact was merged across campaigns.

---

## 7. Interpretation (separated from §1–§6 measurements)

- **(MEASURED →)** Under the registered budget and configuration, training in arm A is
  **learnable** on the fixed-centre task: all five seeds improved sampled recovery from a baseline
  at or near zero (0.00–1.27) to 12.76–31.49, all three criteria met 5/5.
  Class: **Established within tested scope** (Gate-1 learnability control only).
- **(MEASURED →)** The learned behaviour is a **high-entropy search-and-occupy** policy: sampled
  entropy remains ≈1.39–1.56 and sampled recovery reaches full patch occupancy (1.00) without
  collapsing to a single constant action. This is a **learnability** result, not a
  memory-attribution result.
- **(INTERPRETATION, flagged →)** Gate 1 is arm A (resource-only): the agent receives **no** UTD
  memory channel. Discovery rate reaching 1.00 therefore demonstrates efficient **search** on the
  fixed-centre geometry; per `STAGE2B_D_DESIGN_AUDIT.md` Finding 2.1, the registered eval starts at
  D=6 lie **outside** the ≈2–3-cell memory observability horizon, so Gate 1 cannot and does not
  claim substrate-memory use. Any memory-utility claim is the object of **Gate 2** and is **not**
  made here.
- **(BOUNDARY →)** This report does **not** revise F7, does not upgrade the Stage 2b-B/C negatives,
  and does not assert a general UTD or physical claim. It resolves exactly one question — Gate-1
  learnability — and nothing more.

---

## 8. Decision and stopping rule

> **Stage 2b-D Gate 1 determination: `PASS` (G1-a 5/5, G1-b 5/5, G1-c 5/5).**

Per the governing authorization, execution **stops here**:

- Gate 2 is **not** launched (requires separate explicit authorization after review of this
  evidence).
- The randomized-location A/B/C/D campaign is **not** started.
- Stage 3 is **not** started.
- The preregistration is **not** changed.
