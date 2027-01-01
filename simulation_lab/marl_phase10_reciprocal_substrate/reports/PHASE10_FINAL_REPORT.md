# Phase 10 — reciprocal substrate relay final report

**Status: engineering and headless experiment implemented; Phase 10 acceptance failed. Live Minecraft phase was not run.**

## 1. Initial audit and pre-change repository state

The required pre-source audit is [PHASE10_INITIAL_AUDIT.md](../audit/PHASE10_INITIAL_AUDIT.md). At audit time the repository was detached at `a2955c5a672e7e4de1a8033b38b9d6a551ae00bc`; the user-requested branch was not checked out and no branch switch was made. The tree already had the Phase 10 mode constant and untracked Phase 10 scaffolding, but no complete controller, contract, headless bridge, or evidence directory. The audit records Phase 8/9 pathways and the separate, unrelated `simulation_lab/mathSim` result.

This final state is still detached at that same HEAD. All changes are uncommitted. No Phase 8/9 evidence or Minecraft world was overwritten or reset.

## 2. Implemented source changes and inventory

New Phase 10 production code is under `src/main/java/com/utdmod/marl/phase10/`: observation contract/adapter/config, immutable observation, separate model parser and compatibility gate, inference/result/output, learned policy interface/MLP policy, stage scheduler/registry, telemetry, and execution tracker. Production wiring is in `MarlSkeletonConfig`, `MarlSkeletonController`, `MarlSkeletonService`, and `UTDMod`; Gradle has a Phase 10 bridge classpath task.

The Phase 9 tracker repair is in `Phase9ExecutionTracker` with a regression test in `Phase9ControllerAndExecutionTest`. Headless Java bridge/environment/contract tests are in `src/test/java/com/utdmod/marl/phase10/`. Training/evaluation/analysis scripts and all evidence are under `simulation_lab/marl_phase10_reciprocal_substrate/`.

A separate A–C status and gap review is [PHASE10_IMPLEMENTATION_COHERENCE_AUDIT.md](../audit/PHASE10_IMPLEMENTATION_COHERENCE_AUDIT.md).

## 3. Reciprocal learned-policy architecture

The new schema is `utd-minecraft-skeleton-phase10-reciprocal-obs-v1`, dimension 91. Tests verify that dimensions 0–84 match Phase 9 exactly and dimensions 85–90 are ordered one-hot public stage indicators. Phase 10 uses float64 inference, a tanh hidden layer, seven-action softmax, and unchanged action IDs 0–6. A and B share parameters; environment state and contribution IDs remain per UUID.

In the Java headless bridge, all six stages run sequentially. Movement is a discrete transition to a branch/relay coordinate and is explicitly not physical Minecraft movement. Each sender event uses the production Java `SkeletonContributionService.submit()` to `SubstrateEventSink.apply()`, the production ledger and `ChunkTensionData` integration, and published-only Phase 9 observation construction. The receiver is evaluated only after publication. Complete-episode scoring requires both private-cue decisions, physical-model branch arrivals, both accepted and published events, both receiver outcomes, and B’s return.

## 4. Direct-messaging prevention and leakage controls

The policy receives only the 91-D observation. Evaluator bits are kept in evaluator-only episode metadata and are not added to a contribution, ledger entry, receiver feature, stage context, or policy object. Sender requested actions are not included in receiver observations. Stage scheduling supplies only public stage/eligibility context. Counterfactual checks held the receiver’s first 18 ordinary features equal in every paired trial (64/64 pairs in both directions and each reported condition).

Private cues are independently generated and balanced by role. The independent evaluation used paired seeds and fixed policy weights. The private cue for each receiver stage is neutral at 0.60.

## 5. A→B and B→A substrate pathways

**A→B:** A’s bit is encoded as target health 0.20/0.90; the policy chooses an action; the headless transition reaches north/south; a fixed `TARGET_INFORMATION` contribution of magnitude 0.9 is submitted with A’s UUID and the resulting origin chunk; the sink accepts it; Java processes and publishes it; B’s stage-2 observation includes the published epoch and observed ledger IDs; B’s raw policy probabilities/action are recorded; the result is compared with A’s physical branch.

**B→A:** after B’s return, B independently receives its own 0.20/0.90 cue at the east anchor and repeats the same event/publish sequence at east/west; A observes the new published state in stage 5 and selects through the same learned policy. The independent headless result failed this direction: the B send cue policy accuracy was 50.8%, and paired B-branch interventions changed A’s selected action in 0/64 trials.

Contribution records include UUID, ID, origin chunk, fixed category/magnitude, creation/expiry ticks, acceptance, publication/observation epochs and observed contribution IDs. No payload encodes the private bit or expected receiver action.

## 6. Training methodology and checkpoint provenance

The first PPO run used 30,000 episodes, seed 101001, 64-episode updates, 64 hidden units, and seven discrete headless layout labels. Its config SHA-256 is `0c72e35e9c8df15d22a416a94ecb7395e6c8ed912344d895181d613f2147b2dc`; checkpoint SHA-256 is `598f062ba3012cf40306d07a8d7ea825a5610b9ba922dc47f88504a980aa174a`.

A second independent run used 60,000 episodes, seed 101002, disjoint seed range, 96 hidden units and adjusted PPO batch/learning parameters. Config SHA-256 is `8d1946f3b59216400f2c0869d3d8c7d945d1bc998958a360f1b27cfc7f39800a`; checkpoint SHA-256 is `400c12db1a19561d7644a3b2a1fa5c334377481130f49000e2a18dea34932751`. Its training batches fluctuated and did not show convergence.

All per-episode training records, update metrics, checkpoints and failed runs remain under `training/` and `checkpoints/`. Held-out validation of all saved checkpoints from both runs did not find a reciprocal checkpoint: mature checkpoints from run 1 scored A→B 100% and B→A 49.2%; run 2 checkpoints also stayed near 49.2% B→A. The 256-episode unbalanced-cue pilot, initial NameError run, and invalid early evaluation are explicitly retained and excluded.

## 7. Independent evaluation methodology

The final frozen-policy headless run is `phase10_eval_20270101T191909Z`, 128 paired seeds beginning at 20275001. It includes the 10 primary conditions, seven abstract layout variants, seven requested publication delays, and paired counterfactuals in both directions. The exact model/config/script hashes and working-tree state are in the run summary/manifest. [Independent analysis](../analysis/phase10_eval_20270101T191909Z_independent_analysis.json) verifies summary and raw-data hashes and recomputes the 1,280 primary rows.

## 8. Ablation results

Headless results, 128 episodes per primary condition:

| Condition | A→B | B→A | Complete episode |
|---|---:|---:|---:|
| FULL | 100.0% | 50.8% | 50.8% |
| ORDINARY_ONLY | 63.3% | 0.0% | 0.0% |
| SUBSTRATE_ONLY | 100.0% | 50.8% | 50.8% |
| LEDGER_ONLY | 100.0% | 50.8% | 50.8% |
| SUBSTRATE_DISABLED | 0.0% | 0.0% | 0.0% |
| SPATIALLY_SCRAMBLED | 29.7% | 50.8% | 15.6% |
| SPATIAL_REVERSAL | 0.0% | 50.8% | 0.0% |
| FROZEN_SUBSTRATE | 0.0% | 0.0% | 0.0% |
| EXPIRY_DECAY | 0.0% | 0.0% | 0.0% |
| PROPAGATION_ON | 100.0% | 50.8% | 50.8% |

A→B passes the 85% FULL and SUBSTRATE_ONLY gates, and the substrate-disabled, scrambled, frozen and expired controls are lower. This supports a learned evolving-substrate A→B pathway in this headless model. ORDINARY_ONLY is 63.3%, slightly above the specified 60% ceiling. The reverse direction and complete-episode gate fail, so the reciprocal experiment fails.

## 9. Counterfactual causal results

The ordinary 18-D receiver features were identical in every paired condition. In FULL, forcing A’s physical branch changed B’s selected action in 64/64 trials; mean maximum probability delta was 0.99987. In SUBSTRATE_ONLY it changed B’s action in 64/64; mean delta was 0.98346. In SUBSTRATE_DISABLED it changed 0/64 actions and probabilities did not change. Under spatial scrambling, A-branch intervention changed B’s action in 42/64 trials, but overall correct A→B completion was only 29.7%.

For B→A, the paired B-branch intervention changed A’s selected action in 0/64 trials under FULL and SUBSTRATE_ONLY. Mean maximum probability deltas were 0.00040 and 0.00299 respectively, both below the 0.01 meaningful-change threshold. This does not establish B→A causal transfer.

## 10. Spatial reversal and generalisation

Spatial reversal drove A→B correctness to 0%, reversing the learned receiver response in the headless standard layout. Standard, rotated, mirrored and translated layouts scored 100% A→B and 50.8% B→A. The `offset_chokepoints`, `wide_corridors`, and `long_targets` headless variants use changed branch distances but do not simulate actual wall geometry, corridor widths, or pathfinding; these scores are abstract transition-model generalisation only. No Minecraft navigation generalisation is established.

## 11. Publication latency, persistence and expiry

Requested delays 0, 1, 2, 4, 8, 16 and 24 ticks measured as 1, 5, 5, 5, 10, 20 and 25 ticks, respectively, at the headless five-tick publication schedule. A→B stayed at 100%; B→A stayed below threshold. Normal persistent substrate and propagation-on conditions did not repair B→A. Frozen substrate produced 0% in both directions. The short-expiry condition used a 12-tick TTL and 25-tick actual event-to-publication delay; accepted events were no longer present in the published ledger and A→B fell to 0%.

## 12. Physical execution results

No live Minecraft episode was run, so there are no command-acceptance, measured-displacement, pad-arrival, entity-loss, screenshot, server/client-log, or live JAR-hash results. The headless `arrival` field is a discrete simulator outcome, not a physical response. No world named `world_phase10_reciprocal_20270101` was created.

`gameplay_protocol.md` was reviewed for the future live procedure. If the headless gate passes in a later run, the live arena must be roofed/shaded over all skeleton routes, use only skeleton entities (mobile agents and task anchors), disable natural mob spawning, keep entity ticking/navigation enabled, and never use `NoAI:1b`. Those are planned setup constraints, not tested results.

## 13. Individual and collective task outcomes

In the final headless standard FULL condition, A’s private cue action was correct in 128/128, A→B transfer completed in 128/128, and both simulated return stages succeeded in 128/128. B’s private cue action was correct in 65/128; B→A transfer and complete reciprocal success were each 65/128. Thus 65 successful headless episodes do not meet the 85% acceptance gate and do not establish a live collective result.

## 14. Regression tests, remaining defects and limitations

The final full suite reports **1,816 tests, 0 failures, 0 errors, 0 skipped**. `git diff --check` passed. Tests include exact 91-D ordering/prefix preservation, private-bit balance, ordinary cue isolation, published IDs/epochs, fixed contribution category/magnitude/origin, counterfactual ordinary equality, expiry behavior, stage barrier checks and the Phase 9 grace-period regression.

Remaining engineering gaps are recorded in the A–C coherence audit. In particular, the production live stage coordinator does not yet connect execution evidence to exact contribution UUID/ID provenance and advance all six stages; no live anchor/arena harness exists; the Phase 10 execution tracker has not been validated against real navigation; and no trained model met the reciprocal gate. The discrete headless layout model cannot validate real skeleton pathfinding, stationary/invulnerable anchors, or a sunlight-safe world.

## 15. Evidence, exact state, hashes and completion boundary

- Git HEAD: `a2955c5a672e7e4de1a8033b38b9d6a551ae00bc`; detached HEAD, dirty tree, uncommitted; no branch switch, commit, push, reset or clean.
- Final headless raw episodes: `eval/primary/phase10_eval_20270101T191909Z_episodes.jsonl` (SHA-256 `d8600696c2dd143b5f30a00ee01ec33b06c8d18004bcef7f940b609049d9e671`).
- Final summary: `eval/primary/phase10_eval_20270101T191909Z_summary.json` (SHA-256 `5784e11bf0bd73ece3774465189502bcba25721f03a44ceeb7de33740754c643`). Manifest: `eval/primary/phase10_eval_20270101T191909Z_manifest.json`.
- Run 1 model SHA-256: `598f062ba3012cf40306d07a8d7ea825a5610b9ba922dc47f88504a980aa174a`; run 2 model SHA-256: `400c12db1a19561d7644a3b2a1fa5c334377481130f49000e2a18dea34932751`.
- Training configs, per-episode JSONL, metrics, checkpoint validation summaries, failed runs, console logs and independent analysis remain under `training/`, `checkpoints/`, `eval/`, `logs/`, and `analysis/` in the Phase 10 evidence directory.
- No built JAR was produced for server/client comparison because the live phase was blocked before packaging/deployment. JAR hash and world seed are therefore not applicable/not recorded.

**Implemented:** Phase 10 schema/model/controller path, Java-authoritative headless sink/publication bridge, six-stage headless task, PPO training, ablations, latency/expiry/scramble/reversal, paired counterfactuals, raw evidence, and independent acceptance analysis.

**Tested:** full source regression suite and headless Java substrate experiments described above.

**Not tested/not completed:** production live six-stage coordinator, live task anchors/arena, skeleton navigation pilot, server/client run, and Phase 10 acceptance. The reciprocal causal gate failed, so no live run was started.
