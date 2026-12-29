# Research Evidence

This summary preserves the historical evidence distinctions. Original reports
are in `evidence/reports/`; selected protocols/summaries in
`evidence/protocols/` and `evidence/summaries/`. `evidence/CLAIM_LEDGER.md`
gives the claim-by-claim classification. No historical result was regenerated
or replaced by packaging.

## Evidence levels used

- **Production:** an interaction produces a measurable, matched-control
  difference in substrate state.
- **Information/content:** the substrate observation carries recoverable
  information beyond ordinary observations.
- **Persistence:** information/state remains over delay/rest.
- **Identification:** a receiver/policy selects the correct cell/direction or
  classifies the distinction.
- **Utility:** information changes action/decision outcomes in a specified task.
- **Transfer:** information produced by one interaction/agent is used by a
  later, independently weighted receiver/agent.
- **Coordination:** joint multi-agent behaviour exceeds relevant controls.
- **Generalization:** effect holds on held-out seeds/configurations.
- **Superiority:** advantage over explicit matched baselines on a defined task.

## Gate C and Stage 5/5B

- Gate C remains **NOT PASSED**: the original navigation/consequential
  exploitation criterion was not met.
- Stage 5B verdict: **EXPLOITATION_NOT_DEMONSTRATED**. It did not execute an
  environment-facing receiver; its 144 episodes are Stage 6 copies with null
  per-seed returns, as documented in the Stage 5C report. No usable-target
  HARVEST selections occurred in the Stage 5B analysis.
- Stage 6/5C/5D/5E results do not replace or upgrade Gate C.

## Stage 6 (2026-12-27): information content and persistence

Reported verdicts:

- `INTERACTION_TRACE_PRODUCTION_ESTABLISHED`
- `SUBSTRATE_INFORMATION_CONTENT_ESTABLISHED`
- `INCREMENTAL_SUBSTRATE_INFORMATION_ESTABLISHED`
- `SUBSTRATE_STRUCTURE_CONTRIBUTION_NOT_ESTABLISHED`
- `PERSISTENCE_SUPPORTED`
- Behavioral utility / awareness / cognition: **NOT TESTED**.

Key numbers from the final report:

- P target M mean 0.64539 vs 0.0 in N/S; paired P−N difference 0.64539, 95%
  bootstrap CI [0.56698, 0.72380], sign-flip p=9.999e-05, positive 48/48 seeds,
  Cohen dz=2.376. Structural/background controls showed zero change.
- Persistence supported: report states ~0.78 after 400 rest steps (see
  `stage6_persistence_results.json` for exact details).
- Substrate-only decoder B on held-out T1 achieved balanced accuracy 1.0
  (`[[16,0],[0,16]]`), AUC 1.0, log loss 0.02572; ordinary-only A achieved
  BA 0.5; combined C achieved BA 1.0 (ΔBA C−A=+0.5). Zeroing substrate returns
  BA to 0.5.
- Spatial scrambling did not reduce BA (1.0→1.0, p=1.0); temporal scrambling
  point drop 1.0→0.875 did not pass Holm-adjusted significance (p≈0.1316), so
  structural attribution is **NOT ESTABLISHED**.

## Stage 7 / 7A: independent receiver utility (restricted)

Stage 7 reported decision task validated, substrate information extraction,
causal substrate information use, held-out generalization, and behavioral
utility. Stage 7A's audit preserved extraction/generalization/causal use and
restricted the behavioral-utility claim:

- `DECISION_TASK_VALIDATED` preserved.
- `SUBSTRATE_INFORMATION_EXTRACTION_ESTABLISHED` preserved.
- `INFORMATION_USE_GENERALIZES` preserved across all 16 test seeds and held-out
  configs.
- `CAUSAL_SUBSTRATE_INFORMATION_USE_ESTABLISHED` preserved: frozen-policy
  ablation dropped BA 1.0→0.5; shuffled substrate dropped BA 1.0→0.875.
- `BEHAVIOURAL_UTILITY_ESTABLISHED` modified to **restricted scope**: within
  this frozen substrate and fixed local-observation decision task, substrate
  information produces a measurable decision-classification improvement
  (ΔBA=+0.5). It is **not** agent awareness, biological memory, cognition,
  agency, or universal utility.
- Metadata seed overlap in Stage 7 was metadata-only; actual data partitioning
  was valid per Stage 7A leakage analysis.

## Stage 5C: sequential substrate transfer (accelerated backend)

- Scheduled depositor harvested two candidate cells; true cell received UTD
  impulse, false cell harvested with sender suppression. Resources equalized.
- Mechanism across 32 worlds: true cell recovery-eligible 32/32, false 0/32,
  max resource gap 0. Mean signed memory contrast 0.778327; pheromone contrast
  −0.075045 (pheromone marks recency/order, not impulse).
- Held-out returns (16 rows/condition):
  A ordinary 1.165028 (8/16 correct), B UTD 2.240056 (16/16), C ablation
  1.165028 (8/16), D scramble 1.313488 (8/16), E pheromone 1.165028 (8/16).
- Pre-registered row-level tests: B−A and B−E = 1.075028 (p=0.00390625),
  B−C = 1.075028 (p=0.00390625), B−D = 0.926568 (p=0.00048828125).
- **Critical limits:** one training seed per condition; A/C/E collapsed to a
  constant west policy; four-cell translation collapse test p=0.25; no
  independent training seeds; no learned depositor; concurrent probe showed
  0/16 collisions but did not establish coordination; Gate C unchanged.
- After a scripted 8-step harvest on true cell, B still identified the cell
  16/16 but recovery return collapsed to 0.089737 (directional pattern survived;
  recovery payoff did not).

## Stage 5D: replication, stigmergy chain, concurrent agents

- 8 training seeds; 96 held-out rows/condition; secondary behavior:
  A ordinary correct side 24/96, mean return 0.955; B UTD 54/96, 1.497;
  C 24/96, 0.951; D 24/96, 0.994; E 30/96, 0.972; F 25/96, 0.956.
- Seed-level B−A = 0.542 (p=0.0039), B−E = 0.525 (p=0.0078), B−F = 0.541
  (p=0.0078); all clear margin 0.5/alpha on this scheduled
  impulse-versus-harvest task. Seed 1200 was near zero (~0.005) with 3/12;
  advantage was uneven.
- Agent removal/harvest causal chain: rest on eligible cell returned 1.461;
  long harvest 0.565; paired difference 0.897 (p=0.0039) meets margin.
- Depth 2: B−A 0.353 (p=0.0078, under alpha 0.025 but below margin 0.5),
  B return 1.305, side 54/96. Depth 3: B−A 0.087 (p=0.18), B side 33/96,
  B return 1.034 — advantage not retained.
- Learned depositor failed: constant direction across layouts; B−A 0;
  transfer from learned depositor not shown.
- Concurrent coordination: B pair collision 0, joint return 2.591 vs ordinary
  2.426 (joint B−A 0.165, p=0.031, below margin; 4/8 seeds zero). Beating
  forced-same-cell baseline shows non-collision, not UTD-specific coordination.
- B−E/F superiority is only on the scheduled impulse-vs-harvest task; E/F mark
  harvest order, not the impulse bit. Not general stigmergy superiority.

## Stage 5E: pre-publication validation (incomplete historical directory)

The Stage 5E directory is untracked/incomplete: no `FINAL_REPORT.md`, and
`raw_results/D3_removal/` has episodes but no `summary.json`. The combined D3
summary includes pre-registered contrasts. Identification rates/returns below
were recomputed read-only from episode files (3072 files per experiment) and
stored as clearly derived evidence.

| Experiment | B identification | B return | A return | Key pre-registered result |
| --- | ---: | ---: | ---: | --- |
| decay_200 (200 rest steps) | 432/512 = 84.375% | 1.1823 | 0.9301 | B−A 0.25221, CI [0.116,0.414], p=0.00390625, margin 0.5 **not met** |
| decay_600 (600 rest steps) | 364/512 = 71.0938% | 0.9747 | 0.9196 | B−A 0.05516, CI [0.043,0.067], p=0.00390625, margin **not met** |
| distant (80-step harvest at distant cell) | 480/512 = 93.75% | 1.2827 | 0.9339 | B−A 0.34876, p=0.00390625, margin **not met** |
| removal (zero-shot distant weights) | 480/512 = 93.75% | 0.5899 | — | distant−removal B diff **0.6928068**, CI [0.319,1.226], p=0.00390625, margin **met** |

Interpretation: the substrate retains directional information after
consequential recoverability degrades (high identification after 200/600 rest
steps and after distant activity/removal), while practical return thresholds
for decay_200/600 were not passed. Removal shows high identification can coexist
with strongly degraded consequential return. The reference configuration was
not modified to hide these results; future controls remain disabled.
