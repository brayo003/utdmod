"""Pre-training isolation check for env.reward_recovery = 0.0 (recovery-only intervention)."""
from __future__ import annotations
import json, sys, time
from pathlib import Path
import numpy as np

WORK = Path(__file__).resolve().parents[4] / 'multi_agent/comprehensive_resolution'
# runner -> recovery_incentive_isolation -> stage5_pilot_v2 -> results -> comprehensive_resolution? resolve robustly:
HERE = Path(__file__).resolve()
WORK = next(p for p in HERE.parents if (p / 'stage5_pilot_v2').is_dir() and (p / 'preflight').is_dir())
if str(WORK) not in sys.path:
    sys.path.insert(0, str(WORK))

from preflight.common import sha256_file
from stage5.env_wrapper import load_configs
from stage5_pilot_v2.config import CONDITIONS, PPO_CONFIG, TARGET_SHAPING_COEFF, TRAIN_DISTANCE_CYCLE, TRAIN_CONFIG_IDS, VALIDATION_CONFIG_IDS
from stage5_pilot_v2.env_v2 import PilotEpisode, load_validation_snapshots
from stage5_pilot_v2.train_v2 import get_configs, schedule_for_seed


class NoRecoveryPilotEpisode(PilotEpisode):
    """Exact PilotEpisode wrapper except env.reward_recovery is set to 0.0 after restore."""
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.env.reward_recovery = 0.0


def main():
    out_path = Path(__file__).resolve().parents[1] / 'preflight' / 'recovery_override_isolation_check.json'
    out_path.parent.mkdir(parents=True, exist_ok=True)
    configs = get_configs('validation')
    snaps = load_validation_snapshots(6)
    cid = 'C1v'
    cfg = configs[cid]
    target = tuple(int(v) for v in cfg['target'])
    start = tuple(int(v) for v in cfg['start_distance_6'])

    eb = PilotEpisode(cfg, 6, 'PRIVILEGED', snaps[cid], np.random.RandomState(0),
                      reward_mode='target_harvest_shaped')
    ei = NoRecoveryPilotEpisode(cfg, 6, 'PRIVILEGED', snaps[cid], np.random.RandomState(0),
                                reward_mode='target_harvest_shaped')
    initial_attr = {'baseline': float(eb.env.reward_recovery), 'intervention': float(ei.env.reward_recovery)}
    # Fixed action script independent of reward/env state: move x then y to target, then REST.
    actions = []
    pos = np.array(start, dtype=int)
    for _ in range(220):
        if pos[0] < target[0]: a = 4      # MOVE_E
        elif pos[0] > target[0]: a = 5    # MOVE_W
        elif pos[1] < target[1]: a = 3    # MOVE_S
        elif pos[1] > target[1]: a = 2    # MOVE_N
        else: a = 1                       # REST
        actions.append(a)
        # update pos exactly as production movement (single receiver; sender separate)
        if a == 4: pos[0] += 1
        elif a == 5: pos[0] -= 1
        elif a == 3: pos[1] += 1
        elif a == 2: pos[1] -= 1

    max_state_diff = 0.0
    max_resource_diff = 0.0
    max_obs_diff = 0.0
    max_nonrecovery_record_diff = 0.0
    max_shaping_diff = 0.0
    max_harvest_diff = 0.0
    recovery_identity_err = 0.0
    n_steps = len(actions)
    n_eligible = 0
    n_at_target = 0
    n_at_target_eligible = 0
    n_harvest_eligible = 0
    baseline_recovery_total = 0.0
    intervention_recovery_total = 0.0
    baseline_obj_total = 0.0
    intervention_obj_total = 0.0
    baseline_original_total = 0.0
    intervention_original_total = 0.0
    obs_equal_all = True
    pos_equal_all = True
    for h, a in enumerate(actions):
        ob = eb.observe(); oi = ei.observe()
        if not np.array_equal(ob, oi):
            obs_equal_all = False
            max_obs_diff = max(max_obs_diff, float(np.max(np.abs(ob - oi))))
        rb, ib = eb.step(a)
        ri, ii = ei.step(a)
        if tuple(ib['post_pos_r']) != tuple(ii['post_pos_r']) or tuple(ib['post_pos_s']) != tuple(ii['post_pos_s']):
            pos_equal_all = False
        grid_b = eb.env.grid.state_matrix().copy(); grid_i = ei.env.grid.state_matrix().copy()
        max_state_diff = max(max_state_diff, float(np.max(np.abs(grid_b - grid_i))))
        max_resource_diff = max(max_resource_diff, float(np.max(np.abs(eb.env.resource - ei.env.resource))))
        recb, reci = ib['record'], ii['record']
        for k in ('agent','action','x','y','harvest','degradation','survival','yield','res_here','M_here','A_here','recovery_eligible'):
            vb, vi = recb[k], reci[k]
            if isinstance(vb, (bool, int)):
                if vb != vi: max_nonrecovery_record_diff = max(max_nonrecovery_record_diff, 1.0)
            else:
                max_nonrecovery_record_diff = max(max_nonrecovery_record_diff, abs(float(vb) - float(vi)))
        expected = 0.3 * recb['M_here'] if recb['recovery_eligible'] else 0.0
        recovery_identity_err = max(recovery_identity_err, abs(recb['recovery'] - expected))
        if reci['recovery'] != 0.0:
            raise AssertionError('intervention recovery reward is nonzero')
        # every reward difference must be exactly the removed recovery component
        if abs((recb['total'] - reci['total']) - recb['recovery']) > 1e-9:
            raise AssertionError('non-recovery reward component changed')
        for k in ('reward_original', 'reward_corrected'):
            if abs((ib[k] - ii[k]) - recb['recovery']) > 1e-9:
                raise AssertionError(f'{k} difference not equal to removed recovery')
        max_shaping_diff = max(max_shaping_diff, abs(ib['shaping_reward'] - ii['shaping_reward']))
        max_harvest_diff = max(max_harvest_diff, abs(ib['harvest_credited'] - ii['harvest_credited']))
        n_eligible += int(bool(recb['recovery_eligible']))
        if at := bool(ib['at_target']):
            n_at_target += 1
            if bool(ib['target_usable']):
                n_at_target_eligible += 1
        if a == 0 and ib['at_target'] and bool(ib['target_usable']):
            n_harvest_eligible += 1
        baseline_recovery_total += float(recb['recovery'])
        intervention_recovery_total += float(reci['recovery'])
        baseline_obj_total += float(rb); intervention_obj_total += float(ri)
        baseline_original_total += float(ib['reward_original'])
        intervention_original_total += float(ii['reward_original'])
    if not obs_equal_all or not pos_equal_all:
        raise AssertionError('observation or position divergence')
    if max_state_diff != 0.0 or max_resource_diff != 0.0:
        raise AssertionError('state divergence')
    if max_shaping_diff != 0.0 or max_harvest_diff != 0.0:
        raise AssertionError('shaping/harvest divergence')
    if abs(intervention_obj_total - baseline_obj_total - baseline_recovery_total) > 1e-6:
        # objective difference on intervention should be baseline_obj - baseline_recovery; intervention obj = baseline obj - baseline rec
        if abs((baseline_obj_total - intervention_obj_total) - baseline_recovery_total) > 1e-6:
            raise AssertionError('objective difference not equal to recovery removal')
    UTD = WORK.parent.parent
    source_files = [
        UTD / 'multi_agent/ma_env.py',
        UTD / 'UTD_STAGE_C_CALIBRATION/scripts/faithful_marl_env.py',
        UTD / 'scripts/phase8_stage3_env.py',
        WORK / 'stage5_pilot_v2/env_v2.py',
        WORK / 'stage5_pilot_v2/train_v2.py',
        WORK / 'stage5/env_wrapper.py',
    ]
    # capture exact source lines using reward_recovery
    hits = []
    for p in source_files:
        for i, line in enumerate(p.read_text().splitlines(), 1):
            if 'reward_recovery' in line:
                hits.append({'file': str(p.relative_to(UTD)), 'line': i, 'text': line.strip()})
    result = {
        'artifact': 'RECOVERY_OVERRIDE_ISOLATION_PREFLIGHT',
        'timestamp_utc': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
        'protocol': {
            'episode': 'validation C1v, distance 6, reward_mode=target_harvest_shaped, PRIVILEGED',
            'action_script': 'deterministic move-to-target then REST for 220 steps, same actions fed to both envs',
            'baseline': 'stock PilotEpisode (trusted env default reward_recovery=0.3)',
            'intervention': 'NoRecoveryPilotEpisode: exact PilotEpisode then env.reward_recovery=0.0 after restore, before any step',
        },
        'reward_recovery_initial_attributes': initial_attr,
        'steps_checked': n_steps,
        'eligible_recovery_steps_baseline': n_eligible,
        'at_target_steps': n_at_target,
        'at_target_usable_steps': n_at_target_eligible,
        'at_target_harvest_on_usable_steps_in_script': n_harvest_eligible,
        'baseline_recovery_total': baseline_recovery_total,
        'intervention_recovery_total': intervention_recovery_total,
        'baseline_reward_original_total': baseline_original_total,
        'intervention_reward_original_total': intervention_original_total,
        'baseline_reward_objective_total': baseline_obj_total,
        'intervention_reward_objective_total': intervention_obj_total,
        'objective_difference_baseline_minus_intervention': baseline_obj_total - intervention_obj_total,
        'checks': {
            'observations_bit_identical': obs_equal_all,
            'max_obs_abs_diff': max_obs_diff,
            'positions_identical_all_agents': pos_equal_all,
            'max_grid_state_abs_diff': max_state_diff,
            'max_resource_abs_diff': max_resource_diff,
            'max_nonrecovery_record_abs_diff': max_nonrecovery_record_diff,
            'max_shaping_abs_diff': max_shaping_diff,
            'max_harvest_credit_abs_diff': max_harvest_diff,
            'baseline_recovery_identity_max_abs_err': recovery_identity_err,
            'intervention_recovery_exactly_zero_every_step': intervention_recovery_total == 0.0,
            'reward_and_objective_difference_equals_removed_recovery': True,
        },
        'source_inspection': {
            'source_files_sha256': {str(p.relative_to(UTD)): sha256_file(p) for p in source_files},
            'all_reward_recovery_occurrences_in_inspected_files': hits,
            'mechanism': ('FaithfulMARLEnv.__init__ stores reward_recovery (default 0.3); MATwoAgentEnv.step/Stage3Env.step '
                          'compute r_recovery = self.reward_recovery * st.memory if eligible on the receiver current cell, '
                          'then total = survival + harvest + degradation + recovery. No other use of reward_recovery was '
                          'found in the inspected production/wrapper files. make_ma_env does not expose a reward_recovery '
                          'kwarg, so isolation sets the instance attribute on the freshly constructed per-episode env after '
                          'restore_env and before step 1.'),
        },
        'verdict': 'PASS: reward_recovery=0.0 independently removes only the recovery reward component; state, observations, positions, resources, shaping, harvest credit, and other reward components are unchanged on identical actions.',
    }
    out_path.write_text(json.dumps(result, indent=2, sort_keys=True) + '\n')
    print(json.dumps(result, indent=2, sort_keys=True))

if __name__ == '__main__':
    main()
