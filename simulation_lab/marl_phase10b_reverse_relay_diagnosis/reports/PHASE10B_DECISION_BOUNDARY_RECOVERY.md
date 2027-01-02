# Phase 10B — Decision-Boundary Recovery

## Decision

The B-private-cue boundary is correctable with a small output-layer intervention while leaving the UTD substrate, observation contract, normalizers, reward, and contribution/publication code unchanged. A cue-only output fit crosses the private-cue boundary but destroys receiver action sensitivity. A separately trained integrated output head, supervised on balanced private-cue pairs and both substrate receiver directions, retains both communication directions.

On disjoint held-out Java bridge seeds, the seed-101002 candidate selected the correct low/high private-cue actions in 32/32 each, received A→B and B→A correctly in 32/32 each, and completed the reciprocal episode in 32/32. Both accepted contributions were published, their exact IDs appeared in receiver observations at a later epoch, and contributor UUID provenance matched in all 32 episodes. The independently trained episode-1664 checkpoint got the same 32/32 FULL results using its own output-head fit and frozen trunk.

These results establish **headless reciprocal recovery for two independently trained checkpoints**, not live Minecraft readiness. The test uses 32 fresh balanced contexts per checkpoint and condition, and Java’s discrete transition environment. It does not establish physical movement or production coordinator readiness.

## Repository and frozen references

- Branch: `defect-correction-baseline`
- HEAD: `e8bc5f52c00e285158137e7f87e4f536466c802e`
- The working tree already contained untracked Phase 10B evidence before this work; those files were retained. New work is isolated under `decision_boundary_recovery/`.
- Primary frozen checkpoint: seed 101002, episode 60,000; SHA-256 `400c12db1a19561d7644a3b2a1fa5c334377481130f49000e2a18dea34932751`; hidden size 96.
- Positive diagnostic reference: seed 101001, episode 1,664; SHA-256 `54fbdfc45449a29af6700cfd37200eec97d43f26f2fdc956021899acbabf8d9a`; hidden size 64.
- Both checkpoints retain their original weights and normalizers. Candidate checkpoints are separate files. The 91-D schema, seven-action tanh MLP, output action IDs, UTD equations, contribution acceptance/publication path, Java observation contract, and reward/task definitions were unchanged.

The original Phase 10 final report remains the negative baseline. It reports 128/128 A→B, 65/128 B→A, and 65/128 complete episodes for FULL; the reciprocal gate failed. Its controls report 0/128 in both directions and complete success when substrate is disabled, and 0/128 A→B under spatial reversal.

## Reproduction of the cue collapse

The matched cue audit paired each exact B_PRIVATE_SEND observation with low and high cues by changing feature 14 only. The 64 contexts were balanced 32/32. Both source masks (published activation duplicate fields and target-information/ledger duplicate fields) were also applied at B_PRIVATE_SEND only.

| Frozen checkpoint and condition | Low-cue RETREAT | High-cue APPROACH | Action flips | Mean high-cue correct-minus-incorrect logit margin |
|---|---:|---:|---:|---:|
| Seed 101002, original | 64/64 | 0/64 | 0/64 | −18.296 |
| Seed 101002, both sources masked at B send | 64/64 | 0/64 | 0/64 | −8.005 |
| Episode 1664, original | 64/64 | 32/64 | 32/64 | −2.770 |
| Episode 1664, both sources masked at B send | 64/64 | 64/64 | 64/64 | +0.462 |

Seed 101002’s cue changed the hidden representation before any correction: mean low/high hidden delta L2 was 3.733 with the original input and 7.031 under the two-source diagnostic mask. The original low/high mean hidden cosine was 0.918. Thus the cue was represented, but the output boundary remained far on the RETREAT side. Baseline saturation was high (68.2% of low-cue and 64.6% of high-cue activations at |tanh| ≥ .99). Masking lowered that to 2.1%/1.0% but still did not cross the boundary. Saturation reduction alone is not a sufficient explanation or repair.

The output-only cue candidate proves that the frozen seed-101002 trunk is sufficient to learn the cue task: it gets 32/32 low and 32/32 high decisions and flips the selected action in 32/32 held-out pairs. Its receiver tests fail (0/32 paired action changes in both directions), demonstrating that a cue-only correction is not communication-preserving.

## Controlled output-head candidates

Every candidate changes only `W2` and `b2`; input offsets/scales, `W1`, `b1`, value head, and inference schema remain frozen.

| Candidate | Training observations | Cue held-out paired result | Saved receiver paired result | Classification |
|---|---|---|---|---|
| `seed101002_output_head_candidate.model.json` | 32 paired cue contexts, cue labels only | 32/32 low, 32/32 high, 32/32 flips | A→B 0/32 flips; B→A 0/32 flips; actions collapsed | Successful cue diagnostic; failed communication preservation |
| `seed101002_integrated_output_head_candidate.model.json` | Balanced cues plus paired A→B and B→A receiver observations | 32/32 low, 32/32 high, 32/32 flips | A→B 32/32 correct and flips; B→A 32/32 correct and flips | Integrated pilot; fresh FULL gate passes |
| `seed101002_mask_augmented_output_head_candidate.model.json` | Same integrated observations plus original and B-send two-source-masked cue copies | 32/32 low, 32/32 high, 32/32 flips | A→B 32/32 correct and flips; B→A 32/32 correct and flips | Mask-augmented diagnostic; fresh FULL gate passes |
| `seed101002_disjoint_integrated_output_head_candidate.model.json` | 16 cue-pair training seeds plus 16 paired receiver seeds per direction; 96 balanced rows total | 16/16 low and high on training; 16/16 low and high on the separate diagnostic cue split; 32/32 low and high on saved held-out cue pairs | Both directions 32/32 correct and flips on the disjoint paired receiver held-out half | Primary disjoint candidate; fresh held-out FULL gate passes |
| `episode1664_disjoint_integrated_output_head_candidate.model.json` | Same disjoint split and fit procedure, separately fit on episode-1664 trunk | 16/16 low and high on training; 16/16 low and high on diagnostic split; 32/32 low and high on saved held-out cue pairs | Both directions 32/32 correct and flips on disjoint paired receiver held-out half | Independent-checkpoint replication; fresh held-out FULL gate passes |

The initial integrated and mask-augmented fits are retained as development candidates. The primary inference is based on the disjoint candidates. Training seed groups are 72,000,000–15, diagnostic groups are 72,000,016–31, the saved cue holdout groups are 72,000,032–70, and fresh Java evaluation ranges are 84,000,000+ for seed 101002 and 85,000,000+ for episode 1664. The generated evaluation seeds have exactly eight observations in each joint A/B bit pair. Model selection was based on the specified fixed protocol, not on selecting favorable checkpoint outcomes.

## Fresh Java held-out evaluation

Thirty-two fresh episodes were run per candidate and condition, with 8 contexts per joint private-bit combination. One row is one six-stage episode. Counts below use `k/32`; intervals for reported proportions at 32/32 are Wilson 95% `[0.893, 1.000]`, at 0/32 `[0.000, 0.107]`, at 16/32 `[0.338, 0.662]`, and at 24/32 `[0.657, 0.880]`. The complete raw per-episode actions, probabilities, observations, contribution IDs, UUIDs, origins, epochs, and receiver-visible IDs are in the paired JSON artifacts.

| Condition | Seed-101002 disjoint candidate A→B / B→A / complete | Episode-1664 disjoint candidate A→B / B→A / complete |
|---|---:|---:|
| FULL | 32/32 / 32/32 / 32/32 | 32/32 / 32/32 / 32/32 |
| SUBSTRATE_ONLY | 32/32 / 24/32 / 24/32 | 16/32 / 16/32 / 8/32 |
| ORDINARY_ONLY | 16/32 / 16/32 / 8/32 | 16/32 / 16/32 / 8/32 |
| SUBSTRATE_DISABLED | 0/32 / 0/32 / 0/32 | 0/32 / 0/32 / 0/32 |
| SPATIAL_REVERSAL | 0/32 / 0/32 / 0/32 | 0/32 / 0/32 / 0/32 |
| SPATIALLY_SCRAMBLED | 18/32 / 4/32 / 1/32 | 9/32 / 24/32 / 7/32 |
| B_PRIVATE_SEND both semantic sources masked (diagnostic) | 32/32 / 32/32 / 32/32 | 32/32 / 32/32 / 32/32 |

For FULL, each candidate accepted and published both contributions in 32/32 episodes; in all 32/32, both exact contribution IDs occurred in their receiver observation, receiver observation epoch was at least the publication epoch, and contributor UUIDs matched. This is evidence of the Java ledger and epoch publication pathway, not just receiver-side counterfactual scoring.

Paired branch interventions used the same 32 balanced seeds in both directions. In FULL, ordinary receiver features 0–17 were equal in all 32 pairs and receiver selected actions changed in 32/32 A→B and 32/32 B→A pairs. Under SUBSTRATE_DISABLED, ordinary features remained equal and action changes were 0/32 in each direction. Under SPATIAL_REVERSAL, actions changed in 32/32 pairs in each direction but correct transfer and complete episodes were 0/32. Under ORDINARY_ONLY, paired action changes were 0/32 in both directions. Spatial scrambling reduced transfer and complete success relative to FULL for both candidates.

The B_PRIVATE_SEND mask is a diagnostic only. The unmasked FULL candidate already passes. A stage-4-only two-source mask also produced 32/32 complete episodes for each candidate on the diagnostic seed set while retaining exact IDs and publication provenance, but it is not adopted as a production transform.

## Comparison to the negative baseline and limits

On the same 32 FULL seeds, the original seed-101002 checkpoint had 16/32 B-private-cue correctness, 16/32 A→B, 16/32 B→A, and 8/32 complete. The disjoint corrected seed-101002 candidate achieved 32/32 in each measure. The original episode-1664 checkpoint had 24/32 B cue, 32/32 A→B, 16/32 B→A, and 16/32 complete; its separately corrected candidate achieved 32/32 in each measure.

The small held-out results show that the output head can correct each checkpoint without modifying its trunk or substrate and can preserve substrate-mediated reception when trained on both sender and receiver observations. They do not establish broad statistical reliability across many evaluation seeds, arbitrary layouts or real navigation. Spatial scrambling leaves residual successes; the key causal controls are the 0/32 substrate-disabled transfers and 0/32 spatial-reversal correctness/complete results, alongside 32/32 FULL dependence and exact publication provenance.

## Final answers

**A. Can the decision boundary be corrected without modifying the substrate?** Yes. Balanced paired supervision on `W2`/`b2` corrects seed-101002, and the same separate fit procedure corrects episode-1664.

**B. Does the corrected policy retain information needed for substrate reception?** Yes in FULL: both message directions respond to paired branch changes, exact contribution IDs are observed after publication, and both receiver decisions are correct in all 32 held-out contexts per checkpoint. The cue-only output fit failed this check.

**C. Can both directions operate reliably?** Both directions and complete reciprocal episodes were 32/32 in the fresh FULL headless held-out sets for both candidates. SUBSTRATE_ONLY was lower for B→A (24/32 and 16/32), which is retained as a failure of that stricter ablation; FULL reception and exact provenance pass. Do not generalize the FULL result to the substrate-only condition.

**D. Does the correction generalize across independently trained checkpoints?** The output-head correction procedure reproduced across seed-101002 and episode-1664, with separate heads and the same disjoint protocol. A single output head is not portable across these checkpoints because their trunks have different sizes and weights. Two independent PPO checkpoints are evidence of method replication, not broad population generalization.

This is complete reciprocal acceptance only for the stated headless Java evidence and 32-context gate. No production inference was changed and no Minecraft world or live skeleton test was run. The subsequent production-coordinator and live-readiness audit still needs to validate the live coordinator, physical execution, command acceptance, measured displacement, arrival, entity survival, server/client artifacts and JAR provenance. This report does not authorize live Minecraft testing.

## Reproduction

From the repository root, with the existing Phase 10 Java bridge classpath available:

```bash
python3 simulation_lab/marl_phase10b_reverse_relay_diagnosis/decision_boundary_recovery/train_seed101002_output_head.py
python3 simulation_lab/marl_phase10b_reverse_relay_diagnosis/decision_boundary_recovery/train_seed101002_integrated_head.py
python3 simulation_lab/marl_phase10b_reverse_relay_diagnosis/decision_boundary_recovery/train_seed101002_mask_augmented_head.py
python3 simulation_lab/marl_phase10b_reverse_relay_diagnosis/decision_boundary_recovery/train_seed101002_disjoint_head.py
python3 simulation_lab/marl_phase10b_reverse_relay_diagnosis/decision_boundary_recovery/train_episode1664_disjoint_head.py
python3 simulation_lab/marl_phase10b_reverse_relay_diagnosis/decision_boundary_recovery/evaluate_seed101002_integrated_head.py --model simulation_lab/marl_phase10b_reverse_relay_diagnosis/decision_boundary_recovery/seed101002_disjoint_integrated_output_head_candidate.model.json --tag seed101002_disjoint_candidate_heldout_java --seed-start 84000000
python3 simulation_lab/marl_phase10b_reverse_relay_diagnosis/decision_boundary_recovery/evaluate_seed101002_integrated_head.py --model simulation_lab/marl_phase10b_reverse_relay_diagnosis/decision_boundary_recovery/episode1664_disjoint_integrated_output_head_candidate.model.json --tag episode1664_disjoint_candidate_heldout_java --seed-start 85000000
```

The two original matched-cue and interference audits, including raw cue-flip observations, output probabilities/logits, hidden representations, branch counterfactuals and provenance, remain in their original directories. All new model/result hashes and source dependencies are listed in `decision_boundary_recovery/MANIFEST.json` and `MANIFEST.sha256`.
