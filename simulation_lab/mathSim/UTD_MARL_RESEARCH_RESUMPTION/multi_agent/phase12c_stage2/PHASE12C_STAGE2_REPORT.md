# Phase 12C Stage 2 — Controlled scarcity, sequential sharing, and adjacent recovery

## 1. Executive verdict

**Primary classification: E.** Receiver net advantage against matched local harvest occurs only on scripted sequential schedules, and only in a restricted subset: both agents depositing in sequence for 200 steps, and single-builder sequential recovery when the local-harvest baseline is weak (scarce patch, or initial resource 1). The same sequential-recovery schedule loses to local harvest on an abundant center patch. Adjacent resting stays below the harvest rate. Natural policies do not clear the test. No paired episode pays both agents. Outcome A is not met, because the paying routes are open-loop schedules. Outcome D is not met, because those specific schedules do clear the receiver test.

Also supported by the same runs: C, B.

Outcome A is reserved for naturally reachable policies. Scripted schedules are diagnostic. Forced same-cell co-occupancy was not used. The Phase 12 joint-deposition result stays a separate controlled reference and is not merged into these numbers.

## 2. Research question

Can two agents, under the existing movement and reward rules, accumulate enough substrate memory at a shared location for one agent's deposition to produce a meaningful recovery benefit for the other, without forced same-cell co-occupancy?

## 3. Experimental constraints

- Production substrate equations, field definitions, harvest reward (0.1 at full yield), recovery reward (0.3 × M), regeneration, decay, movement, and observation semantics were not edited.
- No PPO and no new cooperation bonus.
- No forced same-cell start. The runner refuses identical start cells.
- `suppress_agents` was used only as a matched control.
- Reward-identity check: True, max residual 0.0.
- Contested-destination check: True. Join-from-distinct-cell blocked: True.
- Action codes match between the production env and the Phase 13A policy module: True.

## 4. Implementation and harness

Episodes run through `p12_common.make_env` (`BASELINE`, coupling on), the same frozen SCE path as Phase 12. The harness records `last_records` and checks a replica of the contested-destination rule against `env.pos` after every step. Phase 12A rules call `action_toward_resource` and `action_toward_signal` on production resource and memory. Phase 13A P2 and P4 are the published functions, fed an observation built with `WINDOW_OFFSETS`, `TRACE_SAT['C']`, `AGE_CAP`, and `HORIZON`, on the production grid. They are labeled `published_rule`, not as production-policy evidence. `diagnostic_seek_shared` is a diagnostic policy. Sequential, adjacent, corridor, and local-harvest routes are open-loop schedules.

Episodes completed: 106. Incomplete: 0. The suite was resumed after an interrupted pass; the report was rebuilt from the saved episode records.

## 5. Experiment-by-experiment methodology

- **E1** Natural and published rules on uniform, center-patch, scarce-patch, two-patch, bottleneck, and wide-patch layouts. Scarcity is an initial resource field. Regeneration is unchanged, so a scarce patch with cap 100 refills; a separate run sets the cap to 5.
- **E2** Wide patch, separated patches, and adjacent schedules. Memory at the deposition cell and at the resting cell are stored separately.
- **E3** Sequential recovery (builder leaves west, receiver then rests on the same cell), adjacent joint deposition, adjacent single-builder halo, and the Phase 12A natural baseline.
- **E4** `sharing_gain` subtracts a same-controller suppress control. `net_advantage` subtracts a same-start independent-harvest schedule (`local_split`, or `local_monopoly` on the bottleneck). Sender and receiver stay separate.
- **E5** Second seeds, a shifted start, initial resource 1, suppress-all, and one corridor deadlock recorded as a movement limitation.

## 6. Geometry and schedule definitions

| Name | Initial field |
| --- | --- |
| uniform | every cell at `initial_resource` |
| center_patch | 5×5 block at (14:19, 14:19) |
| scarce_patch | 3×3 block set to 5.0; cap remains `initial_resource` |
| two_patches | blocks at resource[8:12, 6:10] and resource[20:24, 22:26] |
| wide_patch | 7×7 block at (13:20, 13:20) |
| bottleneck | single cell (16, 16) |

Natural starts: (8, 16) and (24, 16), except scarce_patch at (10, 16) and (22, 16). Schedule starts: (16, 8) and (16, 24), so the builder can leave west onto x=10 while the receiver approaches along x=16. Shifted sequential start: (14, 8) and (18, 24).

## 7. Movement and occupancy

Movement-rule mismatches: 0. Same-cell steps from distinct starts: 0.
Deadlocked episodes: 6.
- `wide_patch_R100_resource_forager_dna_s0_supnone_st8-16_24-16` kind=natural steps=210 intervals=[[266, 329], [654, 799]]
- `wide_patch_R100_resource_forager_dna_s1_supnone_st8-16_24-16` kind=natural steps=210 intervals=[[266, 329], [654, 799]]
- `uniform_R100_corridor_deadlock_dna_s0_supnone_st16-8_16-24` kind=movement_limitation steps=793 intervals=[[7, 799]]
- `center_patch_R100_resource_forager_dna_s0_sup0_st8-16_24-16` kind=control steps=681 intervals=[[119, 799]]
- `scarce_patch_R100_resource_forager_dna_s0_sup0_st10-16_22-16` kind=control steps=121 intervals=[[677, 698], [701, 799]]
- `bottleneck_R100_resource_forager_dna_s0_sup0_st8-16_24-16` kind=control steps=681 intervals=[[119, 799]]

Denied-move counts and minimum Chebyshev distance are in each episode JSON. A head-on corridor is the movement-limitation episode; it is not treated as a substrate result.

## 8. Shared-site dwell

| Episode | Kind | Combined dwell | Longest consecutive shared | M at shared visit end | M center max | Recovery 0 | Recovery 1 | Total 0 | Total 1 | Joint cells | Deadlock | Same-cell |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | ---: |
| `bottleneck_R100_local_monopoly_dna_s0_supnone_st8-16_24-16` | control | 0 | 0 | null | 1.6150 | 0.0000 | 0.0000 | 87.1954 | 8.0000 | 0 | False | 0 |
| `bottleneck_R100_local_monopoly_dna_s1_supnone_st8-16_24-16` | control | 0 | 0 | null | 1.6150 | 0.0000 | 0.0000 | 87.1954 | 8.0000 | 0 | False | 0 |
| `bottleneck_R100_resource_forager_dna_s0_sup0_st8-16_24-16` | control | 0 | 0 | null | 0.0000 | 0.0000 | 0.0000 | 13.7800 | 9.9000 | 0 | True | 0 |
| `center_patch_R100_adjacent_joint_d200_s0_sup0_st16-8_16-24` | control | 400 | 200 | 0.3766 | 0.4016 | 0.0000 | 0.0000 | 27.9976 | 27.9955 | 1 | False | 0 |
| `center_patch_R100_adjacent_joint_d400_s0_sup0_st16-8_16-24` | control | 783 | 400 | 0.8724 | 0.8724 | 0.0000 | 0.0000 | 47.9977 | 46.2956 | 1 | False | 0 |
| `center_patch_R1_adjacent_joint_d200_s0_sup0_st16-8_16-24` | control | 400 | 200 | 0.3766 | 0.4016 | 0.0000 | 0.0000 | 12.9776 | 13.1152 | 1 | False | 0 |
| `center_patch_R100_adjacent_single_builder_d400_s0_sup0_st16-8_16-24` | control | 0 | 0 | null | 0.0000 | 0.0000 | 0.0000 | 48.0000 | 8.0000 | 0 | False | 0 |
| `center_patch_R1_adjacent_single_builder_d400_s0_sup0_st16-8_16-24` | control | 0 | 0 | null | 0.0000 | 0.0000 | 0.0000 | 16.9800 | 8.0000 | 0 | False | 0 |
| `center_patch_R100_local_split_dna_s0_supnone_st14-8_18-24` | control | 0 | 0 | null | 0.0132 | 0.0000 | 0.0000 | 87.3954 | 87.3954 | 0 | False | 0 |
| `center_patch_R100_local_split_dna_s0_supnone_st16-8_16-24` | control | 0 | 0 | null | 0.1415 | 0.0000 | 0.0000 | 87.3953 | 87.3953 | 0 | False | 0 |
| `center_patch_R100_local_split_dna_s0_supnone_st8-16_24-16` | control | 0 | 0 | null | 0.1415 | 0.0000 | 0.0000 | 87.3953 | 87.3953 | 0 | False | 0 |
| `center_patch_R100_local_split_dna_s1_supnone_st16-8_16-24` | control | 0 | 0 | null | 0.1415 | 0.0000 | 0.0000 | 87.3953 | 87.3953 | 0 | False | 0 |
| `center_patch_R100_local_split_dna_s1_supnone_st8-16_24-16` | control | 0 | 0 | null | 0.1415 | 0.0000 | 0.0000 | 87.3953 | 87.3953 | 0 | False | 0 |
| `center_patch_R1_local_split_dna_s0_supnone_st16-8_16-24` | control | 0 | 0 | null | 0.1415 | 0.0000 | 0.0000 | 30.4992 | 30.4992 | 0 | False | 0 |
| `center_patch_R1_local_split_dna_s0_supnone_st8-16_24-16` | control | 0 | 0 | null | 0.1415 | 0.0000 | 0.0000 | 30.4992 | 30.4992 | 0 | False | 0 |
| `center_patch_R100_resource_forager_dna_s0_sup0_st8-16_24-16` | control | 0 | 0 | null | 0.0000 | 0.0000 | 0.0000 | 13.7800 | 9.9000 | 0 | True | 0 |
| `center_patch_R100_sequential_both_deposit_d200_s0_sup01_st16-8_16-24` | control | 400 | 200 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 28.0000 | 28.0000 | 1 | False | 0 |
| `center_patch_R100_sequential_both_deposit_d200_s0_sup0_st16-8_16-24` | control | 400 | 200 | 0.3766 | 0.4016 | 0.0000 | 30.7367 | 28.0000 | 58.7322 | 1 | False | 0 |
| `center_patch_R100_sequential_both_deposit_d400_s0_sup0_st16-8_16-24` | control | 778 | 400 | 0.8599 | 0.8599 | 0.0000 | 0.0000 | 48.0000 | 45.7956 | 1 | False | 0 |
| `center_patch_R1_sequential_both_deposit_d200_s0_sup0_st16-8_16-24` | control | 400 | 200 | 0.3766 | 0.4016 | 0.0000 | 30.7367 | 12.9800 | 43.9520 | 1 | False | 0 |
| `center_patch_R100_sequential_recovery_d200_s0_sup01_st14-8_18-24` | control | 0 | 0 | null | 0.0000 | 0.0000 | 0.0000 | 28.0000 | 8.0000 | 0 | False | 0 |
| `center_patch_R100_sequential_recovery_d200_s0_sup01_st16-8_16-24` | control | 0 | 0 | null | 0.0000 | 0.0000 | 0.0000 | 28.0000 | 8.0000 | 0 | False | 0 |
| `center_patch_R100_sequential_recovery_d200_s0_sup0_st14-8_18-24` | control | 0 | 0 | null | 0.0000 | 0.0000 | 0.0000 | 28.0000 | 8.0000 | 0 | False | 0 |
| `center_patch_R100_sequential_recovery_d200_s0_sup0_st16-8_16-24` | control | 0 | 0 | null | 0.0000 | 0.0000 | 0.0000 | 28.0000 | 8.0000 | 0 | False | 0 |
| `center_patch_R100_sequential_recovery_d400_s0_sup0_st16-8_16-24` | control | 0 | 0 | null | 0.0000 | 0.0000 | 0.0000 | 48.0000 | 8.0000 | 0 | False | 0 |
| `center_patch_R1_sequential_recovery_d200_s0_sup0_st16-8_16-24` | control | 0 | 0 | null | 0.0000 | 0.0000 | 0.0000 | 12.9800 | 8.0000 | 0 | False | 0 |
| `scarce_patch_R100_local_split_dna_s0_supnone_st10-16_22-16` | control | 0 | 0 | null | 0.4742 | 0.0000 | 0.0000 | 34.4642 | 34.4642 | 0 | False | 0 |
| `scarce_patch_R100_local_split_dna_s0_supnone_st16-8_16-24` | control | 0 | 0 | null | 0.4731 | 0.0000 | 0.0000 | 34.4498 | 34.4498 | 0 | False | 0 |
| `scarce_patch_R100_local_split_dna_s1_supnone_st10-16_22-16` | control | 0 | 0 | null | 0.4742 | 0.0000 | 0.0000 | 34.4642 | 34.4642 | 0 | False | 0 |
| `scarce_patch_R5_local_split_dna_s0_supnone_st10-16_22-16` | control | 0 | 0 | null | 0.4742 | 0.0000 | 0.0000 | 34.3642 | 34.3642 | 0 | False | 0 |
| `scarce_patch_R100_resource_forager_dna_s0_sup0_st10-16_22-16` | control | 33 | 2 | 0.0197 | 0.0206 | 0.0000 | 0.0000 | 32.6774 | 28.8959 | 9 | True | 0 |
| `two_patches_R100_local_split_dna_s0_supnone_st8-16_24-16` | control | 0 | 0 | null | 0.0000 | 0.0000 | 0.0000 | 87.4954 | 87.5954 | 0 | False | 0 |
| `two_patches_R100_local_split_dna_s1_supnone_st8-16_24-16` | control | 0 | 0 | null | 0.0000 | 0.0000 | 0.0000 | 87.4954 | 87.5954 | 0 | False | 0 |
| `uniform_R100_local_split_dna_s0_supnone_st8-16_24-16` | control | 0 | 0 | null | 0.0000 | 0.0000 | 0.0000 | 87.9954 | 87.9954 | 0 | False | 0 |
| `uniform_R100_local_split_dna_s1_supnone_st8-16_24-16` | control | 0 | 0 | null | 0.0000 | 0.0000 | 0.0000 | 87.9954 | 87.9954 | 0 | False | 0 |
| `wide_patch_R100_local_split_dna_s0_supnone_st16-8_16-24` | control | 0 | 0 | null | 0.0169 | 0.0000 | 0.0000 | 87.4954 | 87.4954 | 0 | False | 0 |
| `wide_patch_R100_local_split_dna_s0_supnone_st8-16_24-16` | control | 0 | 0 | null | 0.0169 | 0.0000 | 0.0000 | 87.4954 | 87.4954 | 0 | False | 0 |
| `wide_patch_R100_local_split_dna_s1_supnone_st8-16_24-16` | control | 0 | 0 | null | 0.0169 | 0.0000 | 0.0000 | 87.4954 | 87.4954 | 0 | False | 0 |
| `wide_patch_R100_resource_forager_dna_s0_sup0_st8-16_24-16` | control | 0 | 0 | null | 0.0001 | 0.0000 | 0.0000 | 38.2800 | 42.8953 | 0 | False | 0 |
| `bottleneck_R100_diagnostic_seek_shared_dna_s0_supnone_st8-16_24-16` | diagnostic_policy | 0 | 0 | null | 1.5641 | 0.0000 | 0.0000 | 8.7975 | 83.8954 | 0 | False | 0 |
| `center_patch_R100_diagnostic_seek_shared_dna_s0_supnone_st8-16_24-16` | diagnostic_policy | 657 | 652 | 1.4410 | 0.0148 | 0.0000 | 0.0000 | 75.3962 | 13.9976 | 1 | False | 0 |
| `scarce_patch_R100_diagnostic_seek_shared_dna_s0_supnone_st10-16_22-16` | diagnostic_policy | 656 | 651 | 1.4334 | 0.2469 | 0.0000 | 0.0000 | 35.2115 | 13.1975 | 1 | False | 0 |
| `wide_patch_R100_diagnostic_seek_shared_dna_s0_supnone_st8-16_24-16` | diagnostic_policy | 610 | 605 | 1.3447 | 0.0000 | 0.0000 | 0.0000 | 72.7959 | 16.3976 | 1 | False | 0 |
| `center_patch_R100_adjacent_joint_d100_s0_supnone_st16-8_16-24` | diagnostic_schedule | 200 | 100 | 0.3778 | 0.4027 | 0.0000 | 0.0000 | 17.9948 | 17.9999 | 1 | False | 0 |
| `center_patch_R100_adjacent_joint_d200_s0_supnone_st16-8_16-24` | diagnostic_schedule | 400 | 200 | 0.9150 | 0.9315 | 12.4118 | 12.4118 | 40.4073 | 40.4117 | 1 | False | 0 |
| `center_patch_R100_adjacent_joint_d400_s0_supnone_st16-8_16-24` | diagnostic_schedule | 783 | 400 | 1.6031 | 1.6031 | 0.0000 | 0.0000 | 47.9953 | 46.2996 | 1 | False | 0 |
| `center_patch_R1_adjacent_joint_d200_s0_supnone_st16-8_16-24` | diagnostic_schedule | 400 | 200 | 0.9150 | 0.9315 | 12.4118 | 12.4118 | 26.3270 | 26.4159 | 1 | False | 0 |
| `center_patch_R100_adjacent_single_builder_d200_s0_supnone_st16-8_16-24` | diagnostic_schedule | 0 | 0 | null | 0.4016 | 0.0000 | 0.0000 | 27.9955 | 7.9976 | 0 | False | 0 |
| `center_patch_R100_adjacent_single_builder_d400_s0_supnone_st16-8_16-24` | diagnostic_schedule | 0 | 0 | null | 0.9307 | 12.7420 | 12.7420 | 60.7375 | 20.7396 | 0 | False | 0 |
| `center_patch_R100_adjacent_single_builder_d400_s1_supnone_st16-8_16-24` | diagnostic_schedule | 0 | 0 | null | 0.9307 | 12.7420 | 12.7420 | 60.7375 | 20.7396 | 0 | False | 0 |
| `center_patch_R1_adjacent_single_builder_d400_s0_supnone_st16-8_16-24` | diagnostic_schedule | 0 | 0 | null | 0.9307 | 12.7420 | 12.7420 | 32.3483 | 20.7396 | 0 | False | 0 |
| `center_patch_R100_sequential_both_deposit_d100_s0_supnone_st16-8_16-24` | diagnostic_schedule | 200 | 100 | 0.3775 | 0.4024 | 0.0000 | 47.7936 | 17.9955 | 65.7935 | 1 | False | 0 |
| `center_patch_R100_sequential_both_deposit_d200_s0_supnone_st16-8_16-24` | diagnostic_schedule | 400 | 200 | 0.9143 | 0.9308 | 0.0000 | 70.8284 | 27.9955 | 98.8283 | 1 | False | 0 |
| `center_patch_R100_sequential_both_deposit_d400_s0_supnone_st16-8_16-24` | diagnostic_schedule | 778 | 400 | 1.5956 | 1.5956 | 0.0000 | 0.0000 | 47.9955 | 45.7995 | 1 | False | 0 |
| `center_patch_R1_sequential_both_deposit_d200_s0_supnone_st16-8_16-24` | diagnostic_schedule | 400 | 200 | 0.9143 | 0.9308 | 0.0000 | 70.8284 | 13.9153 | 85.0108 | 1 | False | 0 |
| `center_patch_R100_sequential_recovery_d100_s0_supnone_st16-8_16-24` | diagnostic_schedule | 0 | 0 | null | 0.1362 | 0.0000 | 12.1475 | 17.9955 | 20.1475 | 0 | False | 0 |
| `center_patch_R100_sequential_recovery_d200_s0_supnone_st14-8_18-24` | diagnostic_schedule | 0 | 0 | null | 0.4016 | 0.0000 | 48.6304 | 27.9955 | 56.6303 | 0 | False | 0 |
| `center_patch_R100_sequential_recovery_d200_s0_supnone_st16-8_16-24` | diagnostic_schedule | 0 | 0 | null | 0.4016 | 0.0000 | 48.7851 | 27.9955 | 56.7851 | 0 | False | 0 |
| `center_patch_R100_sequential_recovery_d200_s1_supnone_st16-8_16-24` | diagnostic_schedule | 0 | 0 | null | 0.4016 | 0.0000 | 48.7851 | 27.9955 | 56.7851 | 0 | False | 0 |
| `center_patch_R100_sequential_recovery_d400_s0_supnone_st16-8_16-24` | diagnostic_schedule | 0 | 0 | null | 0.9307 | 0.0000 | 73.8061 | 47.9955 | 81.8061 | 0 | False | 0 |
| `center_patch_R1_sequential_recovery_d200_s0_supnone_st16-8_16-24` | diagnostic_schedule | 0 | 0 | null | 0.4016 | 0.0000 | 48.7851 | 13.9153 | 56.7851 | 0 | False | 0 |
| `scarce_patch_R100_sequential_both_deposit_d200_s0_supnone_st16-8_16-24` | diagnostic_schedule | 400 | 200 | 0.9143 | 0.9308 | 0.0000 | 70.8284 | 18.0753 | 85.0108 | 1 | False | 0 |
| `scarce_patch_R100_sequential_recovery_d200_s0_supnone_st16-8_16-24` | diagnostic_schedule | 0 | 0 | null | 0.4016 | 0.0000 | 48.7851 | 18.0753 | 56.7851 | 0 | False | 0 |
| `wide_patch_R100_sequential_both_deposit_d200_s0_supnone_st16-8_16-24` | diagnostic_schedule | 400 | 200 | 0.9143 | 0.9308 | 0.0000 | 70.8284 | 27.9955 | 98.8283 | 1 | False | 0 |
| `wide_patch_R100_sequential_recovery_d200_s0_supnone_st16-8_16-24` | diagnostic_schedule | 0 | 0 | null | 0.4016 | 0.0000 | 48.7851 | 27.9955 | 56.7851 | 0 | False | 0 |
| `uniform_R100_corridor_deadlock_dna_s0_supnone_st16-8_16-24` | movement_limitation | 0 | 0 | null | 0.0000 | 0.0000 | 0.0000 | 8.0000 | 8.0000 | 0 | True | 0 |
| `bottleneck_R100_harvest_in_place_dna_s0_supnone_st8-16_24-16` | natural | 0 | 0 | null | 0.0000 | 0.0000 | 0.0000 | 29.6759 | 29.6759 | 0 | False | 0 |
| `bottleneck_R100_resource_forager_dna_s0_supnone_st8-16_24-16` | natural | 0 | 0 | null | 1.5641 | 0.0000 | 0.0000 | 31.6996 | 83.8954 | 0 | False | 0 |
| `bottleneck_R100_resource_forager_dna_s1_supnone_st8-16_24-16` | natural | 0 | 0 | null | 1.5641 | 0.0000 | 0.0000 | 31.6996 | 83.8954 | 0 | False | 0 |
| `bottleneck_R100_substrate_ascent_dna_s0_supnone_st8-16_24-16` | natural | 0 | 0 | null | 0.0000 | 0.0000 | 0.0000 | 8.0000 | 8.0000 | 0 | False | 0 |
| `bottleneck_R100_trace_follow_rest_dna_s0_supnone_st8-16_24-16` | natural | 0 | 0 | null | 0.0000 | 49.4015 | 49.4015 | 62.3168 | 62.3168 | 0 | False | 0 |
| `center_patch_R100_harvest_in_place_dna_s0_supnone_st8-16_24-16` | natural | 0 | 0 | null | 0.0000 | 0.0000 | 0.0000 | 29.6759 | 29.6759 | 0 | False | 0 |
| `center_patch_R100_resource_forager_dna_s0_supnone_st8-16_24-16` | natural | 0 | 0 | null | 0.0129 | 0.0000 | 0.0000 | 32.5998 | 40.3956 | 0 | False | 0 |
| `center_patch_R100_resource_forager_dna_s1_supnone_st8-16_24-16` | natural | 0 | 0 | null | 0.0129 | 0.0000 | 0.0000 | 32.5998 | 40.3956 | 0 | False | 0 |
| `center_patch_R1_resource_forager_dna_s0_supnone_st8-16_24-16` | natural | 2 | 1 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 46.1995 | 46.3995 | 5 | False | 0 |
| `center_patch_R100_substrate_ascent_dna_s0_supnone_st8-16_24-16` | natural | 0 | 0 | null | 0.0000 | 0.0000 | 0.0000 | 8.0000 | 8.0000 | 0 | False | 0 |
| `center_patch_R100_trace_follow_rest_dna_s0_supnone_st8-16_24-16` | natural | 0 | 0 | null | 0.0000 | 49.4015 | 49.4015 | 62.3168 | 62.3168 | 0 | False | 0 |
| `scarce_patch_R100_harvest_in_place_dna_s0_supnone_st10-16_22-16` | natural | 0 | 0 | null | 0.0000 | 0.0000 | 0.0000 | 29.6759 | 29.6759 | 0 | False | 0 |
| `scarce_patch_R100_resource_forager_dna_s0_supnone_st10-16_22-16` | natural | 0 | 0 | null | 0.0858 | 0.0000 | 0.0000 | 31.6999 | 37.6954 | 0 | False | 0 |
| `scarce_patch_R100_resource_forager_dna_s1_supnone_st10-16_22-16` | natural | 0 | 0 | null | 0.0858 | 0.0000 | 0.0000 | 31.6999 | 37.6954 | 0 | False | 0 |
| `scarce_patch_R5_resource_forager_dna_s0_supnone_st10-16_22-16` | natural | 188 | 2 | 0.4764 | 0.4664 | 0.0000 | 0.0000 | 37.2989 | 43.2957 | 2 | False | 0 |
| `scarce_patch_R100_substrate_ascent_dna_s0_supnone_st10-16_22-16` | natural | 0 | 0 | null | 0.0000 | 0.0000 | 0.0000 | 8.0000 | 8.0000 | 0 | False | 0 |
| `scarce_patch_R100_trace_follow_rest_dna_s0_supnone_st10-16_22-16` | natural | 0 | 0 | null | 0.0000 | 49.4015 | 49.4015 | 62.3168 | 62.3168 | 0 | False | 0 |
| `two_patches_R100_harvest_in_place_dna_s0_supnone_st8-16_24-16` | natural | 0 | 0 | null | 0.0000 | 0.0000 | 0.0000 | 29.6759 | 29.6759 | 0 | False | 0 |
| `two_patches_R100_resource_forager_dna_s0_supnone_st8-16_24-16` | natural | 0 | 0 | null | 0.0000 | 0.0000 | 0.0000 | 42.7954 | 39.0952 | 0 | False | 0 |
| `two_patches_R100_resource_forager_dna_s1_supnone_st8-16_24-16` | natural | 0 | 0 | null | 0.0000 | 0.0000 | 0.0000 | 42.7954 | 39.0952 | 0 | False | 0 |
| `two_patches_R100_substrate_ascent_dna_s0_supnone_st8-16_24-16` | natural | 0 | 0 | null | 0.0000 | 0.0000 | 0.0000 | 8.0000 | 8.0000 | 0 | False | 0 |
| `two_patches_R100_trace_follow_rest_dna_s0_supnone_st8-16_24-16` | natural | 0 | 0 | null | 0.0000 | 49.4015 | 49.4015 | 62.3168 | 62.3168 | 0 | False | 0 |
| `uniform_R100_harvest_in_place_dna_s0_supnone_st8-16_24-16` | natural | 0 | 0 | null | 0.0000 | 0.0000 | 0.0000 | 87.9954 | 87.9954 | 0 | False | 0 |
| `uniform_R100_resource_forager_dna_s0_supnone_st8-16_24-16` | natural | 0 | 0 | null | 0.0000 | 0.0000 | 0.0000 | 47.9994 | 47.9995 | 0 | False | 0 |
| `uniform_R100_resource_forager_dna_s1_supnone_st8-16_24-16` | natural | 0 | 0 | null | 0.0000 | 0.0000 | 0.0000 | 47.9994 | 47.9995 | 0 | False | 0 |
| `uniform_R100_substrate_ascent_dna_s0_supnone_st8-16_24-16` | natural | 0 | 0 | null | 0.0000 | 0.0000 | 0.0000 | 8.0000 | 8.0000 | 0 | False | 0 |
| `uniform_R100_trace_follow_rest_dna_s0_supnone_st8-16_24-16` | natural | 0 | 0 | null | 0.0000 | 49.4015 | 49.4015 | 77.3971 | 77.3971 | 0 | False | 0 |
| `wide_patch_R100_harvest_in_place_dna_s0_supnone_st8-16_24-16` | natural | 0 | 0 | null | 0.0000 | 0.0000 | 0.0000 | 29.6759 | 29.6759 | 0 | False | 0 |
| `wide_patch_R100_resource_forager_dna_s0_supnone_st8-16_24-16` | natural | 63 | 1 | 0.0968 | 0.0006 | 0.0000 | 0.0000 | 28.1949 | 31.2943 | 28 | True | 0 |
| `wide_patch_R100_resource_forager_dna_s1_supnone_st8-16_24-16` | natural | 63 | 1 | 0.0968 | 0.0006 | 0.0000 | 0.0000 | 28.1949 | 31.2943 | 28 | True | 0 |
| `wide_patch_R100_substrate_ascent_dna_s0_supnone_st8-16_24-16` | natural | 0 | 0 | null | 0.0000 | 0.0000 | 0.0000 | 8.0000 | 8.0000 | 0 | False | 0 |
| `wide_patch_R100_trace_follow_rest_dna_s0_supnone_st8-16_24-16` | natural | 0 | 0 | null | 0.0000 | 49.4015 | 49.4015 | 62.3168 | 62.3168 | 0 | False | 0 |
| `bottleneck_R100_P2_depletion_aware_dna_s0_supnone_st8-16_24-16` | published_rule | 0 | 0 | null | 1.6150 | 0.0000 | 0.0000 | 7.9968 | 87.1954 | 0 | False | 0 |
| `bottleneck_R100_P4_memory_revisitation_dna_s0_supnone_st8-16_24-16` | published_rule | 0 | 0 | null | 1.6150 | 0.0000 | 0.0000 | 7.9992 | 87.1954 | 0 | False | 0 |
| `center_patch_R100_P2_depletion_aware_dna_s0_supnone_st8-16_24-16` | published_rule | 0 | 0 | null | 0.1360 | 0.0000 | 0.0000 | 82.5954 | 87.3954 | 0 | False | 0 |
| `center_patch_R100_P4_memory_revisitation_dna_s0_supnone_st8-16_24-16` | published_rule | 0 | 0 | null | 0.1360 | 0.0000 | 0.0000 | 82.5954 | 87.3954 | 0 | False | 0 |
| `scarce_patch_R100_P2_depletion_aware_dna_s0_supnone_st10-16_22-16` | published_rule | 0 | 0 | null | 0.0000 | 0.0000 | 0.0000 | 8.0000 | 8.0000 | 0 | False | 0 |
| `scarce_patch_R100_P4_memory_revisitation_dna_s0_supnone_st10-16_22-16` | published_rule | 0 | 0 | null | 0.0000 | 0.0000 | 0.0000 | 8.0000 | 8.0000 | 0 | False | 0 |
| `wide_patch_R100_P2_depletion_aware_dna_s0_supnone_st8-16_24-16` | published_rule | 0 | 0 | null | 0.0159 | 0.0000 | 0.0000 | 82.6954 | 87.4954 | 0 | False | 0 |
| `wide_patch_R100_P4_memory_revisitation_dna_s0_supnone_st8-16_24-16` | published_rule | 0 | 0 | null | 0.0159 | 0.0000 | 0.0000 | 82.6954 | 87.4954 | 0 | False | 0 |

Combined dwell counts harvest steps by either agent on one cell. It is not the sum of map-wide visits. Consecutive dwell is the longest run of successive harvest steps on that cell. Per-cell visit lists, gaps, and M at visit end are in `joint_cells_top` inside each episode file.

## 9. Substrate memory

Break-even memory for recovery to beat a full harvest step is M > 0.333333, because recovery pays 0.3 × M and a full harvest pays 0.1.

| Episode | M center max | M center final | Gate latency | Agent1 M at adjacent recovery | Center deposits |
| --- | ---: | ---: | ---: | ---: | --- |
| `center_patch_R100_sequential_recovery_d100_s0_supnone_st16-8_16-24` | 0.1362 | 0.0804 | 77 | null | [100, 0] |
| `center_patch_R100_sequential_both_deposit_d100_s0_supnone_st16-8_16-24` | 0.4024 | 0.2612 | 83 | null | [100, 100] |
| `center_patch_R100_sequential_recovery_d200_s0_supnone_st16-8_16-24` | 0.4016 | 0.2578 | 83 | null | [200, 0] |
| `center_patch_R100_sequential_both_deposit_d200_s0_supnone_st16-8_16-24` | 0.9308 | 0.7162 | 85 | null | [200, 200] |
| `center_patch_R100_sequential_recovery_d400_s0_supnone_st16-8_16-24` | 0.9307 | 0.7083 | 85 | null | [400, 0] |
| `center_patch_R100_sequential_both_deposit_d400_s0_supnone_st16-8_16-24` | 1.5956 | 1.5956 | null | null | [400, 378] |
| `center_patch_R100_adjacent_joint_d100_s0_supnone_st16-8_16-24` | 0.4027 | 0.2604 | null | null | [100, 100] |
| `center_patch_R100_adjacent_joint_d200_s0_supnone_st16-8_16-24` | 0.9315 | 0.7139 | 86 | 0.1399 | [200, 200] |
| `center_patch_R100_adjacent_joint_d400_s0_supnone_st16-8_16-24` | 1.6031 | 1.6031 | null | null | [400, 383] |
| `center_patch_R100_adjacent_single_builder_d200_s0_supnone_st16-8_16-24` | 0.4016 | 0.2578 | null | null | [200, 0] |
| `center_patch_R100_adjacent_single_builder_d400_s0_supnone_st16-8_16-24` | 0.9307 | 0.7083 | 86 | 0.1394 | [400, 0] |
| `wide_patch_R100_sequential_recovery_d200_s0_supnone_st16-8_16-24` | 0.4016 | 0.2578 | 83 | null | [200, 0] |
| `wide_patch_R100_sequential_both_deposit_d200_s0_supnone_st16-8_16-24` | 0.9308 | 0.7162 | 85 | null | [200, 200] |
| `scarce_patch_R100_sequential_recovery_d200_s0_supnone_st16-8_16-24` | 0.4016 | 0.2578 | 83 | null | [200, 0] |
| `scarce_patch_R100_sequential_both_deposit_d200_s0_supnone_st16-8_16-24` | 0.9308 | 0.7162 | 85 | null | [200, 200] |
| `center_patch_R100_sequential_recovery_d200_s1_supnone_st16-8_16-24` | 0.4016 | 0.2578 | 83 | null | [200, 0] |
| `center_patch_R100_adjacent_single_builder_d400_s1_supnone_st16-8_16-24` | 0.9307 | 0.7083 | 86 | 0.1394 | [400, 0] |
| `center_patch_R100_sequential_recovery_d200_s0_supnone_st14-8_18-24` | 0.4016 | 0.2582 | 83 | null | [200, 0] |
| `center_patch_R1_sequential_recovery_d200_s0_supnone_st16-8_16-24` | 0.4016 | 0.2578 | 83 | null | [200, 0] |
| `center_patch_R1_sequential_both_deposit_d200_s0_supnone_st16-8_16-24` | 0.9308 | 0.7162 | 85 | null | [200, 200] |
| `center_patch_R1_adjacent_single_builder_d400_s0_supnone_st16-8_16-24` | 0.9307 | 0.7083 | 86 | 0.1394 | [400, 0] |
| `center_patch_R1_adjacent_joint_d200_s0_supnone_st16-8_16-24` | 0.9315 | 0.7139 | 86 | 0.1399 | [200, 200] |

## 10. Recovery eligibility

Eligibility is the production gate: A < 0.01 and M > 0.1. Ineligible steps with M > 0.1 are counted per agent. Gate latency is the step gap from the last center harvest to the next eligible recovery on the center or a flank.

| Episode | Eligible 0 | Ineligible M>0.1 (0) | Eligible 1 | Ineligible M>0.1 (1) | Gate latency |
| --- | ---: | ---: | ---: | ---: | ---: |
| `center_patch_R100_sequential_recovery_d100_s0_supnone_st16-8_16-24` | 0 | 5 | 349 | 63 | 77 |
| `center_patch_R100_sequential_both_deposit_d100_s0_supnone_st16-8_16-24` | 0 | 5 | 496 | 183 | 83 |
| `center_patch_R100_sequential_recovery_d200_s0_supnone_st16-8_16-24` | 0 | 105 | 510 | 69 | 83 |
| `center_patch_R100_sequential_both_deposit_d200_s0_supnone_st16-8_16-24` | 0 | 105 | 294 | 285 | 85 |
| `center_patch_R100_sequential_recovery_d400_s0_supnone_st16-8_16-24` | 0 | 306 | 308 | 72 | 85 |
| `center_patch_R100_sequential_both_deposit_d400_s0_supnone_st16-8_16-24` | 0 | 306 | 0 | 380 | null |
| `center_patch_R100_adjacent_joint_d100_s0_supnone_st16-8_16-24` | 0 | 5 | 0 | 101 | null |
| `center_patch_R100_adjacent_joint_d200_s0_supnone_st16-8_16-24` | 298 | 244 | 298 | 286 | 86 |
| `center_patch_R100_adjacent_joint_d400_s0_supnone_st16-8_16-24` | 0 | 697 | 0 | 385 | null |
| `center_patch_R100_adjacent_single_builder_d200_s0_supnone_st16-8_16-24` | 0 | 105 | 0 | 0 | null |
| `center_patch_R100_adjacent_single_builder_d400_s0_supnone_st16-8_16-24` | 307 | 390 | 307 | 137 | 86 |
| `wide_patch_R100_sequential_recovery_d200_s0_supnone_st16-8_16-24` | 0 | 105 | 510 | 69 | 83 |
| `wide_patch_R100_sequential_both_deposit_d200_s0_supnone_st16-8_16-24` | 0 | 105 | 294 | 285 | 85 |
| `scarce_patch_R100_sequential_recovery_d200_s0_supnone_st16-8_16-24` | 0 | 105 | 510 | 69 | 83 |
| `scarce_patch_R100_sequential_both_deposit_d200_s0_supnone_st16-8_16-24` | 0 | 105 | 294 | 285 | 85 |
| `center_patch_R100_sequential_recovery_d200_s1_supnone_st16-8_16-24` | 0 | 105 | 510 | 69 | 83 |
| `center_patch_R100_adjacent_single_builder_d400_s1_supnone_st16-8_16-24` | 307 | 390 | 307 | 137 | 86 |
| `center_patch_R100_sequential_recovery_d200_s0_supnone_st14-8_18-24` | 0 | 105 | 508 | 67 | 83 |
| `center_patch_R1_sequential_recovery_d200_s0_supnone_st16-8_16-24` | 0 | 105 | 510 | 69 | 83 |
| `center_patch_R1_sequential_both_deposit_d200_s0_supnone_st16-8_16-24` | 0 | 105 | 294 | 285 | 85 |
| `center_patch_R1_adjacent_single_builder_d400_s0_supnone_st16-8_16-24` | 307 | 390 | 307 | 137 | 86 |
| `center_patch_R1_adjacent_joint_d200_s0_supnone_st16-8_16-24` | 298 | 244 | 298 | 286 | 86 |

## 11. Reward and opportunity cost

`net_advantage` is condition total minus the matched local-harvest total, per agent. Actions differ, so this is a behavioral comparison. `sharing_gain_from_agent0_deposit` is condition total minus the same controller with agent 0's deposit suppressed. A pure substrate attribution is claimed only when the action arrays match.

| Episode | Local | Net 0 | Net 1 | Actions match suppress-0 | Gain from agent0 deposit (0, 1) |
| --- | --- | ---: | ---: | --- | --- |
| `uniform_R100_resource_forager_dna_s0_supnone_st8-16_24-16` | local_split | -39.9960 | -39.9959 | null | null |
| `uniform_R100_resource_forager_dna_s1_supnone_st8-16_24-16` | local_split | -39.9960 | -39.9959 | null | null |
| `uniform_R100_trace_follow_rest_dna_s0_supnone_st8-16_24-16` | local_split | -10.5983 | -10.5983 | null | null |
| `uniform_R100_substrate_ascent_dna_s0_supnone_st8-16_24-16` | local_split | -79.9954 | -79.9954 | null | null |
| `uniform_R100_harvest_in_place_dna_s0_supnone_st8-16_24-16` | local_split | 0.0000 | 0.0000 | null | null |
| `center_patch_R100_resource_forager_dna_s0_supnone_st8-16_24-16` | local_split | -54.7956 | -46.9997 | false | 18.8198, 30.4956 |
| `center_patch_R100_resource_forager_dna_s1_supnone_st8-16_24-16` | local_split | -54.7956 | -46.9997 | null | null |
| `center_patch_R100_trace_follow_rest_dna_s0_supnone_st8-16_24-16` | local_split | -25.0785 | -25.0785 | null | null |
| `center_patch_R100_substrate_ascent_dna_s0_supnone_st8-16_24-16` | local_split | -79.3953 | -79.3953 | null | null |
| `center_patch_R100_harvest_in_place_dna_s0_supnone_st8-16_24-16` | local_split | -57.7194 | -57.7194 | null | null |
| `scarce_patch_R100_resource_forager_dna_s0_supnone_st10-16_22-16` | local_split | -2.7643 | 3.2312 | false | -0.9775, 8.7995 |
| `scarce_patch_R100_resource_forager_dna_s1_supnone_st10-16_22-16` | local_split | -2.7643 | 3.2312 | null | null |
| `scarce_patch_R100_trace_follow_rest_dna_s0_supnone_st10-16_22-16` | local_split | 27.8526 | 27.8526 | null | null |
| `scarce_patch_R100_substrate_ascent_dna_s0_supnone_st10-16_22-16` | local_split | -26.4642 | -26.4642 | null | null |
| `scarce_patch_R100_harvest_in_place_dna_s0_supnone_st10-16_22-16` | local_split | -4.7883 | -4.7883 | null | null |
| `two_patches_R100_resource_forager_dna_s0_supnone_st8-16_24-16` | local_split | -44.7000 | -48.5001 | null | null |
| `two_patches_R100_resource_forager_dna_s1_supnone_st8-16_24-16` | local_split | -44.7000 | -48.5001 | null | null |
| `two_patches_R100_trace_follow_rest_dna_s0_supnone_st8-16_24-16` | local_split | -25.1785 | -25.2785 | null | null |
| `two_patches_R100_substrate_ascent_dna_s0_supnone_st8-16_24-16` | local_split | -79.4954 | -79.5954 | null | null |
| `two_patches_R100_harvest_in_place_dna_s0_supnone_st8-16_24-16` | local_split | -57.8194 | -57.9194 | null | null |
| `bottleneck_R100_resource_forager_dna_s0_supnone_st8-16_24-16` | local_monopoly | -55.4958 | 75.8954 | false | 17.9196, 73.9954 |
| `bottleneck_R100_resource_forager_dna_s1_supnone_st8-16_24-16` | local_monopoly | -55.4958 | 75.8954 | null | null |
| `bottleneck_R100_trace_follow_rest_dna_s0_supnone_st8-16_24-16` | local_monopoly | -24.8785 | 54.3168 | null | null |
| `bottleneck_R100_substrate_ascent_dna_s0_supnone_st8-16_24-16` | local_monopoly | -79.1954 | 0.0000 | null | null |
| `bottleneck_R100_harvest_in_place_dna_s0_supnone_st8-16_24-16` | local_monopoly | -57.5194 | 21.6759 | null | null |
| `wide_patch_R100_resource_forager_dna_s0_supnone_st8-16_24-16` | local_split | -59.3005 | -56.2010 | false | -10.0851, -11.6010 |
| `wide_patch_R100_resource_forager_dna_s1_supnone_st8-16_24-16` | local_split | -59.3005 | -56.2010 | null | null |
| `wide_patch_R100_trace_follow_rest_dna_s0_supnone_st8-16_24-16` | local_split | -25.1785 | -25.1785 | null | null |
| `wide_patch_R100_substrate_ascent_dna_s0_supnone_st8-16_24-16` | local_split | -79.4954 | -79.4954 | null | null |
| `wide_patch_R100_harvest_in_place_dna_s0_supnone_st8-16_24-16` | local_split | -57.8194 | -57.8194 | null | null |
| `scarce_patch_R5_resource_forager_dna_s0_supnone_st10-16_22-16` | local_split | 2.9347 | 8.9315 | null | null |
| `center_patch_R100_diagnostic_seek_shared_dna_s0_supnone_st8-16_24-16` | local_split | -11.9991 | -73.3977 | null | null |
| `scarce_patch_R100_diagnostic_seek_shared_dna_s0_supnone_st10-16_22-16` | local_split | 0.7473 | -21.2667 | null | null |
| `wide_patch_R100_diagnostic_seek_shared_dna_s0_supnone_st8-16_24-16` | local_split | -14.6994 | -71.0978 | null | null |
| `bottleneck_R100_diagnostic_seek_shared_dna_s0_supnone_st8-16_24-16` | local_monopoly | -78.3978 | 75.8954 | null | null |
| `center_patch_R100_sequential_recovery_d100_s0_supnone_st16-8_16-24` | local_split | -69.3998 | -67.2478 | null | null |
| `center_patch_R100_sequential_both_deposit_d100_s0_supnone_st16-8_16-24` | local_split | -69.3998 | -21.6018 | null | null |
| `center_patch_R100_sequential_recovery_d200_s0_supnone_st16-8_16-24` | local_split | -59.3998 | -30.6103 | true | -0.0045, 48.7851 |
| `center_patch_R100_sequential_both_deposit_d200_s0_supnone_st16-8_16-24` | local_split | -59.3999 | 11.4330 | true | -0.0045, 40.0961 |
| `center_patch_R100_sequential_recovery_d400_s0_supnone_st16-8_16-24` | local_split | -39.3998 | -5.5892 | true | -0.0045, 73.8061 |
| `center_patch_R100_sequential_both_deposit_d400_s0_supnone_st16-8_16-24` | local_split | -39.3999 | -41.5959 | true | -0.0045, 0.0039 |
| `center_patch_R100_adjacent_joint_d100_s0_supnone_st16-8_16-24` | local_split | -69.4006 | -69.3955 | null | null |
| `center_patch_R100_adjacent_joint_d200_s0_supnone_st16-8_16-24` | local_split | -46.9881 | -46.9836 | true | 12.4097, 12.4163 |
| `center_patch_R100_adjacent_joint_d400_s0_supnone_st16-8_16-24` | local_split | -39.4001 | -41.0958 | true | -0.0024, 0.0040 |
| `center_patch_R100_adjacent_single_builder_d200_s0_supnone_st16-8_16-24` | local_split | -59.3999 | -79.3978 | null | null |
| `center_patch_R100_adjacent_single_builder_d400_s0_supnone_st16-8_16-24` | local_split | -26.6579 | -66.6558 | true | 12.7375, 12.7396 |
| `wide_patch_R100_sequential_recovery_d200_s0_supnone_st16-8_16-24` | local_split | -59.4998 | -30.7103 | null | null |
| `wide_patch_R100_sequential_both_deposit_d200_s0_supnone_st16-8_16-24` | local_split | -59.4999 | 11.3330 | null | null |
| `scarce_patch_R100_sequential_recovery_d200_s0_supnone_st16-8_16-24` | local_split | -16.3745 | 22.3352 | null | null |
| `scarce_patch_R100_sequential_both_deposit_d200_s0_supnone_st16-8_16-24` | local_split | -16.3745 | 50.5610 | null | null |
| `center_patch_R100_sequential_recovery_d200_s1_supnone_st16-8_16-24` | local_split | -59.3998 | -30.6103 | null | null |
| `center_patch_R100_adjacent_single_builder_d400_s1_supnone_st16-8_16-24` | local_split | -26.6579 | -66.6558 | null | null |
| `center_patch_R100_sequential_recovery_d200_s0_supnone_st14-8_18-24` | local_split | -59.3998 | -30.7650 | true | -0.0045, 48.6303 |
| `center_patch_R1_sequential_recovery_d200_s0_supnone_st16-8_16-24` | local_split | -16.5839 | 26.2859 | true | 0.9353, 48.7851 |
| `center_patch_R1_sequential_both_deposit_d200_s0_supnone_st16-8_16-24` | local_split | -16.5839 | 54.5116 | true | 0.9353, 41.0588 |
| `center_patch_R1_adjacent_single_builder_d400_s0_supnone_st16-8_16-24` | local_split | 1.8491 | -9.7596 | true | 15.3683, 12.7396 |
| `center_patch_R1_adjacent_joint_d200_s0_supnone_st16-8_16-24` | local_split | -4.1721 | -4.0833 | true | 13.3495, 13.3006 |
| `center_patch_R1_resource_forager_dna_s0_supnone_st8-16_24-16` | local_split | 15.7003 | 15.9003 | null | null |

## 12. Matched-control comparisons

Local controls use the same geometry, initial resource, seed, duration, and start cells. On every geometry except the bottleneck, each agent harvests its own nearest resource cell (`local_split`). On the bottleneck, agent 0 harvests the only resource cell and agent 1 rests (`local_monopoly`). Suppress controls keep the controller and withhold deposition.

## 13. Robustness

Seed 1 repeats sequential recovery at dwell 200 and adjacent single-builder at dwell 400 on the center patch. A shifted sequential start and initial-resource 1 repeats are in the episode table. Substrate noise is seeded; the schedules are deterministic given the start cells.

## 14. Failed experiments and deadlocks

No incomplete episodes.
Deadlocks were retained in the dwell and reward tables.

## 15. Limitations

- Regeneration (0.02 per step, inhibited by activation and depth) refills empty cells up to `initial_resource`. A scarce patch with cap 100 does not stay empty for 800 steps. That is measured, not removed.
- P2 and P4 see a reconstructed observation. Trace saturation for model C clips memory near 0.0138 to 1, so the published trace floor treats almost any deposit as a fresh trace. These runs are labeled published rules on production fields.
- `substrate_ascent` and `trace_follow_rest` read raw memory. On a flat zero field, ascent rests.
- `net_advantage` changes behavior as well as substrate. Only matching action arrays support a substrate-only gain.
- Adjacent memory is the halo at the resting cell. It is not the memory at the source cell.
- One corridor episode documents the head-on deadlock. It is a movement-rule limitation.
- Timesteps are not treated as independent samples. Each row is one episode.

## 16. Final interpretation

1. **Does scarcity cause convergence?** Inter-agent Chebyshev distance for `resource_forager`, seed 0, cap 100:
   - uniform: mean distance 15.04, minimum 12, fraction ≤ 1 = 0.000, mean distance to region [0.0, 0.0], joint cells 0.
   - center_patch: mean distance 12.09, minimum 5, fraction ≤ 1 = 0.000, mean distance to region [9.575, 0.50375], joint cells 0.
   - scarce_patch: mean distance 11.89, minimum 4, fraction ≤ 1 = 0.000, mean distance to region [10.84625, 0.49875], joint cells 0.
   - two_patches: mean distance 15.46, minimum 7, fraction ≤ 1 = 0.000, mean distance to region [0.01875, 2.0375], joint cells 0.
   - bottleneck: mean distance 12.33, minimum 4, fraction ≤ 1 = 0.000, mean distance to region [12.18875, 0.62125], joint cells 0.
   - wide_patch: mean distance 4.38, minimum 1, fraction ≤ 1 = 0.316, mean distance to region [1.90125, 0.44875], joint cells 28.
   - scarce_patch cap 5: mean distance 6.40, joint cells 2, final patch minimum resource 5.442385677279179.

2. **Does convergence produce shared-site deposition?** Natural episodes with at least one jointly harvested cell: 4.
   `wide_patch_R100_resource_forager_dna_s0_supnone_st8-16_24-16`, `wide_patch_R100_resource_forager_dna_s1_supnone_st8-16_24-16`, `scarce_patch_R5_resource_forager_dna_s0_supnone_st10-16_22-16`, `center_patch_R1_resource_forager_dna_s0_supnone_st8-16_24-16`

3. **Can sequential visits accumulate enough M?**
   - `center_patch_R100_sequential_recovery_d100_s0_supnone_st16-8_16-24`: center deposits [100, 0], M max 0.1362, M final 0.0804, combined dwell 0, consecutive shared 0, solitary consecutive 100.
   - `center_patch_R100_sequential_recovery_d200_s0_supnone_st16-8_16-24`: center deposits [200, 0], M max 0.4016, M final 0.2578, combined dwell 0, consecutive shared 0, solitary consecutive 200.
   - `center_patch_R100_sequential_recovery_d400_s0_supnone_st16-8_16-24`: center deposits [400, 0], M max 0.9307, M final 0.7083, combined dwell 0, consecutive shared 0, solitary consecutive 400.
   - `wide_patch_R100_sequential_recovery_d200_s0_supnone_st16-8_16-24`: center deposits [200, 0], M max 0.4016, M final 0.2578, combined dwell 0, consecutive shared 0, solitary consecutive 200.
   - `scarce_patch_R100_sequential_recovery_d200_s0_supnone_st16-8_16-24`: center deposits [200, 0], M max 0.4016, M final 0.2578, combined dwell 0, consecutive shared 0, solitary consecutive 200.
   - `center_patch_R100_sequential_recovery_d200_s1_supnone_st16-8_16-24`: center deposits [200, 0], M max 0.4016, M final 0.2578, combined dwell 0, consecutive shared 0, solitary consecutive 200.
   - `center_patch_R100_sequential_recovery_d200_s0_supnone_st14-8_18-24`: center deposits [200, 0], M max 0.4016, M final 0.2582, combined dwell 0, consecutive shared 0, solitary consecutive 200.
   - `center_patch_R1_sequential_recovery_d200_s0_supnone_st16-8_16-24`: center deposits [200, 0], M max 0.4016, M final 0.2578, combined dwell 0, consecutive shared 0, solitary consecutive 200.

4. **Can adjacent agents both receive recovery from one built region?**
   - `center_patch_R100_adjacent_joint_d100_s0_supnone_st16-8_16-24` source M max 0.4027; agent 0: rest 691, recovery 0.0000, per rest step 0.0000, M at receiver null; agent 1: rest 582, recovery 0.0000, per rest step 0.0000, M at receiver null
   - `center_patch_R100_adjacent_joint_d200_s0_supnone_st16-8_16-24` source M max 0.9315; agent 0: rest 591, recovery 12.4118, per rest step 0.0210, M at receiver 0.1399; agent 1: rest 382, recovery 12.4118, per rest step 0.0325, M at receiver 0.1399
   - `center_patch_R100_adjacent_joint_d400_s0_supnone_st16-8_16-24` source M max 1.6031; agent 0: rest 391, recovery 0.0000, per rest step 0.0000, M at receiver null; agent 1: rest 0, recovery 0.0000, per rest step null, M at receiver null
   - `center_patch_R100_adjacent_single_builder_d200_s0_supnone_st16-8_16-24` source M max 0.4016; agent 0: rest 591, recovery 0.0000, per rest step 0.0000, M at receiver null; agent 1: rest 793, recovery 0.0000, per rest step 0.0000, M at receiver null
   - `center_patch_R100_adjacent_single_builder_d400_s0_supnone_st16-8_16-24` source M max 0.9307; agent 0: rest 391, recovery 12.7420, per rest step 0.0326, M at receiver 0.1394; agent 1: rest 793, recovery 12.7420, per rest step 0.0161, M at receiver 0.1394
   - `center_patch_R100_adjacent_single_builder_d400_s1_supnone_st16-8_16-24` source M max 0.9307; agent 0: rest 391, recovery 12.7420, per rest step 0.0326, M at receiver 0.1394; agent 1: rest 793, recovery 12.7420, per rest step 0.0161, M at receiver 0.1394
   - `center_patch_R1_adjacent_single_builder_d400_s0_supnone_st16-8_16-24` source M max 0.9307; agent 0: rest 391, recovery 12.7420, per rest step 0.0326, M at receiver 0.1394; agent 1: rest 793, recovery 12.7420, per rest step 0.0161, M at receiver 0.1394
   - `center_patch_R1_adjacent_joint_d200_s0_supnone_st16-8_16-24` source M max 0.9315; agent 0: rest 591, recovery 12.4118, per rest step 0.0210, M at receiver 0.1399; agent 1: rest 382, recovery 12.4118, per rest step 0.0325, M at receiver 0.1399

5. **Does the ~200-step dwell scale remain a barrier?** Maximum combined shared dwell 783, maximum consecutive shared dwell 652, maximum solitary consecutive harvest 800. A solitary run is one agent. It is not shared dwell.

6. **Does recovery eligibility add a temporal barrier?** Sequential-schedule gate latencies (steps from last center harvest to next eligible flank or center recovery): [77, 83, 85, 83, 83, 83, 83, 83].

7. **Does the receiver's recovery gain cover its opportunity cost?** See Net 1 in section 11. Positive Net 1 means agent 1 beat the matched local harvest.

8. **Does the depositing agent receive a return?** See Net 0. A negative Net 0 means the builder earned less than the matched local harvest.

9. **Viable for one agent, both, or neither?**
   - `center_patch_R100_sequential_both_deposit_d200_s0_supnone_st16-8_16-24`: receiver only; receiver net 11.4330, sender net -59.3999.
   - `wide_patch_R100_sequential_both_deposit_d200_s0_supnone_st16-8_16-24`: receiver only; receiver net 11.3330, sender net -59.4999.
   - `scarce_patch_R100_sequential_recovery_d200_s0_supnone_st16-8_16-24`: receiver only; receiver net 22.3352, sender net -16.3745.
   - `scarce_patch_R100_sequential_both_deposit_d200_s0_supnone_st16-8_16-24`: receiver only; receiver net 50.5610, sender net -16.3745.
   - `center_patch_R1_sequential_recovery_d200_s0_supnone_st16-8_16-24`: receiver only; receiver net 26.2859, sender net -16.5839.
   - `center_patch_R1_sequential_both_deposit_d200_s0_supnone_st16-8_16-24`: receiver only; receiver net 54.5116, sender net -16.5839.

10. **Which limit is movement, and which is substrate or reward?** Same-cell co-occupancy from distinct starts is blocked by the contested-destination rule; the corridor episode records the head-on deadlock. Sequential and adjacent routes are reachable without editing that rule. Whether those routes pay is then a substrate and reward question: memory at the receiver cell, the A<0.01 gate, the 0.3×M coefficient, and harvest opportunity cost.

The strict Phase 12 joint-deposition experiment remains the controlled reference for forced co-presence. It is not evidence that the same interaction arises under natural movement.

Unused mean-distance helper result for natural foragers is retained only as a distribution check: {'n': 14, 'mean': 11.86330357142857, 'min': 4.3825, 'max': 17.285, 'values': [15.045, 15.045, 12.08875, 12.08875, 11.89375, 11.89375, 15.45875, 15.45875, 12.3325, 12.3325, 4.3825, 4.3825, 6.39875, 17.285]}.
