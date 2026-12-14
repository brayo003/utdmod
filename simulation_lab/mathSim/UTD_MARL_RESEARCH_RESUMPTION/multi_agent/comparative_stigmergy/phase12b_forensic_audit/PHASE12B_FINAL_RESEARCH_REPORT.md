# Phase 12B — Final Research Report

**Phase 12B** — Phase 12A null‑result forensic audit, substrate‑sensitivity validation, and PPO infrastructure repair.

**No PPO training, no production physics/reward/regeneration changes, no modification of Phase 12A or historical results.** All new work is isolated under `phase12b_forensic_audit/`.

**Bottom line.** Phase 12A's identical Tier‑1 rewards are **real, exactly reproduced, and correctly measured**, but they are explained by **policy insensitivity and a Tier‑1 task/policy design limitation**, plus a **B‑specific signal‑definition limitation**. They are **not** a reward, observation, or substrate‑integration defect, and they **do not establish substrate equivalence**. The apparatus *can* detect substrate‑dependent differences when a policy uses them. Both PPO blockers are repaired and verified in an isolated module.

---

## 1. Direct answers to the required questions

### Why were the rewards identical?
Because no fixed policy converted substrate differences into different harvesting under Tier 1:
- `harvest_in_place`, `harvest_rest_cycle`, `resource_forager` are **substrate‑blind by construction** (3/5).
- `substrate_ascent` is **deadlocked** by all‑zero initial signals: it RESTs forever on A1/A2/B/C and only D (special‑cased to HARVEST) harvests.
- `trace_follow_rest` harvests only for `t < 200` and **never again**, so its later substrate‑driven movement cannot change reward.
Under Tier 1, neutral regeneration and a common reward make the task state substrate‑independent for a fixed action stream, so substrate can change reward only through policy‑mediated harvest differences.

### Were the substrate observations actually different?
**Yes.** After an identical harvest stream: A pheromone = 1.865; B T+ = T− = 1.865 (delivered, net cancels); C activation = 0.172 (memory forms later); D = 0. Raw vectors differ; masks and dimensions are correct.

### Did the policies receive those differences?
**Yes.** Dimensions (native 12/17/32/7; CC 32), ordering, masks and parse fidelity are correct. Reception is not use.

### Did policies respond to them?
Only `substrate_ascent` and `trace_follow_rest` read substrate. They respond for A1/A2/C but **not for B**, because B's collapsed valence `T+ − T−` is structurally ≤ 0. The other three are mathematically substrate‑blind.

### Did their trajectories differ?
For `substrate_ascent`, yes at **every** timestep (D harvests; others rest). For `trace_follow_rest`, yes **after step 200** (A1 moves E, B moves S, C/D rest), but those differences did not change harvest or reward.

### Could those differences affect task reward?
**Only through harvest.** Tier‑1 survival is constant and regeneration is neutral, so a trajectory change that does not alter harvest timing/amount cannot change common reward. This is a task‑design property, explicitly documented in `comparative_environment.py`.

### Was the reward pipeline correct?
**Yes.** Replay reproduces recorded totals **exactly** (max reward/harvest diff 0.0). The only nonzero difference is summation order (≤ 8.704e‑13).

### Was the substrate integration correct?
**Yes.** A1/A2/B/C each evolve independently (60 distinct state hashes over 60 steps); D is static; no shared/stale/overwritten state; deposits routed correctly.

### Was the original null result scientifically valid?
**Valid as a measurement of these fixed policies under this task design — but not as evidence of substrate equivalence.** It is a genuine consequence of policy insensitivity + design limitation (Outcome 1 and Outcome 3 in the mission's taxonomy, mixed, plus a B‑specific signal‑definition limitation).

### Which Phase 12A conclusions need qualification or correction?
1. "No substrate effect" must be narrowed to *"no effect under these substrate‑blind / deadlocked / fixed‑harvest policies."*
2. B's null result is additionally limited by the `T+ − T−` signal collapse (its attraction is delivered but not surfaced).
3. The `access_fraction` / `signal` summaries under‑report B (≤ 0 net) and early C (memory = 0 until ~step 60).
4. The `substrate_ascent` 16.0 vs 133.32 result is correctly attributed to a policy/bootstrap effect — **confirmed**, not merely asserted.
5. The null result is **not** evidence about UTD's capability relative to A/B; the Stage‑B diagnostic shows the apparatus can detect substrate‑dependent differences (direction is scenario‑dependent and mixed).

### Are native and capacity‑controlled PPO interfaces now operational?
**Yes**, in the isolated repaired module: native 7/12/17 and CC 32 all forward correctly; the wrong width is rejected (no silent padding); checkpoint save/load round‑trips parameters, optimizer state, metadata, RNG and rollout buffer; deterministic inference is stable. The original defects remain preserved as evidence.

### Was a Stage‑2 rerun justified?
**No.** No defect invalidated the Stage‑2 measurements. The originals are valid and are preserved untouched. The new capability probe is reported separately under a **new identifier**.

---

## 2. Reassessment of Phase 12A (Outcome classification)

The mission's four possible outcomes map as follows:

| Outcome | Applies? | Notes |
|---|---|---|
| 1 — Genuine policy insensitivity | **Yes (primary)** | 3 blind policies; `substrate_ascent` deadlock; `trace_follow_rest` fixed harvest phase |
| 2 — Instrumentation defect | **No** | reward, observation and substrate‑integration pipelines all verified correct |
| 3 — Experimental design limitation | **Yes (co‑primary)** | Tier‑1 neutral regen + common reward ⇒ reward changes only via policy‑mediated harvest |
| 4 — Mixed explanation | **Yes** | 1 + 3, plus a B‑specific observation‑utilisation limitation (C5) and a reporting‑metric limitation (C6) |

**Therefore:** the Phase 12A result stands as a valid fixed‑policy measurement; its *interpretation* as "the substrates do not differ economically / UTD ties the others" is **not supported** and must be qualified. The correct statement is: *with substrate‑blind, bootstrap‑deadlocked, and fixed‑harvest fixed policies under a neutral‑regeneration common task, A1/A2/B/C yielded identical task reward.*

## 3. Controlled sensitivity and counterfactual validation (Stage B)

A new, clearly labelled **diagnostic policy** (`diagnostic_substrate_forager_v1`) — explicitly **not** evidence of intelligence, learning, coordination, or superiority, and applied fairly to all backends — was built to probe the apparatus. It adds a resource‑field bootstrap, then ascends each substrate's documented primary channel and harvests at local peaks.

- **Controlled states:** observations and actions change when only the substrate changes (A1/A2/C and the diagnostic on B).
- **Counterfactual ablation** (intact vs deposition‑suppressed vs frozen vs no‑substrate): intact substrate changes trajectories for A1/A2/B (traj diff ≈ 0.999) and C in the patch (0.390), with reward deltas of +80 / −47.7 / +17.2 respectively — caused only by deposits/evolution, not unrelated variables.
- **End‑to‑end** (both agents, seed 12101):

| Scenario | A1 | A2 | B | C | D |
|---|---|---|---|---|---|
| open_uniform | 176.00 | 176.00 | 176.00 | 96.00 | 96.00 |
| center_patch | 47.96 | 47.96 | 47.96 | 112.86 | 95.66 |

The direction is **scenario‑dependent and mixed**; no winner is claimed. This demonstrates the apparatus is capable of measuring substrate‑dependent differences — the Phase‑12A null result is a property of the policies/task, not of the apparatus.

## 4. PPO infrastructure repair (Stage D)

Both blockers were preserved and then fixed in `ppo_repair/ppo_architecture_repaired.py`:

1. **Native dimensions** — replaced the inverted `nn.Linear(32, observation_dim)` projection with `nn.Linear(observation_dim, hidden_dim)`; the critic is consistently sized; `forward` rejects width mismatches (no silent padding/truncation). Native 7/12/17 and CC 32 all pass.
2. **Checkpoint** — removed the undefined `buffer` reference; `save_checkpoint` now resolves the estimator explicitly and optionally serializes the rollout buffer. Save→load round‑trips parameters, optimizer state, metadata, RNG, config and buffer; deterministic inference is stable.

No optimizer update or training was performed. See `PPO_INFRASTRUCTURE_REPAIR_REPORT.md`.

## 5. Scientific validity statement

- **Preserved:** all 434 Phase 12A evidence files (hashes verified), all original results, the original PPO source.
- **Not changed:** production UTD physics, reward equations, resource regeneration, coefficients, frozen sources, adapters, historical results.
- **Measured, not forced:** the diagnostic was not tuned toward UTD; the reported directions are mixed and no superiority claim is made.
- **Independent of the null result:** this audit did not set out to overturn or defend Phase 12A; it tested whether the null result was a valid measurement.

## 6. Deliverables

| File | Content |
|---|---|
| `PHASE12B_FORENSIC_AUDIT_REPORT.md` | Full Stage‑A forensic audit |
| `PHASE12B_FORENSIC_AUDIT.json` | Machine‑readable synthesis (classifications, answers, manifest result) |
| `OBSERVATION_PIPELINE_AUDIT.md` | Dimension/mask/parse/delivery audit |
| `REWARD_PIPELINE_AUDIT.md` | Reward‑path, per‑timestep and aggregation audit |
| `POLICY_SENSITIVITY_REPORT.md` | Policy read‑dependencies, bootstrap, fixed phase, B valence |
| `COUNTERFACTUAL_VALIDATION_REPORT.md` | Controlled states, ablations, diagnostic end‑to‑end |
| `PPO_INFRASTRUCTURE_REPAIR_REPORT.md` | Both defects, repair, verification |
| `PHASE12B_FINAL_RESEARCH_REPORT.md` | This report |
| `results/stage_a_forensics.json` | Stage‑A raw diagnostics |
| `results/stage_b_sensitivity.json` | Stage‑B raw diagnostics |
| `results/stage_d_ppo_repair_tests.json` | Stage‑D test evidence |
| `results/PHASE12B_FORENSIC_AUDIT.json` | Same synthesis (results copy) |
| `ppo_repair/ppo_architecture_repaired.py` | Isolated repaired PPO module |
| `scripts/` | Reproducible audit scripts |
| `logs/` | Execution logs |
| `PHASE12B_EVIDENCE_MANIFEST.json` | SHA‑256 manifest of all Phase 12B artifacts |

## 7. Limitations

- Forensic replays use representative blocks (`open_uniform`, `center_patch` at seed 12101) plus the complete Stage‑2 action logs; they are deterministic and reproduce the recorded totals exactly, so no coverage gap affects the conclusions.
- The Stage‑B diagnostic is a single deterministic probe with one seed; it establishes **detectability**, not population‑level performance.
- B's two fields are physically distinct and delivered; the Phase‑12A scalar reduction to `T+ − T−` is the limitation, not the substrate itself.
- The Tier‑1 result is a statement about fixed‑policy behaviour under a neutral common task; it says nothing about learned policies or the UTD‑native (Tier‑2) economics.
