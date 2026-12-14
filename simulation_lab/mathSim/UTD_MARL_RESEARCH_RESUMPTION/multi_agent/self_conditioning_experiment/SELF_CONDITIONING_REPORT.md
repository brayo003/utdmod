# SELF-CONDITIONING DIAGNOSTIC REPORT

**Artifact:** `PHASE4_SELF_CONDITIONING_DIAGNOSTIC`
**Spec:** `check.txt` → `# UTD-MARL: Isolated Self-Conditioning and Sender-Attribution Experiment`, `PHASE 4 — SELF-CONDITIONING DIAGNOSTIC`
**Module:** `multi_agent/self_conditioning_experiment/sce_self_conditioning.py`
**Raw results:** `results/phase4_self_conditioning.json`
**Verification class:** `LIVE OBSERVED` (deterministic, scripted, no training, no RNG)
**Git HEAD:** `e85124f4f4a00077bba9a9f4eee0b6326952835c`

---

## 1. Purpose

Phase 3 established that the sender's trace confers a large *physical* substrate delta
(`Δ_sender = +34.97`) but **no net economic advantage** once the receiver's own local harvesting is
priced in. The prior B6 Trace-Transfer campaign reported the reason: the production recovery reward
is exploitable by a **lone agent with no sender at all**. A receiver that harvests its own start cell
and then rests earns a return of **≈ 116.87**, i.e. a **+36.87** "self-trace advantage" over the
harvest-only ceiling of 80.0 (`B6_TRACE_TRANSFER_REPORT.md` §3, §5).

Phase 4 asks, with evidence rather than assumption:

> **Does `YIELD_DEPENDENT` (YD) and/or `SELF_EXCLUDED` (SE) remove the self-conditioning advantage?
> Specifically, does the previously reported self-trace advantage of ≈ 36.87 disappear, decrease, or
> remain? Do not assume that it must disappear.**

---

## 2. Reproduction target and method

The no-sender receiver experiment is reproduced exactly as in the **B6 corrected Gate E** harness
(`b6_trace_transfer_v1/b6_gate_e_corrected.py`):

| Element | Value (identical to B6 Gate E) |
|---|---|
| Receiver policy | privileged `RestAfter(500)`: **HARVEST in place for the first 500 steps, then REST** |
| No-sender control | `RestSender` — RESTS the whole episode (**no impulse, no resource depletion**) |
| Sender arm (A) | `DwellThenRestSender(target, t_dwell=400)` — walks axis-first to the target, harvests 400, then rests on it |
| Return definition | **harvest + recovery** (survival excluded, per B6 `run_b6_episode`) — the "b6-comparable" return |
| Horizon | 800 steps |

Three scenarios are run for each of the 8 frozen configurations, **each under all four conditions**
(`BASELINE`, `YD`, `SE`, `YD_SE`):

- `NO_SENDER_SELF_TRACE` — RestSender + RestAfter(500) → *the ≈116.87 no-sender return*.
- `NO_SENDER_LOCAL` — RestSender + R0 (harvest every step) → *the 80.0 ceiling*.
- `SENDER_PRESENT` — DwellThenRestSender + RestAfter(500) → *arm A, to price the sender contribution*.

**Experimental unit = configuration** (8 frozen geometries). Timesteps are **not** independent
samples. All policies are deterministic and open-loop (depend only on `t` and positions), so the
switches cannot alter any action; this is verified below by identical trajectory fingerprints across
the four conditions.

---

## 3. Command

```bash
cd simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/multi_agent/self_conditioning_experiment
python sce_self_conditioning.py
```

### Observed console output

```
[backend] activated mode=accelerated bound=AccelGrid accel_sha256=3a6033ecc2ab4813...

================ PHASE 4 — SELF-CONDITIONING DIAGNOSTIC ================
reproduction target: b6 no-sender RestAfter(500) return ~116.87, ceiling 80.0, self-trace advantage ~+36.87

cond     selfTrace(b6)    R0(b6)  advantage   harvest   recovery
BASELINE      116.8683   80.0000   +36.8683   50.0000    66.8683
YD            116.8683   80.0000   +36.8683   50.0000    66.8683
SE             50.0000   80.0000   -30.0000   50.0000     0.0000
YD_SE          50.0000   80.0000   -30.0000   50.0000     0.0000

canonical recovery attribution (trajectory-invariant; from the SE run):
  NO_SENDER_SELF_TRACE recovery_full=  66.8683  self_attributable=  66.8683  sender_attributable=   0.0000
  NO_SENDER_LOCAL      recovery_full=   0.0000  self_attributable=   0.0000  sender_attributable=   0.0000
  SENDER_PRESENT       recovery_full=  66.8712  self_attributable=  66.8712  sender_attributable=   0.0000

b6 sender-caused delta reproduction (sender-present minus no-sender, b6-comparable):
  BASELINE delta_sender = +0.002826
  YD       delta_sender = +0.002826
  SE       delta_sender = +0.000000
  YD_SE    delta_sender = +0.000000

YD  removes advantage = False   reduces = False
SE  removes advantage = True    reduces = True
YD_SE removes advantage = True
```

---

## 4. Results

### 4.1 Reproduction fidelity

The B6 corrected-Gate-E figures are reproduced to within numerical residue:

| Quantity | B6 reported | Phase 4 measured |
|---|---|---|
| No-sender return (arm B, RestAfter(500)) | 116.868 – 116.869 | **116.8681 – 116.8687** |
| Sender-present return (arm A, RestAfter(500)) | 116.871 – 116.872 | **116.8709 – 116.8715** |
| Harvest-only ceiling (R0) | 80.0 | **80.0000** (exactly, all configs, all conditions) |
| Sender-caused delta (A − B) | +0.003 in 8/8 | **+0.002826 in 8/8** |
| Self-trace advantage over ceiling | +36.87 | **+36.8683** |

### 4.2 No-sender self-trace return under all four conditions

Per-configuration totals (harvest + recovery, 800 steps):

| Condition | C1 | C2 | C3 | C4 | C5 | C6 | C7 | C8 | mean |
|---|---|---|---|---|---|---|---|---|---|
| `BASELINE` | 116.8681 | 116.8681 | 116.8687 | 116.8687 | 116.8681 | 116.8681 | 116.8681 | 116.8687 | **116.8683** |
| `YD` | 116.8681 | 116.8681 | 116.8687 | 116.8687 | 116.8681 | 116.8681 | 116.8681 | 116.8687 | **116.8683** |
| `SE` | 50.0000 | 50.0000 | 50.0000 | 50.0000 | 50.0000 | 50.0000 | 50.0000 | 50.0000 | **50.0000** |
| `YD_SE` | 50.0000 | 50.0000 | 50.0000 | 50.0000 | 50.0000 | 50.0000 | 50.0000 | 50.0000 | **50.0000** |

Decomposition (means): harvest = **50.0000** (500 steps × 0.1 yield) in **every** condition;
recovery = **66.8683** under `BASELINE`/`YD` and **0.0000** under `SE`/`YD_SE`.

### 4.3 Self-trace advantage (self-trace return − harvest ceiling)

| Condition | self-trace | ceiling | **advantage** | vs BASELINE |
|---|---|---|---|---|
| `BASELINE` | 116.8683 | 80.0000 | **+36.8683** | — |
| `YD` | 116.8683 | 80.0000 | **+36.8683** | **0.0000** |
| `SE` | 50.0000 | 80.0000 | **−30.0000** | −66.8683 |
| `YD_SE` | 50.0000 | 80.0000 | **−30.0000** | −66.8683 |

### 4.4 Recovery attribution (trajectory-invariant; measured under SE)

| Scenario | recovery_full | self-attributable | sender-attributable |
|---|---|---|---|
| `NO_SENDER_SELF_TRACE` | 66.8683 | **66.8683** | 0.0000 |
| `NO_SENDER_LOCAL` | 0.0000 | 0.0000 | 0.0000 |
| `SENDER_PRESENT` | 66.8712 | **66.8712** | 2.9 × 10⁻⁹ (≈ 0) |

Even with the sender physically present and having deposited a trace at the target, essentially
**all** of the receiver's recovery is attributable to the receiver's **own** deposits; the
sender-attributable fraction is ~3 × 10⁻⁹ (floating-point residue of the sender's distant
footprint). This is the same +0.003-scale residue B6 reported.

---

## 5. Answers to the registered Phase-4 questions

**1. Does YIELD_DEPENDENT (YD) reduce the self-conditioning advantage?**
**No — not at all** (advantage 36.8683 → 36.8683, change exactly 0.0). Under this scenario the
receiver harvests a **resource-rich** start cell (`initial_resource = 100`, drain ≈ 0.08/step over
500 steps → the cell never falls below `harvest_yield`). With full yield, `yield / harvest_yield =
1.0`, so the YD deposit is `0.12 × 1.0 = 0.12` — **identical to baseline**. YD only changes
deposition when `yield < harvest_yield` (a depleted cell); that condition never arises here. (This is
the phase-2 D3 result: "YD == BASELINE at full yield".)

**2. Does SELF_EXCLUDED (SE) reduce the self-conditioning advantage?**
**Yes — it removes it entirely.** The no-sender self-trace return collapses from **116.8683** to
**50.0000** (harvest only); recovery goes 66.8683 → **0.0000**; the advantage flips from **+36.87**
to **−30.00** (the RestAfter strategy is now strictly worse than simply harvesting every step).

**3. Does the previously reported self-trace advantage of ≈ 36.87 disappear, decrease, or remain?**
It **disappears** under SE and **remains unchanged** under YD. It is a property of the **reward
function**, not of the deposition rule (see §6).

---

## 6. Why the recovery reward arises (substrate dynamics + reward implementation)

The ≈66.87 of recovery is **not** an environmental contribution — it is the receiver consuming
**memory it deposited itself**:

1. **Deposition.** Each HARVEST writes `impulse_magnitude = 0.12` into the cell's external-input /
   impulse channel (`sce_env.step` step 2). This is the *sole* impulse source on the grid (phase-2
   test D7). The receiver HARVESTs its own start cell 500 times in place.
2. **Storage.** `Grid.integrate` evolves that impulse into the substrate **memory field `M`** at the
   receiver's cell. Because the receiver stays on the cell, `M` accumulates locally.
3. **Gate & reward.** From step 500 the receiver RESTS. The production recovery gate opens when
   `A < 0.01 ∧ M > 0.1` (activation having decayed, memory persisting), and the reward becomes
   `r_recovery = 0.3 · M` per step. Summed over the eligible window this is **66.8683**
   (`recovery_eligible_steps = 217` for C1; mean M over the window ≈ 1.03).
4. **Self-attribution.** Under SE the environment evolves the matched counterfactual `M_{-i}` with
   the receiver's **own** impulses withheld; for a lone receiver that counterfactual is ≈ 0, so
   `self_attributable = 0.3 · M_shared = recovery_full` and `r_recovery_SE = 0`. The two extremes
   (sole depositor ⇒ all self; never-depositor ⇒ none self) are the exact algebraic signature
   confirmed by phase-2 R1/R3.

**Consequence.** `r_recovery = 0.3·M` is a *creator-agnostic, cell-local* function of `M`. When the
same agent both deposits `M` (via HARVEST) and collects against it (via the recovery gate), recovery
is **self-generated**. YD does not touch this loop because the receiver's harvests are fully
productive; only SE—which changes *who may be paid* for `M`—breaks it.

---

## 7. Determinism, integrity and documented confounds

- **Source integrity (`PE-1`):** all 10 frozen production sources hash-match the registered manifest
  (`source_integrity.all_ok = true`); none was modified to run phase 4.
- **Determinism / matched trajectories:** the receiver-trajectory fingerprint is **identical across
  all four conditions** for every scenario (`NO_SENDER_SELF_TRACE` = `b84e1b6308b6e416`,
  `NO_SENDER_LOCAL` = `37c1125625359c09`, `SENDER_PRESENT` = `b84e1b6308b6e416`). The switches do not
  move an agent, so the SE-run attribution is valid for the identical trajectory under every
  condition (this is why the canonical attribution in §4.4 is reported once per scenario).
- **Attribution scope:** the environment computes `self_attributable_recovery` only under SE
  (`attribution_computed_in_this_mode = false` elsewhere); the per-condition JSON field is `0.0` in
  non-SE modes **by construction**, not a measurement. The report therefore derives the canonical
  split from the SE run.
- **Documented confound (carried from phase 3):** ARM A vs ARM B are matched on movement, occupancy,
  collision, actions and timing, but NOT resource-identical (regeneration reads A/D; W2 coupling
  reads M). The `+0.002826` sender-caused delta is the residue of that footprint. It is 3 orders of
  magnitude below the phase-3 practical margin (2.0) and is not an economic effect.

---

## 8. Verdict

| Phase-4 question | Result |
|---|---|
| No-sender ≈116.87 return reproduced? | **YES** — 116.8683 (b6: 116.868–116.869) |
| 80.0 ceiling reproduced? | **YES** — exactly 80.0000 |
| Self-trace advantage ≈ +36.87 reproduced? | **YES** — +36.8683 |
| YD removes the advantage? | **NO** (0.0 change; YD inert at full yield) |
| SE removes the advantage? | **YES** (116.8683 → 50.0000; advantage +36.87 → −30.00) |
| Remaining recovery under SE (no-sender)? | **NONE** (0.0000); self-attributable 66.8683 excluded |
| Sender-attributable recovery (sender present)? | **≈ 0** (2.9 × 10⁻⁹) |

**Classification:** `LIVE OBSERVED` (all figures are deterministic scripted-run measurements).
No unexecuted experiment is claimed to have passed; no missing value was converted to zero.

**Implication for the central hypothesis.** The ≈36.87 "advantage" that motivated the coordination
campaign is **entirely self-conditioning**: it is the receiver harvesting its own trace, and it is
removed by `SELF_EXCLUDED` (a reward-attribution change) but **not** by `YIELD_DEPENDENT` (a
deposition change) in a resource-rich regime. Therefore any future coordination experiment that keeps
the existing recovery reward will continue to observe the self-trace strategy dominating all
sender-mediated information.

**Next:** Phase 5 (sensitivity/robustness, exploratory) and Phase 7 (`FINAL_EXPERIMENT_REPORT.md`).
