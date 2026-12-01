# Decisive M-Mediated Cross-Agent Causality Experiment Report

**Date**: 2026-12-01  
**Commit**: `78c0776fe36ce736ce27bc8e64c326c9a2dda605`  
**Evidence root**: `simulation_lab/mathSim/MILESTONE_9/decisive_m_experiment/`  
**Outcome classification**: **D** — Agent B is influenced, but M is not causal

---

## 1. Executive conclusion

Six consecutive HARVEST impulses on the frozen Python **V0_PRODUCTION** transition pipeline **do form nonzero M** (≈2.82×10⁻⁵ at the formation step). M **persists and continues to grow** while pre-step A remains above 0.02. Agent B **does encounter** that state, including M in the observation vector.

However, **M-ablation does not remove the treatment–control differences** between 6-harvest and 5-harvest preparations. Those differences are carried by non-M confounds (A, D, B, resource). M-specific effects on Agent B’s reward are **exactly zero**; M-specific transition effects are ≲2×10⁻⁵, below the prior experimental floor of 10⁻⁴.

**Therefore the existing V0 substrate has not demonstrated functional M-mediated cross-agent environmental memory under the tested conditions.** The failed link is **M → actionable consequence**, not M formation.

This verifies the **MARL-frozen Python V0_PRODUCTION** path (`utd_substrate_sim.step` + `UTDParallelEnv`). It is **not** a Minecraft/Java runtime verification: Java multiplies formation by a 10s+5s `memoryFormationGate` absent from the Python freeze.

---

## 2. Exact source implementation map

| Item | Location |
|------|----------|
| Authoritative executable for this experiment | `simulation_lab/utd_substrate_sim.py` (`step`, `make_params`) + `simulation_lab/mathSim/utd_marl_env.py` (`UTDParallelEnv`) |
| Freeze declaration | `simulation_lab/mathSim/MARL_SIMULATOR_FREEZE.md` (V0_PRODUCTION frozen for MARL) |
| Java production (not executed) | `src/main/java/com/utdmod/tension/FieldDerivative.java`, `SubstrateState.java`, `ParameterSet.java` |

### Transition / M formation (Python)

- **Function**: `step()` in `utd_substrate_sim.py` (~L208–338)
- **Threshold**: `memoryFormationThreshold = 0.02` (`Params`, ~L77)
- **Gate input**: **pre-step A** (double-buffer): `activationDrive = max(0, A - 0.02)`; formation iff `activationDrive > 0` (~L240–247)
- **M update**: `dM = saturation + forgetting`; `formation = 0.02 * normDrive * depthMod` (~L238–254)
- **Clamp**: Euler then clamp to [0, clampMax] / S to [0,1] (~L327–338)

### Env pipeline (`utd_marl_env.py`)

| Stage | Function | Lines (approx.) |
|-------|----------|-----------------|
| Parallel step order | `UTDParallelEnv.step` | ~344–426 |
| HARVEST / REST | `_apply_actions_resources` | ~507–519; HARVEST adds `impulse_magnitude` (0.042) |
| Substrate + transport | `_step_substrate` | ~594–648: consume external → `step()` → add transport drive → swap buffer |
| Rewards | `_compute_rewards_after_substrate` | ~523–592; recovery if `A<0.01 ∧ M>0.1` |
| Observations | `_get_obs` | ~772–796; local `[A,M,D,B,S,resource]` + neighbors + pos |

### Shared state / timing

- Agents share one grid of `ChunkState`; no per-agent substrate copy.
- Both agents act in the same PettingZoo step; one shared substrate tick after summed impulses.
- Within a step, double-buffer prevents mid-step visibility; **across steps**, B sees A’s committed state.

### Java discrepancy (limitation)

- `SubstrateState.applyUnifiedFieldStep` (~L244–251): qualifies A≥0.02 for `memoryQualificationSeconds=10` then ramps over `memoryFormationRampSeconds=5`.
- Formation in `FieldDerivative.computeUnified` is multiplied by `memoryFormationGate`.
- Python V0 has **no** timer/gate — immediate formation when pre-step A>0.02.
- **Claim scope**: Python MARL freeze only. Six-harvest M in Python does **not** prove Java M without sustained qualification.

Full machine-readable map: `decisive_m_experiment/raw/source_map.json`.

---

## 3. Phase 1 — Five vs six harvest threshold event

Single-cell authoritative `step()`; external=0.042; clean zeros; no coefficient changes.

| Harvest | A_pre | A_post | Formation? | M_post |
|--------:|------:|-------:|:----------:|-------:|
| 1 | 0.00000000 | 0.00441000 | no | 0 |
| 2 | 0.00441000 | 0.00875307 | no | 0 |
| 3 | 0.00875307 | 0.01303215 | no | 0 |
| 4 | 0.01303215 | 0.01725004 | no | 0 |
| 5 | **0.01725004** | **0.02140937** | **no** | **0** |
| 6 | **0.02140937** | 0.02551264 | **yes** | **2.82186221e-05** |

**Empirical answers**

1. Five harvests **fail** to activate M.  
2. Six harvests **activate** M.  
3. Reported pre-step A values **reproduce** (≈0.01725 / ≈0.02141).  
4. Resulting M is **nonzero** (≈2.82×10⁻⁵).  
5. Persistence tested in Phase 2 (survives).

Raw: `raw/phase1_threshold.json`.

---

## 4. Phase 2 — M persistence

After six harvests: A≈0.02551, M≈2.82×10⁻⁵, D≈0.00470.

During REST (external=0), **A remains >0.02**, so formation **continues**:

| After | A | M | D |
|------|--:|--:|--:|
| 0 REST | 0.02551 | 2.82e-05 | 0.00470 |
| 5 REST | 0.02352 | **4.99e-04** | 0.01355 |
| 50 REST | (see raw) | **still >0 and larger** | grows then slow decay |

**Conclusion**: Not a persistence failure. M survives and grows while A stays above threshold. No artificial M injection.

Raw: `raw/phase2_persistence.json`.

---

## 5. Phase 3 — Treatment, control, M-ablation

### Protocol (identical timing across conditions)

Grid 4×4, 2 agents, V0_PRODUCTION, `terminate_on_depletion=False` (episode length only).  
Agent A = `agent_0` at (0,2); Agent B = `agent_1` at (2,2); target chunk (0,2).

1. A: HARVEST × N (N=6 treatment / 5 control / 0 baseline); B: REST  
2. A: MOVE_N × 2 → (0,0); B: REST × 2  
3. Both REST × τ (τ ∈ {0,5,10})  
4. B: MOVE_W × 2 → (0,2); A: REST × 2  
5. Optional harness interventions (not production edits)  
6. B: HARVEST; A: REST  

Seeds `{0,1,2,3,4}` — dynamics deterministic; all seeds identical (variance = 0).

### Conditions

| Condition | Preparation | Intervention before B harvest |
|-----------|-------------|-------------------------------|
| Treatment | 6× HARVEST | none |
| Control-5 | 5× HARVEST | none |
| Control-0 | 0× HARVEST | none |
| M-ablation | 6× HARVEST | set target **M=0** only; keep A,D,B,S,resource |
| Resource-matched | 6 vs 5 | equalize resource to control level |

### Control contamination (important)

After five harvests, A_post≈0.02141>0.02. During departure/REST ticks, pre-step A stays above threshold, so **M also forms in the 5-harvest control**. At τ=5 exposure, control M≈6.95×10⁻⁵. Five-harvest is **not** a pure M=0 control once any delay elapses. M-ablation is the clean M isolator.

---

## 6. Phase 4 — Causal chain measurements (τ=5, seed 0; all seeds identical)

### Exposure state at Agent B’s harvest

| Variable | Treatment | Control-5 | TC diff | M-ablation |
|----------|----------:|----------:|--------:|-----------:|
| A | 0.02186 | 0.01840 | 0.00345 | 0.02186 |
| M | 0.000718 | 0.0000695 | 0.000648 | **0** |
| D | 0.02005 | 0.01613 | 0.00392 | 0.02005 |
| B | 0.01365 | 0.01091 | 0.00273 | 0.01365 |
| S | ~5.7e-5 | ~5.3e-5 | ~4.5e-6 | ~5.7e-5 |
| resource | 40.29 | 50.27 | **−9.98** | 40.29 |

### Agent B HARVEST transition / reward

| Comparison | reward TC | max ‖Δstate TC‖ | notes |
|------------|----------:|----------------:|-------|
| Treatment vs Control-5 | **−1.20×10⁻⁴** | 2.40×10⁻⁴ (D) | mainly degradation penalty from larger ΔD |
| M-ablation vs Control-5 | **−1.20×10⁻⁴** | 2.39×10⁻⁴ (D) | **same as treatment** |
| Treatment vs M-ablation | **0** | 2.14×10⁻⁵ (B) | reward identical; tiny coupling only |
| Resource-matched 6 vs 5 | −1.20×10⁻⁴ | 2.40×10⁻⁴ | resource confound removed; A/D/B remain |

Reward components (treatment vs M-ablation): all **0** except negligible degradation (~10⁻⁷). Recovery bonus never fires (needs M>0.1).

### Observation

- Treatment vs M-ablation: max |obs TC| = **ΔM ≈ 7.18×10⁻⁴** (local M channel only).  
- Non-M observation channels: **0** under ablation.  
- Treatment vs Control-5: dominated by resource (~10) and A/D/B differences — **not M-specific**.

Raw/processed: `raw/phase3_paired_trials.json`, `raw/phase4_aggregates.json`, `processed/summary.json`.

---

## 7. Numerical sensitivity and detection threshold

| Quantity | Value |
|----------|------:|
| float32 eps | ≈1.19×10⁻⁷ |
| float64 eps | ≈2.22×10⁻¹⁶ |
| Paired identical-run max |diff| | **0** (deterministic) |
| float32 quantization error on M≈2.8e-5 | ≪10⁻⁹ |
| Prior report floor 0.0001 | **experimental**, **not** a float32 precision limit |
| Operational floor here | max(paired noise, 10×float32 eps, 10⁻¹²) ≈ 10⁻¹² |

**Interpretation rule used**: differences that are real in float64 but **<10⁻⁴** are reported numerically and treated as **below the prior experimental detection floor** unless they are the M observation channel itself (which exceeds 10⁻⁴). Reward M-specific effect = 0; transition M-specific max ≈2×10⁻⁵ **< 10⁻⁴**.

Raw: `raw/numerical_sensitivity.json`.

---

## 8. Reproducibility

```bash
simulation_lab/mathSim/.venv-utd-marl/bin/python \
  simulation_lab/mathSim/MILESTONE_9/decisive_m_experiment/scripts/run_decisive_m_experiment.py
```

Then apply corrected decision logic in `processed/corrected_decision.json` (Outcome D).

| Artifact | Role |
|----------|------|
| `scripts/run_decisive_m_experiment.py` | Full harness |
| `raw/*` | Unprocessed per-phase records |
| `processed/summary.json` | Aggregated summary |
| `processed/corrected_decision.json` | Final classification rationale |
| `manifest.json` | Commit, paths, SHA-256 hashes |

Null and near-null M-ablation results are retained; no selective trial dropping.

---

## 9. Limitations and unresolved issues

1. **Java gate not executed** — production Minecraft qualification/ramp not tested.  
2. **5-harvest control contaminates with M** once A_post>0.02 and delay ticks run.  
3. **6 vs 5 confounds** A/D/B/resource; only ablation isolates M.  
4. **Obs includes M directly** — seeing M≠0 is information presence, not proof of useful coupling.  
5. **Recovery pathway** (M>0.1) unreachable at observed M (~10⁻³).  
6. Single probe action (B HARVEST); other B policies not tested.  
7. Initial auto-label briefly over-called Outcome E; corrected via ablation criterion 5 (see `corrected_decision.json`).

---

## 10. Final outcome classification: **D**

| Criterion | Result |
|-----------|--------|
| M forms via production-aligned transition | **Yes** (six harvests) |
| M persists to B | **Yes** (grows while A>0.02) |
| B exposed | **Yes** |
| Reproducible TC difference (6 vs 5) | **Yes** (A/D/B/resource/reward) |
| Difference removed/reduced by M-ablation | **No** (reward TC unchanged under ablation) |
| Effect unexplained by non-M confounds | **No** |

**Outcome D**: environmental differences exist, but they are **not M-mediated causality**.

Not Outcome A (M does form). Not B (M persists). Not C (TC differences exist). Not E (ablation fails criterion 5 for actionable TC effects).

---

## 11. Research decision (required answers)

1. **Does V0_PRODUCTION form M after six consecutive harvests?**  
   **Yes**, in the frozen Python pipeline (M≈2.82×10⁻⁵ at formation; larger after continued above-threshold ticks).

2. **Does M persist after Agent A stops interacting?**  
   **Yes**; it grows while A remains >0.02.

3. **Does Agent B encounter the resulting state?**  
   **Yes**, including nonzero M in chunk state and observations.

4. **Does Agent B’s behaviour or outcome measurably change?**  
   **Yes vs 5-harvest / 0-harvest**, via non-M state (especially resource and D-linked degradation). **No** change in reward attributable to M.

5. **Is the observed effect specifically dependent on M?**  
   **No.** M-ablation leaves treatment–control reward/transition gaps intact.

6. **Has V0 demonstrated functional cross-agent environmental memory?**  
   **No** (not as an M-mediated causal pathway under these tests).

7. **Single next research decision justified by the evidence?**  
   **Close the M-threshold question as: formation works in Python V0; M→consequence coupling does not yield actionable cross-agent influence under the tested probe.** Do not treat six-harvest M as validation of functional stigmergy. Do not launch a learning experiment on this pathway on the strength of these data. Do not declare all of UTD/MARL invalid — only this M-mediated causal claim fails. Any further work must target a **different failed link or regime**, not re-document the six-harvest arithmetic.

---

## Evidence index

```
simulation_lab/mathSim/MILESTONE_9/
  DECISIVE_M_MEDIATED_CROSS_AGENT_EXPERIMENT_REPORT.md   ← this file
  decisive_m_experiment/
    manifest.json
    scripts/run_decisive_m_experiment.py
    raw/source_map.json
    raw/phase1_threshold.json
    raw/phase2_persistence.json
    raw/phase3_paired_trials.json
    raw/phase4_aggregates.json
    raw/numerical_sensitivity.json
    processed/summary.json
    processed/corrected_decision.json
```
