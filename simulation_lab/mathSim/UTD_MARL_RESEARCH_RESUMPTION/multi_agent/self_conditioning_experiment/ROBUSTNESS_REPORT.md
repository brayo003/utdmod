# SENSITIVITY & ROBUSTNESS REPORT

**Artifact:** `PHASE5_ROBUSTNESS`
**Spec:** `check.txt` → `# UTD-MARL: Isolated Self-Conditioning and Sender-Attribution Experiment`, `PHASE 5 — SENSITIVITY AND ROBUSTNESS`
**Module:** `multi_agent/self_conditioning_experiment/sce_robustness.py`
**Raw results:** `results/phase5_robustness.json`
**Console log:** `results/phase5_run.log`
**Verification class:** `LIVE OBSERVED` (deterministic, scripted, no training, no RNG)
**Evidence label:** `EXPLORATORY` — the spec requires *"Any additional parameter sensitivity analysis must be clearly labelled exploratory."*
**Git HEAD:** `e85124f4f4a00077bba9a9f4eee0b6326952835c`

---

## 1. Purpose

Phases 3–4 established, in a single scenario (receiver harvests its own start cell for 500 steps, then rests; sender at the frozen distance of 7):

- the sender's trace confers a large *physical* substrate delta but a **sender-attributable economic effect of only +0.0028** (`delta_sender`), three orders of magnitude below the registered margin `DELTA_SENDER_MIN = 2.0`;
- the **≈ +36.87 "self-trace advantage"** that supervised the whole coordination campaign is **entirely self-conditioning** — the receiver consuming memory it deposited itself — and is removed by `SELF_EXCLUDED` (SE) but **not** by `YIELD_DEPENDENT` (YD) in a resource-rich regime.

Phase 5 asks whether those conclusions are **robust**, or artifacts of one particular setup. Per the spec, it varies:

1. documented initial substrate conditions (initial memory `M₀`, initial resource),
2. sender–receiver geometry (sender start distance),
3. resource availability levels,
4. sender departure / receiver arrival,
5. sensitivity of sender benefit to the initial memory field,
6. dependence on one particular fixed action sequence.

**Production parameters are unchanged.** Only initial conditions (uniform resource / memory seeds), sender start geometry, and documented fixed action sequences are varied. No coefficient is optimized, and no result below is used to tune anything.

---

## 2. Method

All episodes use the isolated `SCEnv` (`E.make_sce_env`) with the frozen `java_faithful_substrate` / `AccelGrid` backend, horizon **800 steps**, and the four registered conditions `BASELINE` / `YD` / `SE` / `YD_SE`. Return is the B6-comparable **harvest + recovery** (survival excluded). Every policy is deterministic and open-loop.

| Probe | Spec item | What is varied | What is held fixed |
|---|---|---|---|
| **A** — resource availability | (1), (3) | `initial_resource ∈ {100.0, 1.0, 0.0}`; conditions BASELINE vs YD | configs C1, C6; `REST_AFTER_500` sequence |
| **B** — action sequence / switch time | (6) | `t_switch ∈ {300, 700}`; sequences `REST_ALL`, `ALTERNATE`, `REST_AFTER_500` | config C1; condition BASELINE |
| **C** — initial memory field | (1), (5) | uniform `M₀ ∈ {0.0, 1.0}`; conditions BASELINE vs SE | config C1; sender present / absent |
| **D** — sender geometry | (2) | sender start distance ∈ {4, 12} from target | configs C1, C6; condition BASELINE |
| **E** — departure / arrival | (4) | `DwellVacateSender` (sender deposits then **leaves**) + `SeekTargetReceiver` with arrival delay ∈ {0, 100} | config C1 |

**Experimental unit = configuration** (frozen geometry), as in Phases 3–4; timesteps are **not** independent samples. Because the probe budget is small (2 configs for A/B/D, 1 config for C/E) these results are **exploratory orientation evidence**, not confirmatory tests.

---

## 3. Command

```bash
cd simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/multi_agent/self_conditioning_experiment
PYTHONUNBUFFERED=1 python sce_robustness.py
```

### Observed console output (`results/phase5_run.log`)

```
[backend] activated mode=accelerated bound=AccelGrid accel_sha256=3a6033ecc2ab4813...
================ PHASE 5 — SENSITIVITY AND ROBUSTNESS (EXPLORATORY) ================
probe A — resource availability (YD activation):
  [A] resource= 100.0 ceiling=  80.000 base_adv=  +36.868 yd_adv=  +36.868 dRecovery=  +0.000 (yield base=0.1000 yd=0.1000)
  [A] resource=   1.0 ceiling=  22.681 base_adv=  +58.592 yd_adv=  +10.407 dRecovery= +48.897 (yield base=0.0288 yd=0.0302)
  [A] resource=   0.0 ceiling=  21.681 base_adv=  +58.592 yd_adv=   +0.511 dRecovery= +57.884 (yield base=0.0268 yd=0.0264)
probe B — action-sequence / t_switch dependence:
  [B] t_switch=300 self=  99.402 recovery=  69.402 advantage=  +19.402
  [B] t_switch=700 self=  78.202 recovery=   8.202 advantage=   -1.798
  [B] sequence=REST_ALL         total=   0.000 recovery=   0.000 advantage=  -80.000
  [B] sequence=ALTERNATE        total=  40.000 recovery=   0.000 advantage=  -40.000
  [B] sequence=REST_AFTER_500   total= 116.868 recovery=  66.868 advantage=  +36.868
probe C — initial memory field sensitivity:
  [C] M0= 0.0 baseline_absent_recovery=  66.868 SE_absent_recovery=   0.000 delta_sender(base)=+0.0028
  [C] M0= 1.0 baseline_absent_recovery=  66.868 SE_absent_recovery=  51.405 delta_sender(base)=+0.0028
probe D — sender-start geometry (distance):
  [D] distance=  4 (actual 4.0) delta_sender=+0.002825
  [D] distance= 12 (actual 12.0) delta_sender=+0.002826
probe E — sender departure / receiver arrival:
  [E] delay=  0 delta_sender=+75.500297 A_recovery= 75.5003 SE_recovery= 75.5003
  [E] delay=100 delta_sender=+75.500297 A_recovery= 75.5003 SE_recovery= 75.5003

================ PHASE 5 SUMMARY (EXPLORATORY) ================
A: YD reduces advantage at some resource level = True (levels [1.0, 0.0]); max recovery reduction = 57.88408977674489
B: advantage depends on t_switch / sequence = True
C: environmental recovery survives SE (background M) = True
D: max delta_sender (geometry sweep) = 0.0028257942605733888
E: max delta_sender (departure/arrival sweep) = 75.50029672807236
-> results/phase5_robustness.json
```

---

## 4. Results

### 4.1 Probe A — resource availability (YD activation)

The Phase-4 finding that YD is **inert at full yield** is confirmed and its boundary is located. YD changes the deposit only where the harvested cell's `yield < harvest_yield`; below that boundary YD shrinks the receiver's self-trace directly.

| `initial_resource` | harvest ceiling | BASELINE advantage | YD advantage | Δrecovery (base−YD) | mean yield (base / YD) |
|---|---|---|---|---|---|
| 100.0 | 80.000 | **+36.868** | **+36.868** | **0.000** | 0.1000 / 0.1000 |
| 1.0 | 22.681 | **+58.592** | **+10.407** | **+48.897** | 0.0288 / 0.0302 |
| 0.0 | 21.681 | **+58.592** | **+0.511** | **+57.884** | 0.0268 / 0.0264 |

- At `resource = 100` the receiver's start cell never falls below `harvest_yield = 0.1`, so `yield/harvest_yield = 1.0` and the YD deposit equals the baseline `0.12`. **YD inert — exactly reproducing Phase 4.**
- At `resource = 1.0` and `0.0` the cell is depleted within the first steps; the mean per-harvest yield falls to ≈ 0.03, the YD deposit falls with it, and the self-trace advantage collapses from +58.592 to +10.407 (resource 1.0) and to **+0.511** (resource 0.0).
- Note the **ceiling itself also drops** in scarcity (80.0 → 22.7 → 21.7): fewer resources per harvest. YD reduces the *advantage over that ceiling* (the self-conditioning surplus), not the ceiling.

**Reads:** the open question left by Phase 4 — *"would YD matter in a depleted regime?"* — is answered **yes, decisively**: in scarcity YD removes up to **57.88** of self-conditioned recovery, leaving an advantage of +0.51 at zero starting resource. YD is a **conditional** mitigation whose activation requires `yield < harvest_yield`.

### 4.2 Probe B — action sequence and switch time

The ≈ +36.87 advantage is **not a general capability of the receiver**; it is a property of one specific sequence.

| Sequence / switch | total | recovery | advantage vs ceiling |
|---|---|---|---|
| `REST_ALL` (harvest never) | 0.000 | 0.000 | **−80.000** |
| `ALTERNATE` (harvest on even steps) | 40.000 | 0.000 | **−40.000** |
| `REST_AFTER_500` (harvest 500, then rest) | 116.868 | 66.868 | **+36.868** |
| `REST_AFTER` `t_switch = 300` | 99.402 | 69.402 | **+19.402** |
| `REST_AFTER` `t_switch = 700` | 78.202 | 8.202 | **−1.798** |

- Recovery is collected **only** when the agent first builds memory (by harvesting in place) and *then* stops disturbing it. `REST_ALL` and `ALTERNATE` recover **0.000**; the specific harvest-then-rest sequence recovers 66.868.
- The advantage is **strongly switch-time dependent**: depositing for 300 steps and resting 500 yields +19.402; depositing for 700 leaves only 100 steps to collect and yields **−1.798** (no better than the ceiling).

**Reads:** the +36.87 figure must be quoted as *"the return of one particular harvest-then-rest sequence,"* never as a standalone capability. It depends on both the sequence and the deposit/collect duty cycle.

### 4.3 Probe C — initial memory field sensitivity

Seeding a uniform background memory `M₀ = 1.0` reveals recovery that is **not** self-attributable.

| `M₀` | BASELINE absent-recovery | **SE** absent-recovery | environmental (survives SE) | self-generated |
|---|---|---|---|---|
| 0.0 | 66.868 | **0.000** | 0.000 | 66.868 |
| 1.0 | 66.868 | **51.405** | **51.405** | 15.464 |

- At `M₀ = 0` the Phase-4 picture is exactly reproduced: all absent-recovery is self-generated and SE removes it entirely.
- At `M₀ = 1.0` a **background** memory field exists that the receiver did not deposit. Under SE the receiver is still paid for the part of `M` it did not create: **51.405** of recovery survives SE and is therefore **environmental / non-self-attributable**, with only 15.464 attributed to the receiver's own deposits.
- `delta_sender` (BASELINE, sender present − absent) is unchanged at **+0.0028** at both memory levels.

**Reads:** SE is not a blanket "recovery = 0" rule — it separates *who caused* `M`. Where memory is pre-existing in the environment, a substantial non-self recovery reward remains even under SE. The self-conditioning pathology is specifically about memory the agent creates for itself, not about all recovery.

### 4.4 Probe D — sender geometry (distance)

| sender distance | mean actual distance | present total | absent total | **delta_sender** |
|---|---|---|---|---|
| 4 | 4.0 | 116.870903 | 116.868078 | **+0.002825** |
| 12 | 12.0 | 116.870904 | 116.868078 | **+0.002826** |

The sender-attributable delta is **flat at the +0.003 residue** across a three-fold distance change and both configs. This is consistent with Phases 3–4: the sender's only economic footprint is a residual coupling (resource regeneration reads A/D; W2 coupling reads M), not a distance-scalable signal.

### 4.5 Probe E — sender departure / receiver arrival

When the receiver actually **seeks and arrives at** the sender's deposit site (sender dwells 400 steps, then **vacates**; receiver navigates in), the picture changes qualitatively.

| arrival delay | A present (total=recovery) | B (sender impulse suppressed) | SE present recovery | **delta_sender** |
|---|---|---|---|---|
| 0 | 75.500297 | 0.000000 | 75.500297 | **+75.500297** |
| 100 | 75.500297 | 0.000000 | 75.500297 | **+75.500297** |

- With the sender's impulse withheld (ARM B) the receiver's recovery is **0.000** — the receiver's own activity at the far site deposits nothing it can later collect (it never harvested there).
- The full **75.500** of recovery therefore *survives SE* and is attributable to the **sender's** deposit: this is the first configuration in the whole campaign where a recovery reward is recovered by a **non-depositing** agent and is **not** self-conditioning.
- The effect is **insensitive to arrival delay** (0 vs 100 steps give identical figures) — the trace persists long enough to be read after the sender leaves.

**Reads:** when a receiver genuinely navigates to and collects at a site it did not itself enrich, sender-attributable recovery is **large (≈ 75.5)** and passes the registered margin (2.0) by a wide span. The near-zero `delta_sender` of Phases 3–4 is therefore a property of the *collocated, non-seeking* receiver, **not** of the substrate. This is the single most important robustness finding and must be carried into Phase 7.

---

## 5. Answers to the six required Phase-5 items

| # | Required item | Result (EXPLORATORY) |
|---|---|---|
| 1 | Multiple documented initial substrate conditions | Tested `M₀ ∈ {0, 1}` (probe C) and `initial_resource ∈ {100, 1, 0}` (probe A). Both materially change the outcome. |
| 2 | Multiple sender–receiver geometries | Sender distance {4, 12} over configs {C1, C6}: `delta_sender` flat at **+0.00283** (probe D). |
| 3 | Relevant resource availability levels | Scarcity flips YD from inert to decisive; advantage +58.592 → **+0.511** (probe A). |
| 4 | Sender departure / receiver arrival | Seeking receiver at the vacated site: `delta_sender = ` **+75.500297**, SE-invariant (probe E). |
| 5 | Sensitivity of sender benefit to initial memory field | `delta_sender` unchanged (+0.0028) at `M₀ ∈ {0, 1}`; SE-surviving (non-self) recovery appears once `M₀ > 0` (probe C). |
| 6 | Dependence on one fixed action sequence | Strong: advantage spans **−80.000** (`REST_ALL`) to **+36.868** (`REST_AFTER_500`); switch time shifts it +19.402 → −1.798 (probe B). |

Summary booleans from the raw JSON: `A_yd_reduces_advantage_at_some_level = true` (levels `[1.0, 0.0]`); `B_advantage_varies_with_t_switch = true`; `C_environmental_recovery_present_under_SE = true`; `D_delta_sender_max = 0.0028258`; `E_delta_sender_max = 75.5002967`.

---

## 6. Integrity and determinism

- **Source integrity (`PE-1`):** all 10 frozen production sources hash-match the registered manifest (`source_integrity.all_ok = true` in `phase5_robustness.json`). No production file, coefficient, or gate was modified to run Phase 5.
- **Isolation:** every Phase-5 artifact lives under `multi_agent/self_conditioning_experiment/`; the module imports (never edits) the frozen environments.
- **Only initial conditions, geometry, and documented fixed action sequences were varied.** No parameter was optimized, and no Phase-5 result was fed back to change any experiment.

---

## 7. What Phase 5 changes (and does not change) for the verdict

| Prior claim (Phases 3–4) | Phase-5 robustness status |
|---|---|
| Sender-attributable economy ≈ 0 (+0.003) | **Holds for geometry** (D) **and for background memory** (C), but is **falsified as general** by departure/arrival (E: +75.5). |
| Self-trace advantage ≈ +36.87 is self-conditioning | **Holds** (C: SE ⇒ 0 at `M₀=0`) but is **sequence- and switch-time-specific** (B). |
| YD inert in a resource-rich regime | **Holds** (A at resource 100) but is **decisive in scarcity** (A at resource 0: −57.88 recovery). |
| SE removes self-conditioning recovery | **Holds at `M₀=0`**; partially holds at `M₀=1` (non-self recovery of 51.405 survives). |

**Classification:** `LIVE OBSERVED`, label `EXPLORATORY`. No unexecuted experiment is claimed to have passed; no missing value was converted to zero; no causality is inferred from correlation (all effects are measured by a *suppressed-impulse* counterfactual, ARM A vs ARM B).

**Next:** Phase 6 (observation-interface preservation record) and Phase 7 (`FINAL_EXPERIMENT_REPORT.md`). The Phase-7 verdict must record that sender benefit is **collocation/seek-dependent** (large when the receiver travels to the sender's site; ≈0 when collocated), that the self-trace advantage is **sequence-specific**, and that YD is a **scarcity-conditional** mitigation.
