# ORACLE FEASIBILITY REPORT — UTD-MARL Pre-B6 Diagnostic

**Stage:** 4 (analysis & decision). **Date:** 2026-12-13.
**Kind:** feasibility test of the *existing* UTD configuration — **not** a policy-learning experiment.
**Companions:** `ORACLE_RESULTS.json`, `ORACLE_DECISION.json`, `ORACLE_INTEGRITY_REPORT.json`,
`ORACLE_RAW.json`, `ORACLE_EXPERIMENT_SPEC.md/.json`, `ORACLE_SOURCE_AUDIT.md/.json`.
**Isolation:** all new code/artifacts live in `multi_agent/pre_b6_oracle_feasibility/`. No production
environment, reward, B5/B5.1 artifact, Stage 2b-D artifact, checkpoint or registered spec was modified.

---

## 0. Executive verdict

**Outcome 5 — no oracle produces a productive advantage.** The ordinary local-harvest baseline already
attains the **theoretical R2 ceiling (800 steps × 0.1 yield = 80.0)**, and no substrate-informed or
privileged oracle improves on it. Every M-linked reward channel is negligible. This is a **strong reason
to pause B6** under the current configuration. It is **not** a mathematical proof that no strategy could
ever exploit the substrate.

| proposition | verdict |
|---|---|
| **P1 — information availability** | **SUPPORTED** — the sender's M trace is created, spatially structured and persists |
| **P2 — productive feasibility** | **NOT SUPPORTED** — an M-informed receiver does **not** out-harvest a local-only receiver |
| **P3 — information ceiling** | **NOT SUPPORTED** — a fully privileged oracle does **not** obtain a productive advantage |

---

## 1. The reward-economics question (user's opening concern)

> *"Reading a neighbour's trace must be worth at least the local harvest the agent forgoes. Currently it
> is worth ~10,000× less, so no learning algorithm — and no observation ablation — will produce
> trace-following."*

The Stage-0 source audit (`ORACLE_SOURCE_AUDIT.md`) established this **directionally confirmed**, with two
precisions, and this experiment now closes the loop empirically:

1. **The direct M-reward term is exactly 0 for a mobile/trace-following receiver.** The production reward
   has exactly one M-linked term, `reward_recovery · M · [A<0.01 ∧ M>0.1]` (`reward_recovery = 0.3`). At a
   *mobile* cell `M ≈ 1e-5 ≪ 0.1`, so the gate is **closed** and the term is identically 0.0 — stronger
   than "10,000× smaller".
2. **The ~10,000× figure is a cross-scale artefact.** `RESUMPTION_FINDINGS_REPORT.md` §6.5 compares
   `BETA·M = 80·1e-5 = 8e-4` against `+10` from the *single-agent* default `harvest_yield = 10.0`, while
   the **two-agent production config uses `harvest_yield = 0.1`**. At the production scale the opportunity
   cost of one forgone harvest is exactly `1.0 × 0.1 = 0.1`.
3. **What this diagnostic adds.** The only channel that *could* have carried exploitable value is the
   **indirect** W2 succession-fertility coupling (M → resource capacity / regeneration). This experiment
   tested that channel directly with privileged scripted oracles and found **no productive headroom**:
   the local policy is already maximal.

---

## 2. What was tested (design)

Seven deterministic scripted receiver arms were run on the **production** two-agent environment over the
six registered EVAL seeds {1100…1105}, 800 steps, sender = `ScriptedSender` on the opportunity centre.
No training, no reward change, no environment change (`§3` of the spec):

| case | env | receiver | what it reads |
|---|---|---|---|
| `baseline` (Arm A) | A | `LocalHarvestBaseline` | resource channel only |
| `m_following` (Arm B) | A | `MFollowingOracle` | M channel only (gradient ascent + commit latch) |
| `full_info` (Arm C) | A | `FullInfoOracle` | A,M,D,B,S + raw resource (privileged, plan-then-camp) |
| `resource_only` (Arm D) | A | `ResourceOnlyOracle` | raw resource only (privileged, plan-then-camp) |
| `m_following_nosender` (Arm E) | B_nosender | `MFollowingOracle` | sender's **complete** footprint withheld |
| `full_info_nosender` (Arm E) | C_nosender | `FullInfoOracle` | sender's complete footprint withheld |
| `m_following_scramble` (Arm F) | B_scramble | `MFollowingOracle` | M observation spatially scrambled (substrate intact) |

**Fidelity (Stage 2): `PASS`.** Environment and reward are bit-identical to the production path over
matched steps; sender deposition identical (`max_abs_diff_M = 0.0`); scramble leaves the physical
substrate bit-identical while perturbing only the observed M channel (max diff 0.00327); the no-sender
condition removes the sender's footprint (target-cell M 0.7060 → 0.2810). Harvest and recovery are
accounted separately. See `ORACLE_INTEGRITY_REPORT.json`.

---

## 3. Results — primary endpoint R2 = total harvest yield

R2 excludes recovery (production definition). **R2 ceiling = 80.0.**

| case | R2 (all seeds identical) | recovery reward | recovery-eligible steps | receiver final cell |
|---|---|---|---|---|
| `baseline` (A) | **80.00** (= ceiling) | 0.0000 | 0 | (16,20) |
| `m_following` (B) | 79.70 | 0.0926 | 1 | (16,17) |
| `full_info` (C) | 79.50 | 0.1140 | 1 | (17,16) |
| `resource_only` (D) | 76.40 | 0.0000 | 0 | (0,0) |
| `m_following_nosender` (E) | 79.70 | 0.0926 | 1 | (16,17) |
| `full_info_nosender` (E) | 79.50 | 0.1140 | 1 | (17,16) |
| `m_following_scramble` (F) | 80.00 | 0.0000 | 0 | (16,20) |

**Reading.** The local baseline harvests in place at full yield every step (harvest fraction 1.0,
800/800 successful) → **80.0, the hard maximum**. Any oracle that *moves* to a "better" cell pays
movement cost in forgone harvest: Arm B loses 3 harvests (79.7), Arm C loses 5 (79.5), Arm D wanders to
(0,0) and loses 36 (76.4). The scrambled-M arm camps immediately (its observation has no gradient) and
matches the baseline exactly (80.0). **There is no headroom for substrate information to add value.**

### Secondary endpoints (per-task §5, kept separate from R2)

- **Recovery reward** (the *only* M-linked reward): 0.0000 (A), 0.0926 (B), 0.1140 (C) — i.e.
  **≤0.14, about 0.1 % of R2**. `recovery_eligible_steps` (resolves Stage-0 blocker **B2**) is **0–1**
  across every arm: the `[A<0.01 ∧ M>0.1]` gate is effectively **closed** in the two-agent production
  config, exactly as the audit predicted.
- **Total reward** tracks R2 (+0.01 survival/step); it never changes the ranking. Total reward is **never**
  used as a substitute for productive harvest.
- **M at receiver** at episode end is 1.63–1.79 everywhere (the trace is present at the agent); **M at
  target** (the sender's cell) is 1.72–1.75. **Moran's I of the M field** at episode end = 0.497 (A),
  0.657 (B), 0.653 (C) — strong **positive spatial autocorrelation**.

---

## 4. P1 — is the sender's M signal persistent and spatially structured? → **SUPPORTED**

| evidence | value |
|---|---|
| `M_field_max` at episode end | 1.72 (A) / 1.77 (B) |
| `M_at_target_final` (sender cell) | 1.72–1.75 |
| `sender_created_M_sum` (shared M − sender-only shadow M) | **5.30** (>0 ⇒ the sender contributed a large positive M footprint) |
| `moran_I_M_final` (4-neighbour Moran's I) | **0.50–0.66** (strong positive spatial structure) |
| trace persistence | M decay half-life ≈ 3.5e3 epochs ≫ 800-step horizon |

The sender **does** create a persistent, spatially organised M trace available in the receiver's
environment. **P1 is positively established.** (This is exactly the "information availability" milestone —
and, as the task insists, a positive P1 does **not** imply P2.)

---

## 5. P2 / P3 — can that information be exploited productively? → **NOT SUPPORTED**

### Registered comparisons (paired per-seed ΔR2; test = exact paired sign-flip, B = 2⁶ = 64)

| id | comparison | mean ΔR2 | #pos/#neg/#zero | **registered one-sided p** | two-sided p (transparency) |
|---|---|---|---|---|---|
| P1 | M-following − baseline | **−0.30** | 0 / 6 / 0 | 1.0000 (64/64) | 0.03125 (2/64) |
| P2 | full-info − baseline | **−0.50** | 0 / 6 / 0 | 1.0000 (64/64) | 0.03125 (2/64) |
| P3 | resource-only − baseline | **−3.60** | 0 / 6 / 0 | 1.0000 (64/64) | 0.03125 (2/64) |
| P4 | M-following − (its no-sender) | **0.00** | 0 / 0 / 6 | 1.0000 (64/64) | 1.00000 |
| P5 | full-info − (its no-sender) | **0.00** | 0 / 0 / 6 | 1.0000 (64/64) | 1.00000 |
| — | M-following − (its scramble) | −0.30 | 0 / 6 / 0 | 1.0000 (64/64) | 0.03125 (2/64) |

**Holm–Bonferroni over the 5 primary comparisons (m = 5, α = 0.05): no rejection.** The registered
directional hypothesis ("oracle harvests more than the baseline") is not supported by any comparison.

**The informative fact is the sign, not the p-value:** every substrate/privileged oracle is **at or below**
the baseline. P2 and P3 are **NOT SUPPORTED**: no oracle turns trace information into extra harvest, and
the privileged full-information oracle (≈ productive upper bound) also fails to beat ordinary local
harvesting.

### Mandatory statistical caveat — seed inertness (reported, not worked around, per §6)

The six EVAL seeds are **not independent replicates** for this diagnostic. Both the sender and the
oracle receivers are **deterministic**, and the initial condition is the **frozen, seed-independent
snapshot** (`stage2b_b_ppo.build_snapshot`); `restore_episode_two` re-seeds torch, which the scripted arms
never sample. Consequently **every case produced identical results across all six seeds** (R2 std = 0).
The effective independent sample is **one deterministic trajectory per case**. The exact sign-flip test is
reported exactly as registered, but it is **degenerate** (all per-seed deltas identical) and must **not** be
read as seed-level inference. The substantive verdict therefore rests on the exact, reproducible point
estimates — which, for a *feasibility* question, is a stronger statement than a noisy estimate (there is no
seed noise that could be hiding a real effect). This limitation is also recorded in `ORACLE_DECISION.json`.

---

## 6. Outcome classification (§7)

- **O1** (M-following succeeds) — no.
- **O2** (M-following fails, full-info succeeds) — no (full-info also fails).
- **O3** (resource-only succeeds) — no (resource-only is **worse**: 76.4 < 80.0).
- **O4** (full-info succeeds but no-sender equivalent) — no (full-info does not succeed).
- **O5 → CONFIRMED.** No oracle produces a productive advantage. The full-information oracle — designed as
  the *upper bound* on exploitable opportunity — does **not** outperform the trivial local baseline.

---

## 7. Final decision gate (§10) — Q1–Q10

1. **Persistent, spatially structured M?** **YES.** M_field_max ≈ 1.7, Moran's I 0.50–0.66, sender-created
   M sum = 5.30, trace decays far slower than the 800-step horizon.
2. **Can an M-informed receiver exploit it productively?** **NO** (Arm B R2 79.70 vs baseline 80.00).
3. **Does M-following beat ordinary local harvesting?** **NO** — it is **−0.30** (worse).
4. **Does the advantage weaken when the sender's contribution is removed?** **N/A — there is no advantage.**
   M-following R2 is **identical** with and without the sender's complete footprint (Δ = 0.00): removing
   the sender changes nothing about the receiver's harvest.
5. **Does spatial scrambling remove the advantage?** **N/A — there is no advantage to remove.** (Scrambled
   M makes the oracle camp immediately → 80.00, i.e. it behaves like the baseline.)
6. **Does full substrate information provide an advantage?** **NO** (Arm C = 79.50 < 80.00).
7. **Does resource-only privileged information explain the result?** **NO** — superior resource selection
   (Arm D = 76.40) is also worse than local camping.
8. **Is the environment economically capable of rewarding substrate exploitation?** **NO.** R2 is hard-capped
   at `steps × yield = 80.0` and a trivial local policy attains it; the only M-linked reward (recovery) is
   gated off (eligible 0–1 steps) and totals ≤0.11.
9. **Is B6 justified under the existing configuration?** **NO.**
10. **If not, what exact bottleneck has been demonstrated?** **Reward economics / endpoint saturation:**
    (a) immediate harvest dominates and is already maximal under ordinary local harvesting; (b) the only
    M-linked reward is practically unreachable for mobile policies and negligible in magnitude; (c) hence
    no productive headroom exists for substrate-following.

### Milestones, kept distinct (per §10)

| milestone | status |
|---|---|
| environmental feasibility | **substrate present** — M signal created, persists, spatially structured |
| information availability | **YES** (P1 supported) |
| productive exploitation | **NO** (P2, P3 not supported) |
| learned policy acquisition | **NOT TESTED** (scripted oracles only; no learning in this diagnostic) |
| multi-agent coordination | **NOT TESTED** |

---

## 8. Constraints respected (§4, §11)

Production env/reward/substrate/coupling **unmodified**; M **not** increased; M observations **not**
scaled; recovery thresholds **not** changed; `reward_recovery` **not** changed; `mem_incentive` **not**
added; β **not** modified; diffusion/coupling **not** altered; harvest reward **not** changed; **no** new
reward shaping. The oracles were specified **before** execution and were **not** tuned after seeing the
outcomes. A failed M-following strategy is **not** generalised into a claim that the entire UTD substrate
is useless; a (non-existent) full-info success was not converted into a claim about learned agents. The
Outcome-5 conclusion is explicitly bounded as *"no demonstrated productive advantage under this
configuration"*, not a proof of impossibility.

## 9. Reproduction

```
cd multi_agent/pre_b6_oracle_feasibility
python oracle_fidelity.py     # Stage 2 — fidelity (expect FIDELITY_PASS = True)
python oracle_run.py          # Stage 3 — confirmatory execution -> ORACLE_RAW.json + oracle_runs/
python oracle_analysis.py      # Stage 4 — analysis -> ORACLE_RESULTS/DECISION/INTEGRITY.json
```

Protected-source SHA-256 hashes were re-checked and are **unchanged** (`ORACLE_INTEGRITY_REPORT.json`).
