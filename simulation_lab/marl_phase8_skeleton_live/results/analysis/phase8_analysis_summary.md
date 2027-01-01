# Phase 8 live telemetry analysis (generated)

Source sessions: `/home/lenovo/Git/new_world/simulation_lab/marl_phase8_skeleton_live/results/sessions`

## E5_full_r4
- E5 positive: contributions + coordination + propagation enabled
- telemetry lines: 932
- event counts: {'skeleton_observed': 269, 'contribution_accepted': 135, 'policy_decision': 269, 'action_execution': 259}
- contributions by kind: {'THREAT_DETECTED': 2, 'ENGAGEMENT_ACTIVE': 133}
  - entity `92f3d065-e769-435a-a280-94cd62a76a6f`: decisions=160, coord=118, reasons={'BELOW_THRESHOLD': 39, 'SALIENCE_ABOVE_THRESHOLD': 118, 'NO_EXECUTABLE_ACTION': 3}, observed_ids_nonempty=159, executions applied/failed=152/2, chunks={'0,0': 160}, coord_ticks=1000..1600, below_threshold_max_tick=1770, contributions=80 Counter({'ENGAGEMENT_ACTIVE': 79, 'THREAT_DETECTED': 1})
  - entity `31c21a8e-1be3-4e25-9cff-23b553927914`: decisions=109, coord=105, reasons={'SALIENCE_ABOVE_THRESHOLD': 105, 'NO_EXECUTABLE_ACTION': 4}, observed_ids_nonempty=109, executions applied/failed=104/1, chunks={'0,0': 109}, coord_ticks=995..1535, below_threshold_max_tick=None, contributions=55 Counter({'ENGAGEMENT_ACTIVE': 54, 'THREAT_DETECTED': 1})
- checks: {"telemetry_present": true, "coord_decision_events": 223, "coord_decisions_with_observed_ids": 223, "coord_decisions_with_salience_above_threshold": 223, "coord_decisions_followed_by_matching_action_execution": 223, "coord_decisions_followed_by_applied_execution": 222, "coord_decisions_with_own_prior_contribution_in_log": 223, "coord_decisions_with_unexplained_observed_id": 0}
- console ledger outputs:
  - LEDGER_ACTIVE chunk=0,0: visible=7, hop1=0, cross_chunk_origin=0, contributors=['31c21a8e-1be3-4e25-9cff-23b553927914', '92f3d065-e769-435a-a280-94cd62a76a6f']

## E5_coord_off
- E5 negative control: contribution enabled, coordination disabled
- telemetry lines: 615
- event counts: {'skeleton_observed': 179, 'contribution_accepted': 90, 'policy_decision': 179, 'action_execution': 167}
- contributions by kind: {'THREAT_DETECTED': 2, 'ENGAGEMENT_ACTIVE': 88}
  - entity `c6fe8702-fa70-42e0-94ab-c4c774596721`: decisions=90, coord=0, reasons={'COORDINATION_DISABLED': 90}, observed_ids_nonempty=89, executions applied/failed=83/1, chunks={'0,0': 90}, coord_ticks=None..None, below_threshold_max_tick=None, contributions=45 Counter({'ENGAGEMENT_ACTIVE': 44, 'THREAT_DETECTED': 1})
  - entity `a1dbe112-adc7-4f6b-9036-402690a1e3e4`: decisions=89, coord=0, reasons={'COORDINATION_DISABLED': 89}, observed_ids_nonempty=89, executions applied/failed=81/2, chunks={'0,0': 89}, coord_ticks=None..None, below_threshold_max_tick=None, contributions=45 Counter({'ENGAGEMENT_ACTIVE': 44, 'THREAT_DETECTED': 1})
- checks: {"telemetry_present": true, "coord_decision_events": 0, "coord_decisions_with_observed_ids": 0, "coord_decisions_with_salience_above_threshold": 0, "coord_decisions_followed_by_matching_action_execution": 0, "coord_decisions_followed_by_applied_execution": 0, "coord_decisions_with_own_prior_contribution_in_log": 0, "coord_decisions_with_unexplained_observed_id": 0}

## E5_contribution_off
- E5 negative control: contribution disabled, coordination enabled
- telemetry lines: 518
- event counts: {'skeleton_observed': 176, 'policy_decision': 176, 'action_execution': 166}
- contributions by kind: {}
  - entity `d1397103-69e2-4877-a457-d86467f7988f`: decisions=89, coord=0, reasons={'BELOW_THRESHOLD': 89}, observed_ids_nonempty=0, executions applied/failed=83/1, chunks={'0,0': 89}, coord_ticks=None..None, below_threshold_max_tick=1455, contributions=0 Counter()
  - entity `3b074723-df92-41b1-a819-7c58fcbf6a36`: decisions=87, coord=0, reasons={'BELOW_THRESHOLD': 87}, observed_ids_nonempty=0, executions applied/failed=81/1, chunks={'0,0': 87}, coord_ticks=None..None, below_threshold_max_tick=1455, contributions=0 Counter()
- checks: {"telemetry_present": true, "coord_decision_events": 0, "coord_decisions_with_observed_ids": 0, "coord_decisions_with_salience_above_threshold": 0, "coord_decisions_followed_by_matching_action_execution": 0, "coord_decisions_followed_by_applied_execution": 0, "coord_decisions_with_own_prior_contribution_in_log": 0, "coord_decisions_with_unexplained_observed_id": 0}

## E6_full_r2
- E6 positive: separate chunks + propagation + spatial reversal + decay
- telemetry lines: 1487
- event counts: {'skeleton_observed': 430, 'contribution_accepted': 216, 'policy_decision': 430, 'action_execution': 411}
- contributions by kind: {'TARGET_INFORMATION': 1, 'THREAT_DETECTED': 3, 'ENGAGEMENT_ACTIVE': 211, 'ENGAGEMENT_RELEASED': 1}
  - entity `ceb19e0e-a65e-4444-8a4c-08b87838c98d`: decisions=239, coord=188, reasons={'BELOW_THRESHOLD': 39, 'NO_EXECUTABLE_ACTION': 12, 'SALIENCE_ABOVE_THRESHOLD': 188}, observed_ids_nonempty=238, executions applied/failed=224/2, chunks={'0,0': 109, '1,0': 130}, coord_ticks=1120..2110, below_threshold_max_tick=2295, contributions=120 Counter({'ENGAGEMENT_ACTIVE': 118, 'TARGET_INFORMATION': 1, 'THREAT_DETECTED': 1})
  - entity `d853b37c-867b-44f6-ad4e-e2103f09c038`: decisions=191, coord=184, reasons={'SAME_AS_POLICY': 1, 'NO_EXECUTABLE_ACTION': 6, 'SALIENCE_ABOVE_THRESHOLD': 184}, observed_ids_nonempty=191, executions applied/failed=184/1, chunks={'1,0': 110, '0,0': 81}, coord_ticks=1140..2060, below_threshold_max_tick=None, contributions=96 Counter({'ENGAGEMENT_ACTIVE': 93, 'THREAT_DETECTED': 2, 'ENGAGEMENT_RELEASED': 1})
- checks: {"telemetry_present": true, "coord_decision_events": 372, "coord_decisions_with_observed_ids": 372, "coord_decisions_with_salience_above_threshold": 372, "coord_decisions_followed_by_matching_action_execution": 372, "coord_decisions_followed_by_applied_execution": 371, "coord_decisions_with_own_prior_contribution_in_log": 372, "coord_decisions_with_unexplained_observed_id": 372}
- console ledger outputs:
  - LEDGER_00_ACTIVE chunk=0,0: visible=8, hop1=4, cross_chunk_origin=4, contributors=['ceb19e0e-a65e-4444-8a4c-08b87838c98d', 'd853b37c-867b-44f6-ad4e-e2103f09c038']
  - LEDGER_10_ACTIVE chunk=1,0: visible=4, hop1=2, cross_chunk_origin=2, contributors=['ceb19e0e-a65e-4444-8a4c-08b87838c98d', 'd853b37c-867b-44f6-ad4e-e2103f09c038']
  - LEDGER_00_REVERSE chunk=0,0: visible=6, hop1=3, cross_chunk_origin=3, contributors=['ceb19e0e-a65e-4444-8a4c-08b87838c98d', 'd853b37c-867b-44f6-ad4e-e2103f09c038']
  - LEDGER_10_REVERSE chunk=1,0: visible=4, hop1=2, cross_chunk_origin=2, contributors=['ceb19e0e-a65e-4444-8a4c-08b87838c98d', 'd853b37c-867b-44f6-ad4e-e2103f09c038']

## E6_no_propagation_r2
- E6 negative control: propagation disabled, then same-chunk merge
- telemetry lines: 1194
- event counts: {'skeleton_observed': 344, 'contribution_accepted': 173, 'policy_decision': 344, 'action_execution': 333}
- contributions by kind: {'THREAT_DETECTED': 3, 'ENGAGEMENT_ACTIVE': 167, 'TARGET_INFORMATION': 2, 'ENGAGEMENT_RELEASED': 1}
  - entity `760d642a-35bc-4f7c-91e6-0c656a9bcf62`: decisions=173, coord=74, reasons={'BELOW_THRESHOLD': 99, 'SALIENCE_ABOVE_THRESHOLD': 74}, observed_ids_nonempty=172, executions applied/failed=163/6, chunks={'0,0': 173}, coord_ticks=1505..1870, below_threshold_max_tick=1500, contributions=87 Counter({'ENGAGEMENT_ACTIVE': 84, 'THREAT_DETECTED': 2, 'ENGAGEMENT_RELEASED': 1})
  - entity `340cbb44-6f32-46c9-a24c-b585cf1e2e71`: decisions=171, coord=76, reasons={'BELOW_THRESHOLD': 95, 'SALIENCE_ABOVE_THRESHOLD': 76}, observed_ids_nonempty=170, executions applied/failed=163/1, chunks={'1,0': 95, '0,0': 76}, coord_ticks=1495..1870, below_threshold_max_tick=1490, contributions=86 Counter({'ENGAGEMENT_ACTIVE': 83, 'TARGET_INFORMATION': 2, 'THREAT_DETECTED': 1})
- checks: {"telemetry_present": true, "coord_decision_events": 150, "coord_decisions_with_observed_ids": 150, "coord_decisions_with_salience_above_threshold": 150, "coord_decisions_followed_by_matching_action_execution": 150, "coord_decisions_followed_by_applied_execution": 150, "coord_decisions_with_own_prior_contribution_in_log": 150, "coord_decisions_with_unexplained_observed_id": 0}
- console ledger outputs:
  - LEDGER_00_SEPARATE chunk=0,0: visible=22, hop1=0, cross_chunk_origin=0, contributors=['340cbb44-6f32-46c9-a24c-b585cf1e2e71', '760d642a-35bc-4f7c-91e6-0c656a9bcf62']
  - LEDGER_10_SEPARATE chunk=1,0: visible=24, hop1=0, cross_chunk_origin=0, contributors=['340cbb44-6f32-46c9-a24c-b585cf1e2e71', '760d642a-35bc-4f7c-91e6-0c656a9bcf62']
  - LEDGER_00_MERGED chunk=0,0: visible=4, hop1=0, cross_chunk_origin=0, contributors=['340cbb44-6f32-46c9-a24c-b585cf1e2e71', '760d642a-35bc-4f7c-91e6-0c656a9bcf62']

## E7_player_perturbations_r5
- Player perturbations A-E with real client/Baritone input
- telemetry lines: 2196
- event counts: {'skeleton_observed': 737, 'contribution_accepted': 369, 'policy_decision': 737, 'action_execution': 353}
- contributions by kind: {'TARGET_INFORMATION': 124, 'THREAT_DETECTED': 8, 'ENGAGEMENT_ACTIVE': 230, 'ENGAGEMENT_RELEASED': 7}
  - entity `079efde2-093c-4fc2-b653-576397f42f0b`: decisions=369, coord=95, reasons={'BELOW_THRESHOLD': 2, 'NO_EXECUTABLE_ACTION': 190, 'SALIENCE_ABOVE_THRESHOLD': 95, 'SAME_AS_POLICY': 82}, observed_ids_nonempty=368, executions applied/failed=175/2, chunks={'0,0': 369}, coord_ticks=1195..3010, below_threshold_max_tick=1180, contributions=185 Counter({'ENGAGEMENT_ACTIVE': 104, 'TARGET_INFORMATION': 74, 'THREAT_DETECTED': 4, 'ENGAGEMENT_RELEASED': 3})
  - entity `9d76c3d3-5c39-49a1-8845-28c1b195b078`: decisions=368, coord=47, reasons={'NO_EXECUTABLE_ACTION': 192, 'SAME_AS_POLICY': 129, 'SALIENCE_ABOVE_THRESHOLD': 47}, observed_ids_nonempty=368, executions applied/failed=168/8, chunks={'0,0': 368}, coord_ticks=1525..2930, below_threshold_max_tick=None, contributions=184 Counter({'ENGAGEMENT_ACTIVE': 126, 'TARGET_INFORMATION': 50, 'THREAT_DETECTED': 4, 'ENGAGEMENT_RELEASED': 4})
- checks: {"telemetry_present": true, "coord_decision_events": 142, "coord_decisions_with_observed_ids": 142, "coord_decisions_with_salience_above_threshold": 142, "coord_decisions_followed_by_matching_action_execution": 142, "coord_decisions_followed_by_applied_execution": 137, "coord_decisions_with_own_prior_contribution_in_log": 142, "coord_decisions_with_unexplained_observed_id": 0}

## Player perturbations A-E

- baritone chat commands sent: ['#goto 7 8', '#cancel', '#goto 10 8', '#cancel', '#goto 8 11', '#cancel']
- A (stationary baseline): samples=6, start=(8.5, 77.0, 8.5), end=(8.5, 77.0, 8.5), displacement=[0.0, 0.0, 0.0], horizontal=0.0, max_y=77.0, samples_above_start_y=0, yaw_delta=0.0, pitch_delta=0.0, decisions=98, coordinated=1, exec applied/failed=49/1
- B (Baritone approach #goto 7 8): samples=7, start=(10.013757685633612, 69.9375, 8.5), end=(7.505614739615411, 68.0, 8.495460423262648), displacement=[-2.5081, -1.9375, -0.0045], horizontal=2.5081, max_y=69.9375, samples_above_start_y=0, yaw_delta=0.0, pitch_delta=0.0, decisions=144, coordinated=16, exec applied/failed=67/6
- C (Baritone retreat #goto 10 8): samples=7, start=(6.5, 77.0, 8.5), end=(10.427293555091595, 69.9375, 8.524861827426081), displacement=[3.9273, -7.0625, 0.0249], horizontal=3.9274, max_y=77.0, samples_above_start_y=0, yaw_delta=0.0, pitch_delta=0.0, decisions=142, coordinated=27, exec applied/failed=64/0
- D (Baritone strafe #goto 8 11): samples=7, start=(8.5, 77.0, 8.5), end=(8.346886348165164, 70.9375, 11.529929756252299), displacement=[-0.1531, -6.0625, 3.0299], horizontal=3.0338, max_y=77.0, samples_above_start_y=0, yaw_delta=0.0, pitch_delta=0.0, decisions=142, coordinated=25, exec applied/failed=64/0
- E (client jump/rotation input): samples=19, start=(8.5, 77.0, 8.5), end=(8.5, 77.0, 8.5), displacement=[0.0, 0.0, 0.0], horizontal=0.0, max_y=78.25220334025373, samples_above_start_y=6, yaw_delta=60.0, pitch_delta=0.0, decisions=168, coordinated=61, exec applied/failed=86/0

## Assertions

- `E5_positive_both_entities_coordinated`: **True**
- `E5_positive_contributions_present`: **True**
- `E5_positive_coord_observed_ids`: **True**
- `E5_positive_matching_execution_followed`: **True**
- `E5_positive_decay_transition_present`: **True**
- `E5_coord_off_contributions_present`: **True**
- `E5_coord_off_no_coordination`: **True**
- `E5_contribution_off_no_contributions`: **True**
- `E5_contribution_off_no_coordination`: **True**
- `E6_positive_cross_chunk_ledger_entries`: **True**
- `E6_positive_both_contributors_coordinated`: **True**
- `E6_positive_cross_chunk_observed_ids_unexplained_in_local_chunk`: **True**
- `E6_no_propagation_has_no_cross_chunk_entries_before_merge`: **True**
- `E6_no_propagation_has_local_only_entries`: **True**
- `E6_no_propagation_no_coordination_while_separated`: **True**
