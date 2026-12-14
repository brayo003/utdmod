# Phase 12B — Forensic Audit Report

**Mission.** Explain why Phase 12A produced exactly identical Tier‑1 common rewards for UTD (C), A1, A2 and B across all 30 policy × observation‑mode comparisons, and determine whether the null result is a genuine consequence of substrate‑insensitive fixed policies or an experimental defect.

**Verdict in one line.** The equality is **genuine and exactly reproduced at the per‑timestep level**, but it is caused by **policy insensitivity plus a Tier‑1 task/design limitation** (and, for B, a signal‑definition limitation) — **not** by a reward, observation‑wiring, or substrate‑integration defect. It therefore does **not** establish substrate equivalence.

---

## 0. Evidence integrity (done first)

Recomputed SHA‑256 for all 434 files in `PHASE12A_EVIDENCE_MANIFEST.json` before relying on any artifact:

- files: **434**, verified: **434**, missing: **0**, mismatch: **0**.
- Phase 12A tracked git state unchanged; no Phase 12A file was modified. All new work is under `phase12b_forensic_audit/`.

## 1. What was re‑executed (read‑only)

Deterministic replays of recorded Stage‑2 action logs, plus controlled fixed‑action replays, on representative blocks `(open_uniform, 12101)` and `(center_patch, 12101)` (uniform and patch resource layouts), all five policies, both observation modes, all five backends. Per‑timestep rewards, actions, observations, substrate state hashes and masses were recorded in `results/stage_a_forensics.json`.

## 2. Reward calculation (summary; detail in `REWARD_PIPELINE_AUDIT.md`)

- Tier 1 calls `common_task_reward` (survival + harvest) for **every** backend; `utd_native_reward` is used only in Tier 2 (UTD only). No backend‑specific substitution or overwrite.
- Replaying each recorded action log reproduces the recorded **reward and harvest totals exactly** (max abs diff **0.0**). The only nonzero number is the aggregation‑order difference between numpy pairwise and sequential summation: **≤ 8.704e‑13**.
- Per‑timestep comparison: for `harvest_in_place`, `harvest_rest_cycle`, `resource_forager`, `trace_follow_rest`, **all backend pairs are equal at every timestep** (diff 0.0). For `substrate_ascent`, A1/A2/B/C equal and D differs **at every timestep** (0.1/step uniform; 0.02/step patch).
- Fixed action stream (C's actions applied to all backends): all pairs, all policies, equal at every timestep, max diff **0.0** — the designed Tier‑1 invariant holds.

**Conclusion: equality exists per timestep, not merely after aggregation, rounding, serialization, or in the final report. No reward‑accounting defect.**

## 3. Substrate execution (detail in `OBSERVATION_PIPELINE_AUDIT.md`)

Over 60 identical harvest steps:

| Model | Channels | Distinct state hashes | Evolves? |
|---|---|---|---|
| A1/A2 | pheromone | 60 | yes (mass 2 → 38.16) |
| B | T+, T− | 60 | yes (mass 2 → 38.16 each) |
| C | activation, memory, depth, baseline, S | 60 | yes (activation 0.018 → 0.928; memory 0 → 0.036) |
| D | — | 1 | no (no substrate) |

Deposits are routed to the benchmarked backend, each backend has its own state, and two identical runs match exactly. **No substrate‑integration defect** (no shared instance, stale field, skipped evolution, overwrite, or reset).

## 4. Observation delivery (detail in `OBSERVATION_PIPELINE_AUDIT.md`)

- Dimensions match documentation exactly: native A1/A2=12, B=17, C=32, D=7; CC=32 for all.
- CC structural‑zero masks correct; masked‑OFF slots exactly 0.0.
- After an identical harvest stream the delivered observations **differ by backend**: A pheromone 1.865; B T+=T−=1.865 (net 0); C activation 0.172 (memory forms later); D zero.
- Parse fidelity: A differs from direct `float64` values only by float32 storage (1.94e‑8); others exact at the sampled state.

**Conclusion: substrate observations were real and different; no observation‑wiring defect.** Nuance: B's *collapsed* signal (`T+ − T−`) is structurally ≤ 0, and C's *memory* is zero until ~step 60.

## 5. Policy sensitivity (detail in `POLICY_SENSITIVITY_REPORT.md`)

| Policy | Reads substrate? | Empirically changes action when only substrate changes? |
|---|---|---|
| `harvest_in_place` | no | no |
| `harvest_rest_cycle` | no | no |
| `resource_forager` | no | no |
| `substrate_ascent` | yes | yes for A1/A2/C; **no for B** (net valence ≤ 0) |
| `trace_follow_rest` | yes | yes for A1/A2/C; **no for B**; only acts on substrate after t=200 |

So policies **received** the substrate differences but three are mathematically blind to them, and two are blind to B's collapsed valence.

## 6. Task sensitivity — where the causal path is broken

The intended path is:

```
substrate → observation → policy action → trajectory → environment state → common reward
```

In Tier 1 (`comparative_environment.py:176‑183, 205‑218`) resource regeneration is **neutral** and the reward is **common**. For a fixed action stream the task state is substrate‑independent — proven by the fixed‑action replay (per‑step diff exactly 0.0). Therefore **substrate can affect common reward only through policy‑mediated harvest differences**. The path is inactive for three policies; for `substrate_ascent` it produces a difference only because D is special‑cased to HARVEST; for `trace_follow_rest` it is severed after step 200 because the policy never harvests again. The substrate state genuinely differs, but the **economic consequence is only realised if the policy changes harvesting**, which these policies do not.

## 7. The `substrate_ascent` anomaly (detail in `POLICY_SENSITIVITY_REPORT.md §3`)

Not accepted on trust: verified from code and replay. All substrates start with all‑zero signals, so `sig[0] > max(neighbours)` is false and `action_toward_signal` returns REST. REST deposits nothing on A/C (T− only on B, non‑positive), so the signals never become positive: A1/A2/B/C perform **0 harvests** (reward 8/agent). D is special‑cased to HARVEST (1600 harvests, 88/agent uniform). The Stage‑2 means (16.0 vs 133.32 over six blocks) are the correct aggregate of this per‑timestep difference. **Cause: policy/bootstrap, not environment or reward.**

## 8. `trace_follow_rest`

Exactly **200 harvests/agent**, last at step 199, **zero** post‑200 harvest, on every backend. Post‑200 trajectories differ (A1 rests/moves E, B moves S, C/D rest) but reward is identical. **Cause: policy fixed harvest phase + constant Tier‑1 survival reward.**

## 9. Forensic classification

| ID | Category | Finding |
|---|---|---|
| C1 | Policy insensitivity | 3/5 policies substrate‑blind by construction |
| C2 | Policy insensitivity | `substrate_ascent` all‑zero bootstrap deadlock (A/C), non‑positive B valence |
| C3 | Experimental design limitation | `trace_follow_rest` severs trajectory→reward after 200 |
| C4 | Experimental design limitation | Tier‑1 neutral regen + common reward ⇒ reward substrate‑independent except via actions |
| C5 | Observation‑utilisation limitation | B's `T+−T−` is structurally ≤ 0; existing policies cannot see B's attraction (delivery is correct) |
| C6 | Instrumentation (reporting) limitation | `access_fraction` counts only positive net signal, under‑reporting B and early C |
| V1 | Verified correct | No reward‑accounting defect |
| V2 | Verified correct | No observation‑wiring defect |
| V3 | Verified correct | No substrate‑integration defect |

Multiple explanations coexist; this is a **mixed** outcome dominated by policy insensitivity and design limitation.

## 10. Answer to the headline question

The rewards were identical because **(a)** three of five fixed policies never read the substrate, **(b)** `substrate_ascent` never bootstrapped (all‑zero initial signals ⇒ perpetual REST on every substrate except the D special case), and **(c)** `trace_follow_rest` stopped harvesting at step 200 so its later substrate‑driven movement could not affect reward. Under Tier 1 the reward can only change through policy‑mediated harvest differences, and none of these policies produced any that could. This was **not** a reward, observation, or substrate‑integration defect; the equality is exact at every timestep and reproduces exactly. The null result is **valid for these policies and this task design**, but **must not be read as substrate equivalence**. The Stage‑B diagnostic (`diagnostic_substrate_forager_v1`) shows the apparatus can detect substrate‑dependent behavioural and reward differences, so the null result is not an apparatus failure.
