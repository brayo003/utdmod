# Gate Definitions and Statistical Plan

**Status:** `DESIGN PROPOSAL` frozen for Stage 3 onward. **No Stage 3 execution, training, or
threshold tuning has occurred.**

**Governing rules:** Hybrid Master backbone + Addendum v1.1 overlay + Experiment D joint-welfare
estimand/regime matrix. Addendum v1.1 governs where documents conflict. Existing Stage 4 RG-2
remains advisory, non-binding, and unexecuted; it is reconciled in
`SINGLE_CELL_ATTRIBUTION_PROTOCOL.md` §7 and is not silently replaced.

---

## 1. Stage order and non-compensation

```
Stage 2  economic reproduction (complete)
Stage 3  Gate A: physical/economic viability (Protocol A + Protocol B turnover)
Stage 4  Gate B: deployable observability and discovery
Stage 5  Gate C: learned receiver retention
Stage 6  learned sender / incentive (exploratory; only after Gate C)
Stage 7  joint welfare, scalar baseline, generalization
Stage 8  final evidence synthesis
```

- Gate B cannot compensate for a Gate A failure.
- Gate C cannot compensate for Gate A or Gate B failure.
- Stage 6 is not run if Gate C fails (audit §5).
- A failure at any gate is reported as a failure under the tested configurations, not as proof
  of universal impossibility.
- No primary endpoint, threshold, configuration, or exclusion rule may be changed after
  inspecting treatment outcomes.

---

## 2. Evidence labels and preserved distinctions

Every result must carry one label:

`VERIFIED FROM SOURCE` · `REPRODUCED FROM ORIGINAL SCRIPT` · `INDEPENDENT REPRODUCTION` ·
`REPORTED BUT UNVERIFIED` · `DESIGN PROPOSAL` · `HYPOTHESIS` · `NOT TESTED`

Never upgrade a category silently. In particular, Stage 2 results are `INDEPENDENT REPRODUCTION`
because the original economic scripts are unavailable.

Separate conclusions are required for:

1. Physical substrate persistence.
2. Physical trace accessibility.
3. Receiver-attributable benefit.
4. Receiver benefit relative to independent self-conditioning.
5. Sender cost and sender return.
6. Positive joint welfare.
7. Autonomous discovery.
8. Learned receiver exploitation.
9. Learned sender behaviour.
10. Advantage over conventional stigmergy.

No biological or cognitive interpretation is assigned to `A, M, D, B, S` or to scalar `P`.

---

## 3. Gate A — physical and economic viability

### 3.1 Definition

Gate A asks whether a receiver that must travel under production movement and collision rules,
with `HARVEST` available, can obtain a practical economic advantage from a vacated trace over
matched controls. It is evaluated on the eight frozen Protocol A configurations (`A1..A8` in
`manifests/protocol_A_single_cell_attribution.json`) and, separately, on Protocol B turnover.

### 3.2 Primary success criterion (Protocol A)

For each frozen configuration `c`:

```
R_rec^arm(c) = sum_{t in matched receiver window} total_reward_receiver(arm, c, t)
M_c = 0.10 * R_rec^HARVEST_IN_PLACE(c)       # practical margin: 10% of matched harvest-only baseline
```

A configuration is a **success** only if all three hold:

```
R_rec^VACATED_TRACE(c) - R_rec^HARVEST_IN_PLACE(c)    >= M_c
R_rec^VACATED_TRACE(c) - R_rec^SELF_BUILD(c)          >= M_c
R_rec^VACATED_TRACE(c) - R_rec^SENDER_SUPPRESSED(c)   >= M_c
```

Gate A **passes** if at least **7 of 8** frozen configurations are successes.

- The 7-of-8 rule applies only after the eight configurations and matching rules are frozen
  (they are frozen in the protocol manifest).
- A failed or invalid run does not silently count as a success. Invalid-run conditions are
  frozen before execution: sender fails to vacate target by the registered departure deadline;
  receiver cannot reach target in the primary arm under real movement/collision; or target is
  not recovery-eligible in the primary arm within the horizon. Invalid runs are reported as
  failures, never dropped.
- The privileged target oracle is a diagnostic upper bound and cannot count toward Gate A.
- The local M-gradient reader is a deployable policy and is reported separately; it cannot
  replace the frozen primary `VACATED_TRACE` arm.

### 3.3 Confirmatory test and multiplicity

- Unit of analysis for scripted Protocol A: **configuration** (`A1..A8`), not steps or cells.
- Paired differences per configuration; exact paired sign-flip permutation test on
  `{Δ_control(c)}` with 8 units (2^8 = 256; minimum one-sided p = 1/256 ≈ 0.0039).
- Primary comparisons are ordered in a fixed sequence: (1) vs harvest-in-place, (2) vs
  self-build, (3) vs sender-suppressed, each at α = 0.05, stopping at first failure. The
  config-count criterion (7/8 with practical margin) is the gate criterion; the permutation
  test is confirmatory and reported with exact p-values and individual configuration outcomes.
- No Holm/Bonferroni reinterpretation after seeing results; fixed-sequence gatekeeping keeps
  family-wise error ≤ 0.05 across at most three ordered primaries.

### 3.4 Protocol B turnover gate (separate primary economic regime)

- Unit: independent matched configuration/seed pair (`B1..B8`; for learned policies, each
  independent training seed).
- Primary estimand: `ΔW_inherit(u) = W_inherit(u) - W_reset(u)`.
- Primary gate criterion: positive `ΔW_inherit` with exact paired sign-flip test p ≤ 0.05 across
  the frozen configurations/seeds, plus practical margin defined as at least 10% of
  `W_reset(u)` in the same direction. (If `W_reset` is zero in a unit, the unit is flagged and
  the margin rule is pre-registered as `ΔW_inherit > 0` with the zero denominator disclosed.)
- Per-generation, per-agent, recovery/harvest decomposition, handover state, uncertainty
  intervals, and all unsuccessful units are reported.
- Experiment D `ΔW = W_transfer - W_best_feasible_independent` is reported for each regime in
  the regime matrix; the best feasible independent baseline must have equivalent resources,
  action opportunities, time, movement, horizon, and constraints.

---

## 4. Gate B — deployable observability and discovery

### 4.1 Definition

Gate B tests whether a deployable observation interface enables autonomous discovery of a
usable trace. It is not an economic-viability gate; a Gate B pass cannot compensate for Gate A
failure.

### 4.2 Criterion

- At start distance 6, at least one deployable observation interface must achieve at least
  **twice** the blind-exploration discovery rate.
- `BLIND` is the reference observation arm (substrate channels removed as in
  `scripts/observation_wrappers.py`). Deployable arms are `RAW`, `LOG`, `M_ONLY`, `B_ONLY`,
  `A_ONLY`, `D_ONLY`; the privileged oracle is not deployable and cannot count.
- Discovery is defined as reaching a usable trace (target eligible `A<0.01 ∧ M>0.1`) within the
  registered horizon. Report absolute discovery rates and uncertainty intervals, not only the
  ratio. If the blind baseline rate is near zero, a large ratio can be misleading; absolute
  rates and confidence intervals must be reported.
- If Gate B fails, the demonstrated scope is restricted to the distance actually supported by
  the evidence (for example distance ≤3), and the restriction is stated explicitly.
- Unit of analysis: independent configuration/seed; steps and episodes from one policy are not
  independent discovery units.

### 4.3 Discovery vs exploitation

Measure separately and never conflate:

- **Discovery:** probability of reaching a usable trace; time to first trace encounter;
  distance from starting location; number of moves; false discoveries; discovery performance
  across seeds and configurations.
- **Exploitation:** recovery reward after encounter; harvest opportunity cost; time spent
  waiting; total receiver return; return relative to matched harvest-only and self-building
  controls.

A policy that exploits a trace after being placed beside it does not demonstrate autonomous
discovery.

---

## 5. Gate C — learned receiver retention

### 5.1 Criterion

- The learned receiver must reach at least **50% of the scripted-oracle return** in at least
  **four independent training seeds**.
- Unit of analysis: **independent training seed**. Episodes, steps, cells, or rollouts from the
  same trained policy are not independent training seeds.
- Use fixed-sequence gatekeeping with no more than three ordered primary comparisons at α=0.05,
  **or** at least eight independent training seeds.
- Maintain the practical effect margin (≥10% of the matched harvest-only baseline where
  applicable); do not treat a small or null difference as success.
- Report discovery and exploitation separately.
- A learned policy that fails is reported as a failure under the tested configuration, not as
  proof that learning is universally impossible.
- No learned sender training is run unless Gate C passes (Stage 6 exploratory only; shared
  actor/critic update and sender cost must be documented).

---

## 6. Statistical reporting checklist (every confirmatory comparison)

Report all of the following:

1. Number of independent units.
2. Exact unit definition (configuration, seed pair, or training seed).
3. Pairing structure (paired configuration/seed; matching variables).
4. Effect size (mean/median paired difference; standardized where useful).
5. Absolute difference.
6. Relative difference (with zero-denominator handling).
7. Confidence or uncertainty interval (exact sign-flip interval for paired small-N; bootstrap
   or analytic interval for larger N; state method).
8. Statistical test (exact test name, one-/two-sided, α).
9. Multiplicity correction / fixed-sequence gatekeeping order.
10. Practical threshold and whether it was met.
11. Missing or invalid units (count and reasons; no silent exclusion).
12. All individual unit outcomes (table of per-unit values, not only aggregate).

Prohibited:

- Counting time steps, cells, or episodes from one trained policy as independent training seeds.
- Changing the primary endpoint after seeing results.
- Tuning thresholds after inspecting treatment outcomes.
- Dropping failed or invalid configurations silently.
- Reporting a ratio without absolute rates when the baseline can be near zero.

---

## 7. Frozen thresholds and amendment rule

| Item | Frozen value |
|---|---|
| Gate A config count | ≥7 of 8 frozen configurations |
| Gate A practical margin | `0.10 × R_harvest_only_matched` per configuration |
| Gate A controls | harvest-in-place, self-building, sender-suppressed |
| Gate A α | 0.05 one-sided exact paired sign-flip |
| Gate B discovery ratio | ≥2× blind at start distance 6 |
| Gate C oracle fraction | ≥50% scripted-oracle return in ≥4 independent training seeds |
| Gate C multiplicity | fixed-sequence ≤3 ordered primaries at α=0.05, or ≥8 independent training seeds |
| Turnover unit | independent matched configuration/seed pair |
| Learned unit | independent training seed |
| Scripted unit | configuration |

Any change to a frozen threshold, configuration, arm, exclusion rule, or primary endpoint
requires a versioned amendment registered **before** execution and must be reported as an
amendment, never retrofitted to observed results.
