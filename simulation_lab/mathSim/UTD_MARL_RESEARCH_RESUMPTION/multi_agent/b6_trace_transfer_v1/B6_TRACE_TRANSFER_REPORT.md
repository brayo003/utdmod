# B6 Trace Transfer v1 — Final Report

**Registered experiment:** `multi_agent/b6_trace_transfer_v1/` (spec: `B6_TRACE_TRANSFER_SPEC.md` / `.json`, source manifest: `source_hash_manifest.json`).
**Decision:** **INFEASIBLE** under the registered stop rule (Gate E failed). Receiver training (Stages 4–5) was **not** executed.
**Date:** 2026-12-13. All code and artifacts live exclusively inside this directory; frozen sources verified unchanged before and after execution (`B6_TRACE_TRANSFER_INTEGRITY.json`, 13/13 sources).

---

## 1. What was run

| Stage | Artifact | Outcome |
|---|---|---|
| 0/1 Integrity + registration | `source_hash_manifest.json`, spec files | 13/13 source hashes verified |
| 2 Fidelity / harness audit | `b6_gate_e_diagnostic.py`, `gate_e_diagnostic.json` | two harness defects found (below) |
| 3 Feasibility gate (original) | handover run | FAIL: E=48.4 vs B=80.0, eligible steps 0 — **superseded** |
| 3 Feasibility gate (corrected) | `b6_gate_e_corrected.py`, `gate_e_corrected.json` | FAIL: sender-caused oracle delta **+0.0028** (threshold ≥ 5.0) |
| 4/5 Receiver training / evaluation | — | not run (stop rule) |

Raw numbers: `B6_TRACE_TRANSFER_RAW_RESULTS.json`. Decision record: `B6_TRACE_TRANSFER_DECISION.json`.

## 2. Diagnosis of the original Gate E failure

The handover failure (R3 privileged oracle total 48.4 vs no-sender baseline 80.0, zero eligible steps, despite `M_at_target_final = 0.7041`) had three causes, established by the instrumented single-config run (`gate_e_diagnostic.json`):

1. **Oracle latch defect.** `R3EconomicBound._choose` runs once at `t_ready=484` and selects the argmax of `0.3·M` among cells with `A < 0.01` **at that instant**. The target cell's activation had not yet decayed below 0.01, so R3 latched onto a weak neighbour cell (15,17) whose M (~0.05) fell below the 0.1 recovery gate almost immediately; R3 then rested there permanently. The observed total decomposes exactly as 0.1 × 484 harvest steps = 48.4 with zero recovery.
2. **Sender placement defect.** The first `b6_common.run_b6_episode` placed the sender directly on the target, whereas the registered V2 schedule starts the sender at `CENTER=(16,16)` and walks axis-first before dwelling. Corrected inside this directory.
3. **Occupancy structure.** The `DwellThenRestSender` rests on the target cell for the remainder of the episode, and the env's collision rule (`ma_env.step`, simultaneous movement, collision → stay put) makes co-location impossible. The only cell where the sender trace beats harvesting is therefore uncollectable by **any** receiver, learned or privileged.

## 3. Corrected Gate E

The registered contrast (R3-with-sender vs R0-harvest-baseline-without-sender) conflates two pathways. The instrumented run showed that the production recovery reward is exploitable with **no sender at all**: a receiver that HARVESTs its own start cell for ~500 steps then RESTs builds self-trace M ≈ 0.95 and earns ≈ 116.9 vs the 80.0 harvest ceiling (+36.9; probe sweep t_switch ∈ {200,…,600} in `gate_e_diagnostic.json`). Any oracle-vs-R0 delta therefore measures the self-trace, not the sender trace.

The causally matched gate is `oracle(arm A, sender present) − oracle(arm B, RestSender, no footprint)` with the same privileged `RestAfter(500)` receiver, matched configs, seed, and V2-faithful sender start. Results across all 8 registered configurations (`gate_e_corrected.json`):

- oracle A totals: 116.871–116.872; oracle B totals: 116.868–116.869.
- sender-caused delta: **+0.003 in 8/8 configs** (numerical residue of the sender's distant footprint), vs the registered threshold mean ≥ 5.0 and ≥ 5/8 positive configs. **Gate E: FAIL.**
- R0 baselines are exactly 80.0 in both arms (pure harvest ceiling).
- Collectable sender-trace cells (target's four neighbours) reach M ≈ 0.136, i.e. recovery 0.0409/step, strictly dominated by ordinary harvest at 0.1/step. The target cell itself would yield 0.3 × 0.7041 = 0.2112/step but is occupied by the resting sender.

## 4. Answers to the registered report questions

1. **Did the sender create an eligible trace?** Yes. Target cell ends at A = 0.0, M = 0.7041 (eligible for ~316 steps); grid-wide eligible cells reach 10; target neighbours end eligible at M ≈ 0.136 (`gate_e_diagnostic.json`, `gate_e_corrected.json` per-config `target_final` / `target_neighbours_final`). H1 supported.
2. **Was one eligible cell economically sufficient?** No. Sufficiency fails not because of cell count but because (i) the single high-rate cell is the sender's own resting position and cannot be occupied, and (ii) every collectable trace cell's recovery rate (0.0409/step) is below the harvest rate the receiver would forgo (0.1/step). The privileged sender-caused increment is +0.0028 ≪ 5.0.
3. **Could a privileged receiver exploit the sender trace?** No. The corrected privileged comparison shows the optimal receiver policy is identical with and without the sender (116.87 vs 116.87); the sender's trace adds nothing the receiver cannot obtain better by itself.
4. **Could a local-observation receiver discover the trace?** Not tested, per the registered stop rule. Structurally moot: a receiver with strictly less information than the privileged oracle cannot extract a sender-caused advantage that the oracle itself cannot.
5. **Did a learned receiver outperform the matched controls?** Not tested (stop rule; no receiver training was run or claimed).
6. **Did removing the sender's footprint remove the advantage?** There was no sender-caused advantage to remove. The only observed advantage (+36.87 over ceiling) is the receiver **self-trace**, present identically in the no-sender arm (`delta_self_trace_B` per config in the raw results).
7. **Did the result depend on spatially organised substrate information?** Not established. The exploitable signal is a purely temporal self-state (own-cell harvest history → own-cell M), not the sender's spatial footprint. H5 untested.
8. **What remains untested?** (a) learned sender acquisition of trace-producing behaviour; (b) learned two-agent coordination under any reward structure; (c) any task regime in which sender-trace information is not strictly dominated — in particular resource-scarcity regimes where the W2 (M → regeneration) and D-inhibition pathways become economically binding. The present verdict is bounded to the registered production task, reward, and V2 sender schedule.

## 5. Ancillary registered finding: self-trace dominance

The production recovery reward `0.3·M [A<0.01 ∧ M>0.1]` is satisfied by a lone agent's own harvest-then-rest cycle. Evidence: arm-B `RestAfter` probes (totals 69.4 / 99.4 / 115.5 / 116.9 / 104.0 for t_switch 200/300/400/500/600, final self-cell M 0.26–1.19, eligible steps up to 518) and the corrected-gate oracle-B totals across all 8 configs. Any future coordination experiment using this reward must either isolate the recovery pathway from receiver-generated memory or move to a scarcity regime; otherwise the receiver learns a self-trace strategy that masks all sender-mediated information.

## 6. Integrity

- Frozen sources (substrate, env, adapters, PPO, oracle V2 artifacts): verified unchanged pre- and post-execution (13/13 SHA-256 matches; `B6_TRACE_TRANSFER_INTEGRITY.json`).
- Harness corrections were confined to this directory: sender placement fixed to the V2 CENTER start in `b6_common.py`; the instrumented diagnostic and the corrected gate live in new files `b6_gate_e_diagnostic.py` / `b6_gate_e_corrected.py`.
- Registered deviation: Gate E additionally evaluated as the causally matched oracle-A-minus-oracle-B contrast (justification and frozen-source status recorded in `B6_TRACE_TRANSFER_DECISION.json`).
- No training checkpoints, prior experiment artifacts, or Git state were modified.
