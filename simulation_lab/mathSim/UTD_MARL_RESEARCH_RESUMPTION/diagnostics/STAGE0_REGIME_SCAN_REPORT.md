# Stage 0 — Mechanism Regime Scan (read-only)

**Question:** under what *task* parameters does the existing memory mechanism (a) form,
(b) persist, (c) reach recovery eligibility `A<0.01 ∧ M>0.1`, and (d) become accessible?
**Status:** read-only. Substrate equations and memory thresholds untouched (`JParams` unchanged).
Task-level constructor arguments only. Scripted policies only — **no PPO, no training**.
**Runtime:** 154 s wall clock (54 rollouts), under the 540 s cap. No rollouts skipped.

Artifacts: `stage0_regime_scan.py`, `stage0_regime_scan.json`.

---

## 0. Source verification (done before running)

- Signature confirmed: `FaithfulMARLEnv(grid_size, n_agents, max_steps, impulse_magnitude,
  reward_resource, reward_degradation, reward_recovery, reward_survival, initial_resource,
  resource_regen_rate, harvest_yield, obs_mode, seed)`.
- `stagec_env.make_env` **does not forward** task parameters → the scan constructs
  `FaithfulMARLEnv` directly (read-only import).
- **Impulse is injected unconditionally on HARVEST**, even when `yield == 0`
  (`ext[...] += impulse_magnitude` sits outside the depletion). So the depletion story is
  about **incentive, not capability**.
- Default-yield trace: a cell goes `100 → 0` in **10 steps**, then yields only ~`0.02`/step
  (regen-limited) while activation keeps climbing and memory first forms around step **47**.

## 1. Design

32×32 grid, 2 agents, 500 steps, seed 0. Sweep: `harvest_yield ∈ {0.1, 1, 10}`,
`resource_regen_rate ∈ {0.02, 1, 5}`, `impulse_magnitude ∈ {0.037, 0.12}`.
Three scripted policies:
- **greedy** — realistic: harvest while worthwhile, else move to richest neighbour.
- **form_then_rest** — harvest 120 steps, then REST (tests whether recovery is reachable).
- **stay** — always harvest (formation upper bound).

Metrics are reported **separately**, per review: formation (`maxM`, `frac M>0`, `frac M≥0.03`,
`frac M>0.1`), persistence (final-grid), recovery eligibility + recovery reward + hit-rate,
accessibility (`max M` at agent cell or 4 neighbours), and economics (recovery share of return).

## 2. Headline findings

**Formation vs recovery are decisively separate.** A policy that keeps interacting forms
memory and *observes* it, but never collects recovery reward; a policy that disengages does.

| Policy | yield | impulse | peak M | obs M max | recovery-eligible | recovery reward | recovery share |
|---|---|---|---|---|---|---|---|
| greedy | 0.1 | 0.037 | 0.171 | 0.171 | **0** | 0.0 | 0.00 |
| greedy | 0.1 | 0.12 | 1.177 | 1.177 | **0** | 0.0 | 0.00 |
| form_then_rest | 0.1 | 0.12 | 0.1945 | 0.1945 | **596 / 800** | **29.51** | **0.465** |
| form_then_rest | 1.0 | 0.12 | 0.1945 | 0.1945 | 596 / 800 | 29.51 | 0.121 |
| form_then_rest | 10.0 | 0.12 | 0.1945 | 0.1945 | 596 / 800 | 29.51 | 0.024–0.121 |
| form_then_rest | any | 0.037 | 0.0247 | 0.0247 | **0** | 0.0 | 0.00 |
| greedy | 10.0 | 0.037 | **0.000** | 0.000 | 0 | 0.0 | 0.00 |

Recovery hit-rate given the agent is on an `M>0.1` cell = **0.735** for `form_then_rest`
at impulse 0.12 (i.e. after cooldown, ~74% of memory-cell steps are recovery-eligible).

**The enablers, ranked:**

1. **Impulse magnitude — the dominant lever.** At the default `0.037`, even a rest-after-form
   policy only reaches `M≈0.025` (below the `0.03` marker) and collects **zero** recovery.
   At `0.12`, memory reaches `M≈0.19`, crosses `0.1`, and recovery fires across all yields.
2. **Harvest yield — controls the economics.** At `yield=0.1` recovery is **46.5%** of return;
   at `yield=10` it is only **2–12%**. So low yield makes memory economically non-trivial
   without touching any reward coefficient.
3. **Resource regen — inert in these regimes.** Every `regen ∈ {0.02, 1, 5}` row is identical
   for a given (yield, impulse). At low yield cells never deplete; at high yield agents leave
   before regen accumulates. This is a clean *bounded negative* for the regen dimension.

**The decisive behavioural prerequisite:** recovery needs `A<0.01`. Interacting with the cell
keeps `A` high, so **an exploit-while-harvesting policy can never trigger recovery** even when
memory is fully formed and visible (greedy: `obsM=1.18`, `recovery=0`). Functional memory here
requires *form → disengage/rest → benefit*. That is a genuine stigmergy signature, and it means
the original null result is double-gated: default impulse is below the formation threshold and
the default learning policy never disengages.

## 3. Bounded interpretation

Within the tested range (32×32, 2 agents, seed 0, 500 steps, three scripted policies):

- Memory **can** be made functionally reward-relevant through task configuration alone:
  `impulse ≈ 0.12`, `harvest_yield ≤ ~1`, with a policy that alternates interaction and rest.
- Under the default configuration (`impulse 0.037`, `yield 10`, greedy exploitation) memory is
  effectively inert — consistent with, and now explained by, the Stage C null result.
- `resource_regen_rate` is not a useful lever in these policy families.
- This establishes **exploitability by a scripted policy**, not that PPO will discover it.

Conclusions do **not** extend beyond the tested parameter range, grid, density, or policy
families. No claim of universal (in)compatibility is made.

## 4. What this sets up (Stage 1, now well-defined)

The clean, falsifiable next step is the one you specified: in the **impulse≈0.12, low-yield**
regime, compare a scripted policy that reads the *true* substrate fields against an otherwise
**identical** policy reading the **marginal-preserving sham permutation**, matched initial
states and decision rules. Measure recovery reward captured, memory-at-harvest, and spatial
harvest organisation (Moran's I, site concentration). The recovery window (hit-rate 0.735) is
exactly where spatial arrangement should matter if it matters at all.

Only if that shows a true-field advantage would short PPO screening (Stage 2) be justified —
and only in this regime, still treated as exploratory.

## 5. Caveats / not done

- One seed, one grid size, one density; scripted policies only.
- The `form_then_rest` policy is an existence proof of accessibility, not a claim about learned behaviour.
- `impulse_magnitude` is a task-forcing parameter; it changes the task dynamics, not the substrate
  equations. It is a legitimate task-config lever but must be recorded as such in any follow-up.
- No substrate change, no training, no calibration, no frozen-file edit was performed.
