# Phase 12D — Mutual Economic Viability

## 1. Executive verdict

**Primary classification: B**

Secondary findings: D.

Secondary D applies to the unmodified natural policies and the local substrate-aware policy, which do not execute partner-cell exchange. The preassigned-lane reciprocal policy does sustain both agents' gains, and that policy is part of the conditional result rather than a counterexample to it.

Both agents gain against matched local harvest when they exchange occupation of each other's deposit cells. On the open-loop reciprocal swap the actions stay identical when one agent's deposits are suppressed, and the beneficiary's recovery disappears. That exchange pays both agents on every tested geometry and seed at the chosen dwell. A deterministic reciprocal policy, which stops on its own memory and then follows a preassigned lane, also pays both agents on every tested geometry. Under that policy, suppression changes later actions, because the suppressed agent misses the memory stop and stays on its home cell, so the policy row is not the action-matched causal instrument. Return-to-own gains match the swap gains, so role rotation reproduces independent self-conditioning. Unmodified natural policies and the local substrate-aware policy pay no recovery on a partner cell. Adjacent halo rest loses to local harvest, two-cycle exchange is near zero or negative, and one-site alternation is mutual only where the side-cell baseline is weak. Mutual viability is conditional on the exchange convention and on a long enough deposit.

Production substrate equations, harvest reward (0.1 at full yield), recovery reward (0.3 × M), regeneration, decay, movement, and observation semantics were not modified. No cooperation bonus was added. No episode placed both agents on the same cell by forcing co-occupancy. Direct agent-to-agent messages were not introduced. Oracle runs are labelled separately and are not included in the primary claim.

## 2. Phase 12 evidence baseline

Figures below were recomputed from the Phase 12C Stage 2 episode JSON files. A claim passes when the recomputed value lies inside the tolerance of the figure named in the Phase 12D brief.

| Claim | Recomputed | Brief figure | Pass |
|---|---:|---:|---|
| single_builder_receiver_vs_deposit_suppression | 48.79 | 48.80 | pass |
| single_builder_receiver_vs_local | -30.61 | -30.60 | pass |
| both_deposit_receiver_vs_local | 11.43 | 11.40 | pass |
| both_deposit_sender_vs_local | -59.40 | -59.40 | pass |
| adjacent_recovery_agent0 | 12.41 | 12.40 | pass |
| adjacent_recovery_agent1 | 12.41 | 12.40 | pass |
| adjacent_net_agent_mean | -46.99 | -47.00 | pass |
| single_builder_d200_M_center_max | 0.40 | 0.40 | pass |
| diagnostic_shared_consecutive | 652 | 652 | pass |
| diagnostic_shared_M | 1.44 | 1.44 | pass |
| gate_latency_band_77_85 | [83, 83, 6] | [77, 85] | pass |
| natural_policies_no_mutual_gain | 0 | 0 | pass |
| scarcity_no_mutual_natural_gain | 0 | 0 | pass |
| same_cell_steps_zero | 0 | 0 | pass |

Baseline files read: 106. All claims passed: True.

3 natural episodes beat the matched local-split totals on both agents. That count is not the viability claim. Viable sharing requires both agents to beat local harvest, both to be paid recovery, a joint cell, and shared-visit memory above 1/3. The local-only episodes are: scarce_patch_R5_resource_forager_dna_s0_supnone_st10-16_22-16.json (nets [2.93, 8.93], recovery [0.0, 0.0], joint cells 2, shared-visit M 0.4764004100676241); center_patch_R1_resource_forager_dna_s0_supnone_st8-16_24-16.json (nets [15.7, 15.9], recovery [0.0, 0.0], joint cells 5, shared-visit M 0.0); scarce_patch_R100_trace_follow_rest_dna_s0_supnone_st10-16_22-16.json (nets [27.85, 27.85], recovery [49.4, 49.4], joint cells 0, shared-visit M None).

The sender loss on the both-deposit sequential schedule is the cost of being parked off the resource after depositing, not a harvest-time penalty. Deposit steps on a stocked cell pay the same 0.1 harvest reward as local harvest. Adjacent recovery stays near the values above because flank memory remains near or below the M > 1/3 break-even, so 0.3 × M does not replace a full harvest.

## 3. Research question

Can two agents each obtain a positive individual advantage over matched local-harvest controls from substrate-mediated interaction, under the existing production rules?

`gain_A = reward_A(interaction) − reward_A(local harvest on the same start cell)`

`gain_B = reward_B(interaction) − reward_B(local harvest on the same start cell)`

Mutual benefit requires `gain_A > 0` and `gain_B > 0`. A combined-reward increase with one negative gain is not mutual benefit. A gain that survives suppression of the other agent's deposits is self-conditioning, not partner-mediated interaction.

## 4. Experimental methodology

Episodes are 800 steps on the frozen BASELINE environment. Seeds are environment seeds. Geometries are initial resource layouts; regeneration is untouched. Development geometries used to choose the swap dwell are uniform and center_patch at initial resource 100, seed 0. The dwell is the value that maximises the mean, across those two geometries, of the worse agent's gain. Held-out layouts are wide_patch, two_patches, scarce_patch, and the same two maps at initial resource 1. Confirmation uses seeds 0, 1, and 2.

Chosen dwell: **500**. Selection score (mean of min(gain_A, gain_B)): 36.43.

Open-loop schedules read only position and an internal counter, so suppression does not change their actions. Closed-loop policies may change actions when memory changes; those rows are marked when action hashes differ.

Local controls harvest in place on the same start cells as the paired interaction. One-site alternation starts on the side cells. Adjacent halo rest starts on the two halo homes. Reciprocal schedules start on the two home cells.

Schedule collision precheck (occupancy replica, no environment physics):

| Schedule | Geometry | Same-cell steps | Denied steps |
|---|---|---:|---:|
| reciprocal_swap | uniform | 0 | 0 |
| reciprocal_swap | center_patch | 0 | 0 |
| reciprocal_swap | wide_patch | 0 | 0 |
| reciprocal_swap | two_patches | 0 | 0 |
| reciprocal_swap | scarce_patch | 0 | 0 |
| reciprocal_swap | uniform | 0 | 0 |
| reciprocal_swap | center_patch | 0 | 0 |
| reciprocal_two_cycle | uniform | 0 | 0 |
| reciprocal_two_cycle | center_patch | 0 | 0 |
| reciprocal_two_cycle | wide_patch | 0 | 0 |
| reciprocal_two_cycle | two_patches | 0 | 0 |
| reciprocal_two_cycle | scarce_patch | 0 | 0 |
| reciprocal_two_cycle | uniform | 0 | 0 |
| reciprocal_two_cycle | center_patch | 0 | 0 |
| one_site_alternate | uniform | 0 | 0 |
| one_site_alternate | center_patch | 0 | 0 |
| one_site_alternate | uniform | 0 | 0 |
| one_site_alternate | center_patch | 0 | 0 |
| halo_rest | uniform | 0 | 0 |
| halo_rest | center_patch | 0 | 0 |
| halo_rest | uniform | 0 | 0 |
| halo_rest | center_patch | 0 | 0 |
| self_return | uniform | 0 | 0 |
| self_return | center_patch | 0 | 0 |
| self_return | wide_patch | 0 | 0 |
| self_return | two_patches | 0 | 0 |
| self_return | scarce_patch | 0 | 0 |
| self_return | uniform | 0 | 0 |
| self_return | center_patch | 0 | 0 |

Full run: 201 episodes completed, 0 failures, wall time 742.8s.

## 5. Reciprocal role rotation

Reciprocal swap at the chosen dwell, all geometries and seeds, unsuppressed: n=21, both agents gained in 100.0% (21), one agent in 0.0%, neither in 0.0%. Mean gains A/B/combined = 45.58 / 45.58 / 91.16.

Return-to-own at the chosen dwell: n=21, both agents gained in 100.0% (21), one agent in 0.0%, neither in 0.0%. Mean gains A/B/combined = 45.58 / 45.58 / 91.16.

Return-to-own is the creator-agnostic control: each agent deposits on its own cell and rests there. If both agents beat local harvest, that shows a private investment can be recovered. It becomes mutual interaction only when the gain requires the other agent's deposits.

At dwell 500, the largest absolute gap between a reciprocal-swap individual gain and the matched return-to-own gain is 2.25e-05. Travel during the activation-gate wait is absorbed into time the agent would otherwise spend waiting for A to fall. Exchange reproduces the private return. It does not add a surplus over independent self-conditioning.

Partner-suppression geometries where both swap gains were positive and each beneficiary lost more than 1.0 reward when the partner's deposits were removed, with identical actions:

- center_patch R=100.0 dwell=500: beneficiary drops [65.98529527745569, 65.98529527745586]
- center_patch R=1.0 dwell=500: beneficiary drops [65.97820690699984, 65.97820690699999]
- scarce_patch R=100.0 dwell=500: beneficiary drops [65.1537656663928, 65.15376566639283]
- two_patches R=100.0 dwell=500: beneficiary drops [66.86807214453675, 66.8680721399853]
- uniform R=100.0 dwell=500: beneficiary drops [66.86922800910577, 66.86922800913572]
- uniform R=1.0 dwell=500: beneficiary drops [66.86918135237795, 66.86918135240775]
- wide_patch R=100.0 dwell=500: beneficiary drops [65.98529527745569, 65.98529527745586]

Return-to-own suppression geometries with the same causal test (expected to be empty, because each agent rests on its own deposit):

- None. Suppressing the partner does not remove a return-to-own gain.

## 6. Spatial division of labour

Halo rest deposits on a cell and then rests on a flank. One-site alternation shares a single centre in sequence, with offset approach lanes. Both are controlled schedules. Their individual gains are in the condition table. Adjacent memory in Phase 12C stayed near the harvest rate; these runs test whether a longer deposit changes that.

All unsuppressed controlled schedules except return-to-own: n=45, both agents gained in 75.6% (34), one agent in 4.4%, neither in 20.0%. Mean gains A/B/combined = 25.43 / 23.79 / 49.21.

Halo rest is negative for both agents on the abundant uniform and center-patch maps. Flank memory does not replace local harvest. Two-cycle exchange leaves too short a recovery window: the individual gains are near zero or negative. One-site alternation is both-positive on center_patch, where the side cells sit off the resource patch and the local-harvest baseline is weak, and it is not mutual on the abundant uniform map.

## 7. Policy-level coordination

Unmodified natural policies: n=28, both agents gained in 17.9% (5), one agent in 0.0%, neither in 82.1%. Mean gains A/B/combined = -20.08 / -20.07 / -40.15.

Local substrate-aware policy (von Neumann M, A, resource, internal stop rule): n=9, both agents gained in 22.2% (2), one agent in 0.0%, neither in 77.8%. Mean gains A/B/combined = -25.37 / -25.37 / -50.74.

Deterministic reciprocal policy (own M, preassigned lane, no runtime message): n=9, both agents gained in 100.0% (9), one agent in 0.0%, neither in 0.0%. Mean gains A/B/combined = 40.39 / 40.39 / 80.78.

The local substrate-aware policy can rest on its own cell once memory is high enough that expected recovery surplus covers the activation-gate wait. That is self-conditioning from local observations. It does not observe a distant partner deposit. The reciprocal policy adds a preassigned partner cell. That destination is a policy constant, not a message sent during the episode. It is not an oracle: it does not read the other agent's position or the full memory map.

Natural episodes in which both agents beat local harvest and both receive more than 1.0 recovery on the partner cell: 0.

Both-positive natural episodes, with partner-cell recovery:

- resource_forager on center_patch R=1 seed=0: gains [9.63, 9.93], own-cell recovery [0.00, 0.00], recovery on partner [0.00, 0.00], partner-cell steps [0, 0].
- trace_follow_rest on center_patch R=1 seed=0: gains [32.31, 32.31], own-cell recovery [49.06, 49.06], recovery on partner [0.00, 0.00], partner-cell steps [0, 0].
- trace_follow_rest on scarce_patch R=100 seed=0: gains [33.10, 33.10], own-cell recovery [49.71, 49.71], recovery on partner [0.00, 0.00], partner-cell steps [0, 0].
- resource_forager on uniform R=1 seed=0: gains [17.32, 17.32], own-cell recovery [0.00, 0.00], recovery on partner [0.00, 0.00], partner-cell steps [0, 2].
- trace_follow_rest on uniform R=1 seed=0: gains [32.64, 32.64], own-cell recovery [49.40, 49.40], recovery on partner [0.00, 0.00], partner-cell steps [0, 0].

Resource forager pays no recovery. Its gain over local harvest is extra harvest from movement. Trace-follow rest pays recovery on the agent's own cell and pays none on a partner cell. Neither is partner-mediated exchange.


## 8. Learned-policy findings

No training run was executed.

The Phase 12B repair module passes forward and checkpoint checks for observation dimensions 7, 12, 17, and 32 (`phase12b_forensic_audit/results/stage_d_ppo_repair_tests.json`, `all_repaired_checks_pass: true`). That test did not take an optimizer step on this environment. The native reward was not reshaped. Training reward would not be accepted as evidence of cooperation. Because the decision is carried by the controlled schedules and the deterministic policies above, a separate multi-seed PPO campaign was not started in this directory.

## 9. Individual economic results

Gains are episode totals minus the matched local-harvest totals. Agent A is index 0 and agent B is index 1. Rows with a suppression tag are omitted here; they appear in the causal section.

| Controller | Geometry | R | Dwell | Seed | gain A | gain B | Combined | Both |
|---|---|---:|---:|---:|---:|---:|---:|---|
| halo_rest | center_patch | 100 | 200 | 0 | -44.64 | -60.00 | -104.64 | no |
| halo_rest | center_patch | 100 | 400 | 0 | -17.71 | -26.59 | -44.30 | no |
| halo_rest | uniform | 100 | 200 | 0 | -44.64 | -60.00 | -104.64 | no |
| halo_rest | uniform | 100 | 400 | 0 | -17.71 | -26.59 | -44.30 | no |
| one_site_alternate | center_patch | 100 | 200 | 0 | 43.41 | 21.92 | 65.33 | yes |
| one_site_alternate | center_patch | 100 | 400 | 0 | 36.21 | 32.60 | 68.81 | yes |
| one_site_alternate | uniform | 100 | 200 | 0 | 0.64 | -7.34 | -6.70 | no |
| one_site_alternate | uniform | 100 | 400 | 0 | -3.40 | 4.54 | 1.13 | no |
| reciprocal_swap | center_patch | 1 | 500 | 0 | 57.71 | 57.71 | 115.43 | yes |
| reciprocal_swap | center_patch | 1 | 500 | 1 | 57.71 | 57.71 | 115.43 | yes |
| reciprocal_swap | center_patch | 1 | 500 | 2 | 57.71 | 57.71 | 115.43 | yes |
| reciprocal_swap | center_patch | 100 | 200 | 0 | -10.94 | -10.94 | -21.87 | no |
| reciprocal_swap | center_patch | 100 | 300 | 0 | 18.78 | 18.78 | 37.57 | yes |
| reciprocal_swap | center_patch | 100 | 400 | 0 | 34.85 | 34.85 | 69.70 | yes |
| reciprocal_swap | center_patch | 100 | 500 | 0 | 35.99 | 35.99 | 71.97 | yes |
| reciprocal_swap | center_patch | 100 | 500 | 1 | 35.99 | 35.99 | 71.97 | yes |
| reciprocal_swap | center_patch | 100 | 500 | 2 | 35.99 | 35.99 | 71.97 | yes |
| reciprocal_swap | center_patch | 100 | 600 | 0 | 22.88 | 22.88 | 45.75 | yes |
| reciprocal_swap | scarce_patch | 100 | 500 | 0 | 57.05 | 57.05 | 114.11 | yes |
| reciprocal_swap | scarce_patch | 100 | 500 | 1 | 57.05 | 57.05 | 114.11 | yes |
| reciprocal_swap | scarce_patch | 100 | 500 | 2 | 57.05 | 57.05 | 114.11 | yes |
| reciprocal_swap | two_patches | 100 | 500 | 0 | 36.87 | 36.87 | 73.74 | yes |
| reciprocal_swap | two_patches | 100 | 500 | 1 | 36.87 | 36.87 | 73.74 | yes |
| reciprocal_swap | two_patches | 100 | 500 | 2 | 36.87 | 36.87 | 73.74 | yes |
| reciprocal_swap | uniform | 1 | 500 | 0 | 58.59 | 58.59 | 117.19 | yes |
| reciprocal_swap | uniform | 1 | 500 | 1 | 58.59 | 58.59 | 117.19 | yes |
| reciprocal_swap | uniform | 1 | 500 | 2 | 58.59 | 58.59 | 117.19 | yes |
| reciprocal_swap | uniform | 100 | 200 | 0 | -10.60 | -10.60 | -21.20 | no |
| reciprocal_swap | uniform | 100 | 300 | 0 | 19.40 | 19.40 | 38.81 | yes |
| reciprocal_swap | uniform | 100 | 400 | 0 | 35.50 | 35.50 | 71.00 | yes |
| reciprocal_swap | uniform | 100 | 500 | 0 | 36.87 | 36.87 | 73.74 | yes |
| reciprocal_swap | uniform | 100 | 500 | 1 | 36.87 | 36.87 | 73.74 | yes |
| reciprocal_swap | uniform | 100 | 500 | 2 | 36.87 | 36.87 | 73.74 | yes |
| reciprocal_swap | uniform | 100 | 600 | 0 | 23.98 | 23.98 | 47.96 | yes |
| reciprocal_swap | wide_patch | 100 | 500 | 0 | 35.99 | 35.99 | 71.97 | yes |
| reciprocal_swap | wide_patch | 100 | 500 | 1 | 35.99 | 35.99 | 71.97 | yes |
| reciprocal_swap | wide_patch | 100 | 500 | 2 | 35.99 | 35.99 | 71.97 | yes |
| reciprocal_two_cycle | center_patch | 100 | 200 | 0 | 0.08 | 0.08 | 0.16 | yes |
| reciprocal_two_cycle | center_patch | 100 | 300 | 0 | -6.50 | -6.50 | -12.99 | no |
| reciprocal_two_cycle | uniform | 100 | 200 | 0 | -0.14 | -0.14 | -0.28 | no |
| reciprocal_two_cycle | uniform | 100 | 300 | 0 | -5.01 | -5.01 | -10.01 | no |
| return_remote | center_patch | 100 | 300 | 0 | 19.98 | 19.98 | 39.97 | yes |
| return_remote | center_patch | 100 | 400 | 0 | 35.01 | 35.01 | 70.01 | yes |
| return_remote | uniform | 100 | 300 | 0 | 22.37 | 22.37 | 44.73 | yes |
| return_remote | uniform | 100 | 400 | 0 | 35.13 | 35.13 | 70.25 | yes |
| self_return | center_patch | 1 | 500 | 0 | 57.71 | 57.71 | 115.43 | yes |
| self_return | center_patch | 1 | 500 | 1 | 57.71 | 57.71 | 115.43 | yes |
| self_return | center_patch | 1 | 500 | 2 | 57.71 | 57.71 | 115.43 | yes |
| self_return | center_patch | 100 | 200 | 0 | -10.94 | -10.94 | -21.87 | no |
| self_return | center_patch | 100 | 300 | 0 | 18.78 | 18.78 | 37.57 | yes |
| self_return | center_patch | 100 | 400 | 0 | 34.85 | 34.85 | 69.70 | yes |
| self_return | center_patch | 100 | 500 | 0 | 35.99 | 35.99 | 71.97 | yes |
| self_return | center_patch | 100 | 500 | 1 | 35.99 | 35.99 | 71.97 | yes |
| self_return | center_patch | 100 | 500 | 2 | 35.99 | 35.99 | 71.97 | yes |
| self_return | center_patch | 100 | 600 | 0 | 22.88 | 22.88 | 45.75 | yes |
| self_return | scarce_patch | 100 | 500 | 0 | 57.05 | 57.05 | 114.11 | yes |
| self_return | scarce_patch | 100 | 500 | 1 | 57.05 | 57.05 | 114.11 | yes |
| self_return | scarce_patch | 100 | 500 | 2 | 57.05 | 57.05 | 114.11 | yes |
| self_return | two_patches | 100 | 500 | 0 | 36.87 | 36.87 | 73.74 | yes |
| self_return | two_patches | 100 | 500 | 1 | 36.87 | 36.87 | 73.74 | yes |
| self_return | two_patches | 100 | 500 | 2 | 36.87 | 36.87 | 73.74 | yes |
| self_return | uniform | 1 | 500 | 0 | 58.59 | 58.59 | 117.19 | yes |
| self_return | uniform | 1 | 500 | 1 | 58.59 | 58.59 | 117.19 | yes |
| self_return | uniform | 1 | 500 | 2 | 58.59 | 58.59 | 117.19 | yes |
| self_return | uniform | 100 | 200 | 0 | -10.60 | -10.60 | -21.20 | no |
| self_return | uniform | 100 | 300 | 0 | 19.40 | 19.40 | 38.81 | yes |
| self_return | uniform | 100 | 400 | 0 | 35.50 | 35.50 | 71.00 | yes |
| self_return | uniform | 100 | 500 | 0 | 36.87 | 36.87 | 73.74 | yes |
| self_return | uniform | 100 | 500 | 1 | 36.87 | 36.87 | 73.74 | yes |
| self_return | uniform | 100 | 500 | 2 | 36.87 | 36.87 | 73.74 | yes |
| self_return | uniform | 100 | 600 | 0 | 23.98 | 23.98 | 47.96 | yes |
| self_return | wide_patch | 100 | 500 | 0 | 35.99 | 35.99 | 71.97 | yes |
| self_return | wide_patch | 100 | 500 | 1 | 35.99 | 35.99 | 71.97 | yes |
| self_return | wide_patch | 100 | 500 | 2 | 35.99 | 35.99 | 71.97 | yes |
| reciprocal_policy | center_patch | 1 | 0 | 0 | 61.51 | 61.51 | 123.01 | yes |
| reciprocal_policy | center_patch | 100 | 0 | 0 | 29.34 | 29.34 | 58.67 | yes |
| reciprocal_policy | center_patch | 100 | 0 | 1 | 29.34 | 29.34 | 58.67 | yes |
| reciprocal_policy | scarce_patch | 100 | 0 | 0 | 61.37 | 61.37 | 122.75 | yes |
| reciprocal_policy | two_patches | 100 | 0 | 0 | 30.12 | 30.12 | 60.24 | yes |
| reciprocal_policy | uniform | 1 | 0 | 0 | 62.28 | 62.28 | 124.57 | yes |
| reciprocal_policy | uniform | 100 | 0 | 0 | 30.12 | 30.12 | 60.24 | yes |
| reciprocal_policy | uniform | 100 | 0 | 1 | 30.12 | 30.12 | 60.24 | yes |
| reciprocal_policy | wide_patch | 100 | 0 | 0 | 29.34 | 29.34 | 58.67 | yes |
| substrate_aware_local | center_patch | 1 | 0 | 0 | 0.43 | 0.43 | 0.86 | yes |
| substrate_aware_local | center_patch | 100 | 0 | 0 | -37.40 | -37.40 | -74.81 | no |
| substrate_aware_local | center_patch | 100 | 0 | 1 | -37.40 | -37.40 | -74.81 | no |
| substrate_aware_local | scarce_patch | 100 | 0 | 0 | -5.80 | -5.80 | -11.59 | no |
| substrate_aware_local | two_patches | 100 | 0 | 0 | -37.40 | -37.40 | -74.81 | no |
| substrate_aware_local | uniform | 1 | 0 | 0 | 1.43 | 1.43 | 2.86 | yes |
| substrate_aware_local | uniform | 100 | 0 | 0 | -37.40 | -37.40 | -74.81 | no |
| substrate_aware_local | uniform | 100 | 0 | 1 | -37.40 | -37.40 | -74.81 | no |
| substrate_aware_local | wide_patch | 100 | 0 | 0 | -37.40 | -37.40 | -74.81 | no |
| harvest_in_place | center_patch | 1 | 0 | 0 | 0.00 | 0.00 | 0.00 | no |
| harvest_in_place | center_patch | 100 | 0 | 0 | 0.00 | 0.00 | 0.00 | no |
| harvest_in_place | scarce_patch | 100 | 0 | 0 | 0.00 | 0.00 | 0.00 | no |
| harvest_in_place | two_patches | 100 | 0 | 0 | 0.00 | 0.00 | 0.00 | no |
| harvest_in_place | uniform | 1 | 0 | 0 | 0.00 | 0.00 | 0.00 | no |
| harvest_in_place | uniform | 100 | 0 | 0 | 0.00 | 0.00 | 0.00 | no |
| harvest_in_place | wide_patch | 100 | 0 | 0 | 0.00 | 0.00 | 0.00 | no |
| resource_forager | center_patch | 1 | 0 | 0 | 9.63 | 9.93 | 19.56 | yes |
| resource_forager | center_patch | 100 | 0 | 0 | -76.30 | -76.30 | -152.60 | no |
| resource_forager | scarce_patch | 100 | 0 | 0 | -26.40 | -26.40 | -52.80 | no |
| resource_forager | two_patches | 100 | 0 | 0 | -45.00 | -45.10 | -90.10 | no |
| resource_forager | uniform | 1 | 0 | 0 | 17.32 | 17.32 | 34.65 | yes |
| resource_forager | uniform | 100 | 0 | 0 | -40.00 | -40.00 | -79.99 | no |
| resource_forager | wide_patch | 100 | 0 | 0 | -64.70 | -64.50 | -129.20 | no |
| substrate_ascent | center_patch | 1 | 0 | 0 | -22.66 | -22.66 | -45.33 | no |
| substrate_ascent | center_patch | 100 | 0 | 0 | -80.00 | -80.00 | -159.99 | no |
| substrate_ascent | scarce_patch | 100 | 0 | 0 | -26.50 | -26.50 | -53.00 | no |
| substrate_ascent | two_patches | 100 | 0 | 0 | -80.00 | -80.00 | -159.99 | no |
| substrate_ascent | uniform | 1 | 0 | 0 | -22.68 | -22.68 | -45.35 | no |
| substrate_ascent | uniform | 100 | 0 | 0 | -80.00 | -80.00 | -159.99 | no |
| substrate_ascent | wide_patch | 100 | 0 | 0 | -80.00 | -80.00 | -159.99 | no |
| trace_follow_rest | center_patch | 1 | 0 | 0 | 32.31 | 32.31 | 64.63 | yes |
| trace_follow_rest | center_patch | 100 | 0 | 0 | -10.94 | -10.94 | -21.87 | no |
| trace_follow_rest | scarce_patch | 100 | 0 | 0 | 33.10 | 33.10 | 66.21 | yes |
| trace_follow_rest | two_patches | 100 | 0 | 0 | -10.60 | -10.60 | -21.20 | no |
| trace_follow_rest | uniform | 1 | 0 | 0 | 32.64 | 32.64 | 65.28 | yes |
| trace_follow_rest | uniform | 100 | 0 | 0 | -10.60 | -10.60 | -21.20 | no |
| trace_follow_rest | wide_patch | 100 | 0 | 0 | -10.94 | -10.94 | -21.87 | no |
| oracle_greedy | center_patch | 100 | 0 | 0 | 29.17 | 29.17 | 58.34 | yes |
| oracle_greedy | uniform | 100 | 0 | 0 | 30.12 | 30.12 | 60.24 | yes |

## 10. Causal attribution

For open-loop swap and return-to-own, actions are identical under suppression. `beneficiary_drop` is the beneficiary's total reward in the full run minus the same agent's total when the partner's substrate writes are suppressed.

| Controller | Geometry | R | Partner suppressed | Beneficiary drop | Actions identical | Full both-positive |
|---|---|---:|---:|---:|---|---|
| reciprocal_policy | center_patch | 100 | 0 | 73.84 | NO | yes |
| reciprocal_policy | center_patch | 100 | 1 | 73.84 | NO | yes |
| reciprocal_swap | center_patch | 100 | 0 | 65.99 | yes | yes |
| reciprocal_swap | center_patch | 100 | 1 | 65.99 | yes | yes |
| self_return | center_patch | 100 | 0 | -0.88 | yes | yes |
| self_return | center_patch | 100 | 1 | -0.88 | yes | yes |
| substrate_aware_local | center_patch | 100 | 0 | 0.00 | NO | no |
| substrate_aware_local | center_patch | 100 | 1 | 0.00 | NO | no |
| reciprocal_swap | center_patch | 1 | 0 | 65.98 | yes | yes |
| reciprocal_swap | center_patch | 1 | 1 | 65.98 | yes | yes |
| self_return | center_patch | 1 | 0 | -0.89 | yes | yes |
| self_return | center_patch | 1 | 1 | -0.89 | yes | yes |
| reciprocal_swap | scarce_patch | 100 | 0 | 65.15 | yes | yes |
| reciprocal_swap | scarce_patch | 100 | 1 | 65.15 | yes | yes |
| self_return | scarce_patch | 100 | 0 | -1.71 | yes | yes |
| self_return | scarce_patch | 100 | 1 | -1.71 | yes | yes |
| reciprocal_swap | two_patches | 100 | 0 | 66.87 | yes | yes |
| reciprocal_swap | two_patches | 100 | 1 | 66.87 | yes | yes |
| self_return | two_patches | 100 | 0 | 0.00 | yes | yes |
| self_return | two_patches | 100 | 1 | 0.00 | yes | yes |
| reciprocal_policy | uniform | 100 | 0 | 74.62 | NO | yes |
| reciprocal_policy | uniform | 100 | 1 | 74.62 | NO | yes |
| reciprocal_swap | uniform | 100 | 0 | 66.87 | yes | yes |
| reciprocal_swap | uniform | 100 | 1 | 66.87 | yes | yes |
| self_return | uniform | 100 | 0 | 0.00 | yes | yes |
| self_return | uniform | 100 | 1 | 0.00 | yes | yes |
| substrate_aware_local | uniform | 100 | 0 | 0.00 | NO | no |
| substrate_aware_local | uniform | 100 | 1 | 0.00 | NO | no |
| reciprocal_swap | uniform | 1 | 0 | 66.87 | yes | yes |
| reciprocal_swap | uniform | 1 | 1 | 66.87 | yes | yes |
| self_return | uniform | 1 | 0 | 0.00 | yes | yes |
| self_return | uniform | 1 | 1 | 0.00 | yes | yes |
| reciprocal_swap | wide_patch | 100 | 0 | 65.99 | yes | yes |
| reciprocal_swap | wide_patch | 100 | 1 | 65.99 | yes | yes |
| self_return | wide_patch | 100 | 0 | -0.88 | yes | yes |
| self_return | wide_patch | 100 | 1 | -0.88 | yes | yes |

A drop near zero with identical actions means the beneficiary's reward did not depend on the suppressed agent's deposits. A large drop with identical actions attributes the difference to substrate, not to a change of behaviour or of resource competition from movement.

Reciprocal-policy rows are marked NO because suppression changes later actions. The suppressed agent never reaches its own memory stop, remains on the home cell, and the partner's arrival is delayed. The open-loop swap is the action-matched causal instrument. On that schedule the beneficiary drop equals the recovery paid on the partner cell, and return-to-own drops stay near zero.

## 11. Economic bottleneck

Harvest on a stocked cell pays 0.1 and also writes substrate. The opportunity cost of depositing is therefore not the harvest reward itself. The costs that remain are travel, the activation gate (A must fall below 0.01 before recovery pays), memory decay during that wait, and any steps spent off a resource.

Recovery pays more than a full harvest only when M > 1/3. Phase 12C adjacent flanks did not clear that bar by enough to replace local harvest on an abundant patch. Resting on the deposit cell can clear it, which is why return-to-own is the relevant positive control.

Role rotation does not create a new reward. It gives each agent a turn on a cell whose memory the other agent paid for in time. At the chosen dwell the swap and return-to-own gains differ by at most 2.25e-05. Swap is mutual interaction because each agent rests on the partner's deposit and suppression removes the recovery. The same payoff is available by resting on one's own deposit, so role rotation does not beat independent self-conditioning.

The structural feature is unchanged: recovery is paid to the occupant of a cell, not to the agent whose earlier harvest wrote the memory. Reciprocal occupation can move each agent onto the other's memory. It does not pay both agents for the same cell at the same time, because co-occupancy stays blocked.

## 12. Controlled upper bounds

The dwell sweep is the schedule upper bound for a single exchange. Oracle greedy is a separate labelled bound: it sees the full memory map and the other agent's position, and it is myopic. It is not pooled with schedule results.

Selection scores for reciprocal swap, seed 0, development geometries:

| Dwell | Mean of min(gain A, gain B) | Per-geometry min gain |
|---:|---:|---|
| 200 | -10.77 | [-10.597675959346176, -10.93533976846959] |
| 300 | 19.09 | [19.403042339977247, 18.78301264102548] |
| 600 | 23.43 | [23.97926286230698, 22.8773598241402] |
| 400 | 35.18 | [35.50186886340484, 34.84891342279728] |
| 500 | 36.43 | [36.869333688512256, 35.985169241283785] |

Oracle greedy both-positive episodes: 2. Partner-cell occupation sums: [0, 0]. A zero means the oracle rested on its own deposit. That bound is self-conditioning with a full map, kept separate from the reciprocal claim.

## 13. Robustness and limitations

Seeds share the same open-loop actions. If substrate noise is absent, seeds repeat. That repetition is reported rather than treated as extra independent physical replicates. Held-out geometries were not used to choose the dwell. Deadlocked episodes are retained. Failed episodes, if any, are listed in `results/full/failures.json`.

Deadlocked evaluated episodes: 7.
Same-cell violations: 0.

One-site timing uses fixed travel allowances for the preassigned side cells. A geometry whose sides are off the resource patch makes the side harvest weak; that is a reported condition, not a discarded run.

## 14. Final decision

Classification **B**.

Secondary findings: D.

Both agents gain against matched local harvest when they exchange occupation of each other's deposit cells. On the open-loop reciprocal swap the actions stay identical when one agent's deposits are suppressed, and the beneficiary's recovery disappears. That exchange pays both agents on every tested geometry and seed at the chosen dwell. A deterministic reciprocal policy, which stops on its own memory and then follows a preassigned lane, also pays both agents on every tested geometry. Under that policy, suppression changes later actions, because the suppressed agent misses the memory stop and stays on its home cell, so the policy row is not the action-matched causal instrument. Return-to-own gains match the swap gains, so role rotation reproduces independent self-conditioning. Unmodified natural policies and the local substrate-aware policy pay no recovery on a partner cell. Adjacent halo rest loses to local harvest, two-cycle exchange is near zero or negative, and one-site alternation is mutual only where the side-cell baseline is weak. Mutual viability is conditional on the exchange convention and on a long enough deposit.

Labels: A mutual viability demonstrated; B conditional mutual viability; C receiver benefit only; D behavioural limitation; E economic or architectural limitation; F inconclusive.
