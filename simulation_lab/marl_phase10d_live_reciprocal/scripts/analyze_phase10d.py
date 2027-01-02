#!/usr/bin/env python3
"""Analyze Phase 10D live Minecraft raw traces/telemetry against the frozen manifest."""
import json, math, statistics, glob
from pathlib import Path
from collections import Counter, defaultdict

ROOT = Path('/home/lenovo/Git/new_world/simulation_lab/marl_phase10d_live_reciprocal')
MANIFEST = json.loads((ROOT / 'seed_manifest.json').read_text())


def load_jsonl(path):
    out = []
    if not Path(path).is_file():
        return out
    for line in Path(path).read_text().splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            out.append(json.loads(line))
        except Exception:
            pass
    return out


def expected_action(stage, cue_a, cue_b, actions_by_stage):
    if stage == 0:
        return 'APPROACH' if cue_a >= 0.5 else 'RETREAT'
    if stage == 1 or stage == 3:
        return 'APPROACH'
    if stage == 2:
        return actions_by_stage.get(0)
    if stage == 4:
        return 'APPROACH' if cue_b >= 0.5 else 'RETREAT'
    if stage == 5:
        return actions_by_stage.get(4)
    return None


def classify_failure(condition, terminal_reason, failure_stage, tele, decisions, contrib_accepted, contrib_published):
    if terminal_reason in (None, 'RECIPROCAL_EPISODE_COMPLETE'):
        return 'Successful completion'
    if terminal_reason == 'TASK_ACTION_INCORRECT':
        return 'Incorrect policy action'
    if terminal_reason in ('ENTITY_UNAVAILABLE', 'AGENT_UNAVAILABLE'):
        return 'Entity disappearance'
    if terminal_reason == 'CONTRIBUTION_REJECTED':
        return 'Contribution submission failure'
    if terminal_reason in ('PUBLICATION_EVIDENCE_REJECTED', 'RECIPROCAL_CONTRIBUTION_REJECTED'):
        return 'Publication failure'
    if terminal_reason == 'STAGE_EVIDENCE_REJECTED':
        return 'Missing or stale receiver provenance'
    if terminal_reason in ('DESTINATION_NOT_REACHED_AT_NAVIGATION_DEADLINE',
                           'COMMAND_REJECTED_OR_ENTITY_UNAVAILABLE',
                           'SUPERSEDED_BY_NEW_COMMAND'):
        # Inspect telemetry collision/blocked evidence for the failed execution.
        blocked = any(e.get('event') == 'PHYSICAL_RESPONSE_BLOCKED' for e in tele)
        any_collision = any(e.get('collision') is True for e in tele if e.get('event') in
                            ('STAGE_TARGET_REACHED', 'PHYSICAL_RESPONSE_OBSERVED', 'NO_PHYSICAL_RESPONSE'))
        if any_collision or blocked:
            return 'Collision or terrain obstruction'
        if terminal_reason == 'SUPERSEDED_BY_NEW_COMMAND':
            return 'Navigation failure'
        return 'Navigation timeout'
    if terminal_reason == 'STAGE_TIMEOUT':
        if condition == 'SUBSTRATE_DISABLED' and failure_stage in (2, 5):
            return 'Missing or stale receiver provenance'
        if failure_stage in (2, 5):
            return 'Missing or stale receiver provenance'
        if failure_stage in (0, 4) and contrib_accepted and not contrib_published:
            return 'Publication failure'
        return 'Stage timeout'
    if terminal_reason.startswith('HARNESS'):
        return 'Stage timeout'
    return terminal_reason or 'Unknown failure'


def analyze_episode(run, ep, trace_events, telemetry):
    events_by_type = defaultdict(list)
    for e in trace_events:
        events_by_type[e.get('event')].append(e)
    # Match trace activation by cue_index; fall back to runtime prefix if needed.
    act = None
    for e in events_by_type.get('episode_activated', []):
        d = e.get('detail', {})
        if d.get('cue_index') == ep['episode_index']:
            act = e
            break
    runtime_id = act.get('episode_id') if act else None
    if runtime_id is None:
        for e in events_by_type.get('episode_activated', []):
            d = e.get('detail', {})
            if d.get('cue_index') == ep['episode_index'] and str(e.get('episode_id','')).startswith(ep['runtime_episode_id_prefix']):
                act = e; runtime_id = e.get('episode_id'); break
    tele = [e for e in telemetry if e.get('episode_id') == runtime_id] if runtime_id else []
    te_by_type = defaultdict(list)
    for e in tele:
        te_by_type[e.get('event')].append(e)
    terminal_trace = None
    for e in events_by_type.get('episode_complete', []) + events_by_type.get('episode_aborted_control', []):
        if runtime_id and e.get('episode_id') == runtime_id:
            terminal_trace = e
    terminal_runtime = (terminal_trace or {}).get('detail', {}).get('runtime_terminal') if terminal_trace else None
    terminal_reason = terminal_runtime.get('event') if terminal_runtime else None
    failure_stage = terminal_runtime.get('stage_id') if terminal_runtime else None
    if failure_stage is None and terminal_runtime and terminal_runtime.get('reason') == 'TASK_ACTION_INCORRECT':
        failure_stage = terminal_runtime.get('stage_id')

    decisions = sorted(te_by_type.get('DECISION_SELECTED', []), key=lambda x: (x.get('tick', 0), x.get('decision_id','')))
    actions_by_stage = {}
    for d in decisions:
        st = d.get('stage_id')
        if st not in actions_by_stage:
            actions_by_stage[st] = d.get('effective_action')

    # Stage target reached events (final physical execution event); pick first per stage.
    target_reached = {}
    for e in te_by_type.get('STAGE_TARGET_REACHED', []):
        st = e.get('stage_id')
        if st not in target_reached:
            target_reached[st] = e

    completed_stages = sorted(st for st, e in target_reached.items() if e.get('destination_reached') is True)

    # Correctness of decisions.
    stage_decisions = []
    private_cue_decisions = []
    for d in decisions:
        st = d.get('stage_id')
        exp = expected_action(st, ep['cue_a'], ep['cue_b'], actions_by_stage)
        actual = d.get('effective_action')
        ok = (actual == exp)
        stage_decisions.append({
            'stage': st, 'actual': actual, 'expected': exp, 'correct': ok,
            'tick': d.get('tick'), 'probabilities': d.get('probabilities'),
            'observed_contribution_ids': d.get('observed_contribution_ids'),
            'published_epoch': d.get('published_epoch'),
            'observation_schema': d.get('observation_schema'),
            'observation_feature_count': len(d.get('observation_features') or []),
            'decision_id': d.get('decision_id'), 'agent_uuid': d.get('agent_uuid'),
        })
        if st in (0, 4):
            private_cue_decisions.append({'stage': st, 'actual': actual, 'expected': exp, 'correct': ok,
                                         'cue': ep['cue_a'] if st == 0 else ep['cue_b']})

    # Commands and navigation.
    command_by_exec = {c.get('execution_id'): c for c in te_by_type.get('COMMAND_ACCEPTED', [])}
    exec_outcome = {}
    for ev in ['STAGE_TARGET_REACHED', 'ACTION_TIMEOUT']:
        for e in te_by_type.get(ev, []):
            ex = e.get('execution_id')
            # Keep eventual final outcome; target reached wins over intermediate response states.
            if ev == 'STAGE_TARGET_REACHED' or ex not in exec_outcome:
                exec_outcome[ex] = e
    nav_commands = []
    for ex, c in command_by_exec.items():
        if c.get('command_accepted') is not True:
            nav_commands.append({'execution_id': ex, 'accepted': False, 'reached': False,
                                 'stage': c.get('stage_id'), 'action': c.get('requested_action')})
            continue
        o = exec_outcome.get(ex, {})
        reached = o.get('event') == 'STAGE_TARGET_REACHED' and o.get('destination_reached') is True
        nav_commands.append({
            'execution_id': ex, 'accepted': True, 'reached': reached,
            'stage': c.get('stage_id'), 'action': c.get('requested_action'),
            'start_tick': c.get('tick'),
            'end_tick': o.get('tick'),
            'duration_ticks': (o.get('tick') - c.get('tick')) if (o.get('tick') is not None and c.get('tick') is not None) else None,
            'collision': any(e.get('collision') is True for e in tele if e.get('execution_id') == ex),
            'stable_sample_count': o.get('stable_sample_count'),
            'navigation_settled': o.get('navigation_settled'),
            'within_arrival_tolerance': o.get('within_arrival_tolerance'),
            'outcome_event': o.get('event') or 'NO_TERMINAL_OUTCOME',
            'outcome_reason': o.get('reason'),
        })

    # Contributions.
    accepted = te_by_type.get('RECIPROCAL_CONTRIBUTION_ACCEPTED', [])
    published = te_by_type.get('RECIPROCAL_CONTRIBUTION_PUBLISHED', [])
    accepted_by_stage = {e.get('stage_id'): e for e in accepted}
    published_by_stage = {e.get('stage_id'): e for e in published}
    pub_latencies_ms = []
    for e in accepted:
        st = e.get('stage_id')
        p = published_by_stage.get(st)
        if p and p.get('wall_time_ms') is not None and e.get('wall_time_ms') is not None:
            pub_latencies_ms.append(p['wall_time_ms'] - e['wall_time_ms'])

    # Sender attempts = reached stage 0 or 4 with correct action (submission occurs after expected-action check).
    sender_attempt_stages = []
    for st in (0, 4):
        if st in target_reached and any(d['stage'] == st and d['correct'] for d in stage_decisions):
            sender_attempt_stages.append(st)

    # Receiver provenance verification from receiver decisions.
    receiver_stage_decisions = []
    for d in decisions:
        st = d.get('stage_id')
        if st not in (2, 5):
            continue
        sender_stage = 0 if st == 2 else 4
        led = accepted_by_stage.get(sender_stage, {}).get('ledger_id')
        pub = published_by_stage.get(sender_stage)
        obs_ids = d.get('observed_contribution_ids') or []
        verified = (led is not None and led in obs_ids and pub is not None
                    and d.get('published_epoch') is not None
                    and d.get('published_epoch') >= pub.get('publication_epoch', 10**18))
        receiver_stage_decisions.append({
            'stage': st, 'expected_ledger_id': led, 'observed_ids': obs_ids,
            'receiver_published_epoch': d.get('published_epoch'),
            'publication_epoch': pub.get('publication_epoch') if pub else None,
            'provenance_verified': verified,
        })

    # Determine receiver stage gates reached per episode: stage 2 if stages 0,1 completed or stage 2 decision/abort;
    # stage 5 if stage 4 completed or stage 5 decision/abort.
    gates = []
    if 2 in target_reached or 2 in actions_by_stage or failure_stage == 2:
        gates.append(2)
    if 5 in target_reached or 5 in actions_by_stage or failure_stage == 5:
        gates.append(5)
    verified_gate_stages = {r['stage'] for r in receiver_stage_decisions if r['provenance_verified']}

    if terminal_reason == 'RECIPROCAL_EPISODE_COMPLETE':
        category = 'Successful completion'
    else:
        category = classify_failure(run['condition'], terminal_reason, failure_stage, tele,
                                    decisions, accepted, published)

    a_to_b = all(st in completed_stages for st in (0, 1, 2, 3)) and all(
        any(d['stage'] == st and d['correct'] for d in stage_decisions) for st in (0, 1, 2, 3))
    b_to_a = all(st in completed_stages for st in (4, 5)) and all(
        any(d['stage'] == st and d['correct'] for d in stage_decisions) for st in (4, 5))
    complete = (terminal_reason == 'RECIPROCAL_EPISODE_COMPLETE' and len(completed_stages) == 6)

    activation = te_by_type.get('RECIPROCAL_EXPERIMENT_ACTIVATED', [])
    activation = activation[0] if activation else None

    return {
        'run_id': run['run_id'],
        'world_seed': run['world_seed'],
        'candidate_label': run['candidate_label'],
        'candidate_id': run['candidate_id'],
        'condition': run['condition'],
        'logical_episode_id': ep['logical_episode_id'],
        'runtime_episode_id': runtime_id,
        'episode_index': ep['episode_index'],
        'cue_a': ep['cue_a'], 'cue_b': ep['cue_b'],
        'activated': act is not None,
        'activation_details': activation,
        'terminal_reason': terminal_reason,
        'terminal_trace_event': (terminal_trace or {}).get('event'),
        'failure_stage': failure_stage,
        'failure_category': category,
        'complete_reciprocal_episode': complete,
        'a_to_b_success': bool(a_to_b),
        'b_to_a_success': bool(b_to_a),
        'completed_stages': completed_stages,
        'stage_decisions': stage_decisions,
        'private_cue_decisions': private_cue_decisions,
        'private_cue_correct_count': sum(1 for x in private_cue_decisions if x['correct']),
        'private_cue_decision_count': len(private_cue_decisions),
        'stage_action_correct_count': sum(1 for x in stage_decisions if x['correct']),
        'stage_action_decision_count': len(stage_decisions),
        'nav_commands': nav_commands,
        'nav_command_count': len(nav_commands),
        'nav_accepted_count': sum(1 for x in nav_commands if x['accepted']),
        'nav_reached_count': sum(1 for x in nav_commands if x['reached']),
        'nav_collision_commands': sum(1 for x in nav_commands if x.get('collision')),
        'sender_attempt_stages': sender_attempt_stages,
        'sender_attempt_count': len(sender_attempt_stages),
        'contribution_accepted_count': len(accepted),
        'contribution_published_count': len(published),
        'contributions_accepted': accepted,
        'contributions_published': published,
        'publication_latencies_ms': pub_latencies_ms,
        'receiver_stage_gates': gates,
        'receiver_stage_decision_count': len(receiver_stage_decisions),
        'receiver_provenance_verified_decisions': sum(1 for x in receiver_stage_decisions if x['provenance_verified']),
        'receiver_gate_count': len(gates),
        'receiver_gates_verified': len(set(gates) & verified_gate_stages),
        'receiver_stage_decisions': receiver_stage_decisions,
        'episode_duration_ticks': ((terminal_trace or {}).get('detail') or {}).get('elapsed_server_ticks'),
        'episode_activated_world_tick': (act or {}).get('world_tick'),
        'episode_terminal_world_tick': (terminal_trace or {}).get('world_tick'),
        'trace_event_count': len(trace_events),
    }


def main():
    all_episodes = []
    run_meta = {}
    for run in MANIFEST['runs']:
        raw = ROOT / 'raw' / run['run_id']
        trace_path = raw / 'artifacts' / 'server_episode_trace.jsonl'
        tele_path = raw / 'telemetry' / 'marl_phase10_telemetry.jsonl'
        trace_events = load_jsonl(trace_path)
        telemetry = load_jsonl(tele_path)
        env = next((e.get('detail') for e in trace_events if e.get('event') == 'environment'), None)
        spawned = [e.get('detail') for e in trace_events if e.get('event') == 'agent_spawned']
        test_failed = [e.get('detail') for e in trace_events if e.get('event') == 'test_failed']
        scan = next((e.get('detail') for e in trace_events if e.get('event') == 'origin_scan'), None)
        run_meta[run['run_id']] = {
            'run_id': run['run_id'],
            'raw_dir': str(raw),
            'trace_exists': trace_path.is_file(),
            'telemetry_exists': tele_path.is_file(),
            'environment': env,
            'origin_scan': scan,
            'spawned_agents': spawned,
            'test_failed': test_failed,
            'trace_event_count': len(trace_events),
            'telemetry_event_count': len(telemetry),
            'exit_code': (raw / 'run_exit_code.txt').read_text().strip() if (raw / 'run_exit_code.txt').is_file() else None,
        }
        for ep in run['episodes']:
            all_episodes.append(analyze_episode(run, ep, trace_events, telemetry))

    out = {'manifest_sha256_file': 'seed_manifest.json', 'run_meta': run_meta, 'episodes': all_episodes}
    (ROOT / 'analysis_results.json').write_text(json.dumps(out, indent=2) + '\n')
    with (ROOT / 'episode_results.jsonl').open('w') as f:
        for e in all_episodes:
            f.write(json.dumps(e) + '\n')

    # Aggregate summaries.
    def agg(items):
        n = len(items)
        return {
            'planned': n,
            'executed': sum(1 for x in items if x['activated']),
            'complete_reciprocal': sum(1 for x in items if x['complete_reciprocal_episode']),
            'a_to_b_success': sum(1 for x in items if x['a_to_b_success']),
            'b_to_a_success': sum(1 for x in items if x['b_to_a_success']),
            'private_cue_correct': sum(x['private_cue_correct_count'] for x in items),
            'private_cue_decisions': sum(x['private_cue_decision_count'] for x in items),
            'stage_actions_correct': sum(x['stage_action_correct_count'] for x in items),
            'stage_action_decisions': sum(x['stage_action_decision_count'] for x in items),
            'nav_reached': sum(x['nav_reached_count'] for x in items),
            'nav_commands': sum(x['nav_command_count'] for x in items),
            'nav_accepted': sum(x['nav_accepted_count'] for x in items),
            'nav_collision_commands': sum(x['nav_collision_commands'] for x in items),
            'sender_attempts': sum(x['sender_attempt_count'] for x in items),
            'contributions_accepted': sum(x['contribution_accepted_count'] for x in items),
            'contributions_published': sum(x['contribution_published_count'] for x in items),
            'receiver_gates': sum(x['receiver_gate_count'] for x in items),
            'receiver_gates_verified': sum(x['receiver_gates_verified'] for x in items),
            'receiver_decisions': sum(x['receiver_stage_decision_count'] for x in items),
            'receiver_verified_decisions': sum(x['receiver_provenance_verified_decisions'] for x in items),
            'failure_categories': dict(Counter(x['failure_category'] for x in items)),
            'failure_stages': dict(Counter(str(x['failure_stage']) for x in items if x['failure_stage'] is not None)),
            'terminal_reasons': dict(Counter(str(x['terminal_reason']) for x in items)),
            'durations_ticks': [x['episode_duration_ticks'] for x in items if x['episode_duration_ticks'] is not None],
            'pub_latencies_ms': [v for x in items for v in x['publication_latencies_ms']],
        }
    summary = {
        'overall': agg(all_episodes),
        'by_candidate': {c: agg([x for x in all_episodes if x['candidate_label'] == c]) for c in ['A', 'B']},
        'by_condition': {c: agg([x for x in all_episodes if x['condition'] == c]) for c in MANIFEST['conditions']},
        'by_candidate_condition': {f'{c}-{d}': agg([x for x in all_episodes if x['candidate_label'] == c and x['condition'] == d])
                                   for c in ['A', 'B'] for d in MANIFEST['conditions']},
        'by_seed_candidate_condition': {f'{s}-{c}-{d}': agg([x for x in all_episodes if x['world_seed'] == s and x['candidate_label'] == c and x['condition'] == d])
                                        for s in MANIFEST['world_seeds'] for c in ['A', 'B'] for d in MANIFEST['conditions']},
    }
    (ROOT / 'analysis_summary.json').write_text(json.dumps(summary, indent=2) + '\n')
    print(json.dumps(summary['overall'], indent=2))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
