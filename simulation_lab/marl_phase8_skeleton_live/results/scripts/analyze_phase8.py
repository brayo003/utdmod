#!/usr/bin/env python3
"""Reproducible analysis of preserved Phase 8 live telemetry/logs (no fabrication)."""
import json, re, glob, os
from pathlib import Path
from collections import Counter, defaultdict

ROOT = Path('/home/lenovo/Git/new_world')
RESULTS = ROOT / 'simulation_lab/marl_phase8_skeleton_live/results'
S = RESULTS / 'sessions'
OUT = RESULTS / 'analysis'
OUT.mkdir(parents=True, exist_ok=True)

SESSIONS = [
    ('E5_full_r4', 'E5 positive: contributions + coordination + propagation enabled'),
    ('E5_coord_off', 'E5 negative control: contribution enabled, coordination disabled'),
    ('E5_contribution_off', 'E5 negative control: contribution disabled, coordination enabled'),
    ('E6_full_r2', 'E6 positive: separate chunks + propagation + spatial reversal + decay'),
    ('E6_no_propagation_r2', 'E6 negative control: propagation disabled, then same-chunk merge'),
    ('E7_player_perturbations_r5', 'Player perturbations A-E with real client/Baritone input'),
]

def load_tel(name):
    p = S / f'{name}_telemetry.jsonl'
    if not p.exists(): return []
    return [json.loads(l) for l in p.open() if l.strip()]

def parse_pos(text):
    m = re.search(r'\[(-?[0-9.]+)d, (-?[0-9.]+)d, (-?[0-9.]+)d\]', text or '')
    return tuple(float(x) for x in m.groups()) if m else None

def parse_rot(text):
    m = re.search(r'\[(-?[0-9.]+)f, (-?[0-9.]+)f\]', text or '')
    return tuple(float(x) for x in m.groups()) if m else None

LEDGER_ENTRY = re.compile(
    r'id=(\d+),origin=(\d+),contributor=([0-9a-f-]+),type=([^,]+),kind=([A-Z_]+),'
    r'originChunk=(-?\d+,-?\d+),chunk=(-?\d+,-?\d+),createdTick=(\d+),propagatedTick=(\d+),'
    r'magnitude=([0-9.Ee-]+),status=([A-Z_]+),epoch=(\d+),expiresAt=(\d+),receiver=([^,]+),hop=(\d+)')

def parse_console_ledgers(name):
    p = S / f'{name}_console.log'
    if not p.exists(): return {}
    text = p.read_text(errors='replace')
    out = {}
    for line in text.splitlines():
        m = re.match(r'^(\S+)\s+\[utdmarl\] ledger chunk=(-?\d+,-?\d+).*$', line)
        if not m: continue
        label = m.group(1)
        chunk = m.group(2)
        entries = []
        for e in LEDGER_ENTRY.finditer(line):
            entries.append({
                'id': int(e.group(1)), 'origin': int(e.group(2)), 'contributor': e.group(3),
                'kind': e.group(5), 'origin_chunk': e.group(6), 'chunk': e.group(7),
                'created_tick': int(e.group(8)), 'propagated_tick': int(e.group(9)),
                'magnitude': float(e.group(10)), 'status': e.group(11), 'epoch': int(e.group(12)),
                'expires_at': int(e.group(13)), 'hop': int(e.group(15)),
            })
        # only first 80 entries visible via sliced RCON output; retain all parsed
        out.setdefault(label, []).append({'chunk': chunk, 'entries': entries})
    return out

def summarize_session(name, desc):
    events = load_tel(name)
    summary = {'name': name, 'description': desc, 'telemetry_file': str(S / f'{name}_telemetry.jsonl'),
               'telemetry_lines': len(events), 'event_counts': {}, 'entities': {},
               'contributions_by_kind': {}, 'checks': {}}
    if not events:
        summary['checks']['telemetry_present'] = False
        return summary
    summary['checks']['telemetry_present'] = True
    counts = Counter(e['event'] for e in events)
    summary['event_counts'] = dict(counts)
    entities = defaultdict(lambda: {
        'decisions': 0, 'coordination_applied': 0, 'coordination_reasons': Counter(),
        'requested_vs_effective': Counter(), 'observed_nonempty': 0,
        'executions_total': 0, 'executions_applied': 0, 'executions_failed': 0,
        'executed_actions': Counter(), 'chunks': Counter(), 'ticks': [],
        'contributions_accepted': 0, 'contribution_kinds': Counter(),
        'coord_ticks': [], 'below_threshold_ticks': [],
    })
    contributions = []
    decisions = []
    executions = []
    for e in events:
        if e['event'] == 'contribution_accepted':
            contributions.append(e)
            eid = e.get('contributor_id')
            if eid:
                ent = entities[eid]
                ent['contributions_accepted'] += 1
                ent['contribution_kinds'][e.get('kind')] += 1
                summary['contributions_by_kind'][e.get('kind')] = summary['contributions_by_kind'].get(e.get('kind'), 0) + 1
        elif e['event'] == 'policy_decision':
            decisions.append(e)
            eid = e.get('entity_id')
            ent = entities[eid]
            ent['decisions'] += 1
            ent['ticks'].append(e['tick'])
            ent['chunks'][f"{e.get('chunk_x')},{e.get('chunk_z')}"] += 1
            ent['requested_vs_effective'][f"{e.get('requested_action')}->{e.get('effective_action')}"] += 1
            ent['coordination_reasons'][e.get('coordination_reason')] += 1
            if e.get('observed_contribution_ids'):
                ent['observed_nonempty'] += 1
            if e.get('coordination_applied'):
                ent['coordination_applied'] += 1
                ent['coord_ticks'].append(e['tick'])
            if e.get('coordination_reason') == 'BELOW_THRESHOLD':
                ent['below_threshold_ticks'].append(e['tick'])
        elif e['event'] == 'action_execution':
            executions.append(e)
            eid = e.get('entity_id')
            ent = entities[eid]
            ent['executions_total'] += 1
            if e.get('applied'): ent['executions_applied'] += 1; ent['executed_actions'][e.get('action')] += 1
            else: ent['executions_failed'] += 1
    for eid, ent in entities.items():
        ent['coordination_reasons'] = dict(ent['coordination_reasons'])
        ent['requested_vs_effective'] = dict(ent['requested_vs_effective'])
        ent['executed_actions'] = dict(ent['executed_actions'])
        ent['chunks'] = dict(ent['chunks'])
        if ent['ticks']:
            ent['tick_min'] = min(ent['ticks']); ent['tick_max'] = max(ent['ticks'])
        if ent['coord_ticks']:
            ent['coord_tick_min'] = min(ent['coord_ticks']); ent['coord_tick_max'] = max(ent['coord_ticks'])
        if ent['below_threshold_ticks']:
            ent['below_threshold_tick_min'] = min(ent['below_threshold_ticks'])
            ent['below_threshold_tick_max'] = max(ent['below_threshold_ticks'])
        del ent['ticks']; del ent['coord_ticks']; del ent['below_threshold_ticks']
    summary['entities'] = dict(entities)

    # Causal chain checks based on observable telemetry only.
    accepted_by_chunk = defaultdict(set)
    accepted_by_id = {}
    for c in contributions:
        accepted_by_id[c.get('ledger_id')] = c
        accepted_by_chunk[(c.get('chunk_x'), c.get('chunk_z'))].add(c.get('ledger_id'))
    # Decisions that observed published contribution IDs and applied coordination
    coord_decisions = [d for d in decisions if d.get('coordination_applied')]
    summary['checks']['coord_decision_events'] = len(coord_decisions)
    summary['checks']['coord_decisions_with_observed_ids'] = sum(
        1 for d in coord_decisions if d.get('observed_contribution_ids'))
    summary['checks']['coord_decisions_with_salience_above_threshold'] = sum(
        1 for d in coord_decisions if d.get('coordination_reason') == 'SALIENCE_ABOVE_THRESHOLD')
    # Same-tick or later action execution following a coordinated decision for that entity.
    exec_by_entity = defaultdict(list)
    for x in executions: exec_by_entity[x.get('entity_id')].append(x)
    followed = 0
    applied_followed = 0
    for d in coord_decisions:
        later = [x for x in exec_by_entity[d['entity_id']]
                 if x['tick'] >= d['tick'] and x['tick'] <= d['tick'] + 5
                 and x.get('action') == d.get('effective_action')]
        if later:
            followed += 1
            if any(x.get('applied') for x in later): applied_followed += 1
    summary['checks']['coord_decisions_followed_by_matching_action_execution'] = followed
    summary['checks']['coord_decisions_followed_by_applied_execution'] = applied_followed
    # contribution -> coordinated decision order for same entity (accepted tick <= decision tick)
    ordered = 0
    for d in coord_decisions:
        own_contribs = [c for c in contributions
                        if c.get('contributor_id') == d.get('entity_id')
                        and c['tick'] <= d['tick']]
        if own_contribs: ordered += 1
    summary['checks']['coord_decisions_with_own_prior_contribution_in_log'] = ordered
    # Some coordinated decisions observe IDs from other contributor? For E6 receiver chunk
    # ledger IDs observed may be propagated IDs not present in telemetry accepted ledger ids.
    summary['checks']['coord_decisions_with_unexplained_observed_id'] = sum(
        1 for d in coord_decisions
        if any(i not in accepted_by_id for i in d.get('observed_contribution_ids', [])))
    # per-entity summary of causal checks
    for eid, ent in summary['entities'].items():
        own_accept = [c for c in contributions if c.get('contributor_id') == eid]
        ent['prior_own_contribution_for_coord'] = bool(
            own_accept and ent.get('coord_tick_min') is not None
            and min(c['tick'] for c in own_accept) <= ent['coord_tick_min'])
        if ent.get('coord_tick_max') is not None and ent.get('below_threshold_tick_max') is not None:
            ent['coord_then_below_threshold'] = ent['below_threshold_tick_max'] > ent['coord_tick_max']
    # Console ledger summaries
    summary['ledger_console'] = {}
    ledgers = parse_console_ledgers(name)
    for label, chunks in ledgers.items():
        info = []
        for c in chunks:
            entries = c['entries']
            shared = [e for e in entries if e['contributor'] not in (None,)]
            info.append({
                'chunk': c['chunk'], 'visible_entries': len(entries),
                'hop_gt0_entries': sum(1 for e in entries if e['hop'] > 0),
                'hop1_entries': sum(1 for e in entries if e['hop'] == 1),
                'cross_chunk_origin_entries': sum(1 for e in entries if e['origin_chunk'] != e['chunk']),
                'contributors': sorted(set(e['contributor'] for e in entries)),
                'kinds': dict(Counter(e['kind'] for e in entries)),
                'max_hop': max([e['hop'] for e in entries], default=0),
                'sample_cross_chunk': [e for e in entries if e['origin_chunk'] != e['chunk']][:3],
            })
        summary['ledger_console'][label] = info
    return summary

def analyze_perturbations():
    name = 'E7_player_perturbations_r5'
    tpath = S / f'{name}_timeline.json'
    if not tpath.exists(): return {'error': 'timeline missing'}
    timeline = json.load(tpath.open())
    events = load_tel(name)
    out = {'name': name, 'timeline_file': str(tpath), 'phases': {}, 'telemetry_lines': len(events),
           'baritone_chat_commands': [e.get('message') for e in timeline if e.get('kind') == 'chat_sent'],
           'probes': [e for e in timeline if e.get('kind') == 'probe']}
    # Determine phase wall intervals from phase_start to next phase_start (or last sample)
    starts = [(i, e) for i, e in enumerate(timeline) if e.get('kind') == 'phase_start']
    for idx, (ti, e) in enumerate(starts):
        phase = e['phase']
        end_wall = None
        if idx + 1 < len(starts):
            end_wall = starts[idx + 1][1]['wall']
        samples = [x for x in timeline[ti:] if x.get('kind') == 'sample' and (end_wall is None or x['wall'] < end_wall)]
        if phase != 'A':
            samples = [x for x in samples if x.get('label', '').startswith(phase + '_')]
        positions = [(x['label'], parse_pos(x.get('pos')), parse_rot(x.get('rotation'))) for x in samples]
        positions = [p for p in positions if p[1] is not None]
        if positions:
            p0, p1 = positions[0][1], positions[-1][1]
            displacement = [round(p1[k] - p0[k], 4) for k in range(3)]
            horiz = round(((p1[0]-p0[0])**2 + (p1[2]-p0[2])**2) ** 0.5, 4)
            ys = [q[1][1] for q in positions]
            max_y = max(ys); jump_samples = sum(1 for y in ys if y > p0[1] + 0.1)
        else:
            p0 = p1 = displacement = None; horiz = 0; max_y = None; jump_samples = 0
        rots = [r for _, _, r in positions if r is not None]
        yaw_delta = round(rots[-1][0] - rots[0][0], 2) if len(rots) >= 2 else 0
        pitch_delta = round(rots[-1][1] - rots[0][1], 2) if len(rots) >= 2 else 0
        # telemetry events in wall interval
        if end_wall is None:
            end_wall = max([x['wall'] for x in timeline]) + 1
        evs = [x for x in events if e['wall'] <= x.get('wall_time_ms', 0)/1000.0 < end_wall]
        decs = [x for x in evs if x['event'] == 'policy_decision']
        coords = [x for x in decs if x.get('coordination_applied')]
        contribs = [x for x in evs if x['event'] == 'contribution_accepted']
        execs = [x for x in evs if x['event'] == 'action_execution']
        out['phases'][phase] = {
            'label': phase,
            'description': {'A': 'stationary baseline', 'B': 'Baritone approach #goto 7 8',
                            'C': 'Baritone retreat #goto 10 8', 'D': 'Baritone strafe #goto 8 11',
                            'E': 'client jump/rotation input'}[phase],
            'samples': len(positions), 'start_pos': p0, 'end_pos': p1,
            'displacement': displacement, 'horizontal_displacement': horiz,
            'yaw_delta_deg': yaw_delta, 'pitch_delta_deg': pitch_delta,
            'max_y': max_y, 'samples_above_start_y': jump_samples,
            'telemetry_events_in_phase': len(evs), 'contributions_accepted': len(contribs),
            'decisions': len(decs), 'coordinated_decisions': len(coords),
            'coordinated_reasons': dict(Counter(x.get('coordination_reason') for x in coords)),
            'executed_applied': sum(1 for x in execs if x.get('applied')),
            'executed_failed': sum(1 for x in execs if not x.get('applied')),
        }
    return out

def main():
    result = {'generated_from': str(S), 'sessions': {}, 'perturbations': analyze_perturbations()}
    for name, desc in SESSIONS:
        result['sessions'][name] = summarize_session(name, desc)
    # Cross-session assertions (explicit, conservative)
    e5 = result['sessions']['E5_full_r4']
    coordoff = result['sessions']['E5_coord_off']
    contoff = result['sessions']['E5_contribution_off']
    e6 = result['sessions']['E6_full_r2']
    noprop = result['sessions']['E6_no_propagation_r2']
    # E6 no-propagation: identify merge tick as first decision where B-tagged UUID (340cbb44...)
    # is in chunk 0,0; count coordinated decisions before merge (separate chunks).
    noprop_events = load_tel('E6_no_propagation_r2')
    b_uuid = '340cbb44-6f32-46c9-a24c-b585cf1e2e71'
    merge_tick = min((x['tick'] for x in noprop_events
                      if x.get('event') == 'policy_decision' and x.get('entity_id') == b_uuid
                      and x.get('chunk_x') == 0 and x.get('chunk_z') == 0), default=None)
    sep_decisions = [x for x in noprop_events if x.get('event') == 'policy_decision'
                     and merge_tick is not None and x['tick'] < merge_tick]
    no_prop_separated_decisions = len(sep_decisions)
    no_prop_separated_coord = sum(1 for x in sep_decisions if x.get('coordination_applied'))
    result['e6_no_propagation_merge_tick'] = merge_tick
    result['e6_no_propagation_separated_decisions'] = no_prop_separated_decisions
    result['e6_no_propagation_separated_coordinated_decisions'] = no_prop_separated_coord
    checks = {
        'E5_positive_both_entities_coordinated': all(
            ent['coordination_applied'] > 0 and ent['coordination_reasons'].get('SALIENCE_ABOVE_THRESHOLD', 0) > 0
            for ent in e5['entities'].values() if ent['contributions_accepted'] > 0 or ent['decisions'] > 0),
        'E5_positive_contributions_present': len(e5['contributions_by_kind']) > 0,
        'E5_positive_coord_observed_ids': e5['checks']['coord_decisions_with_observed_ids'] > 0,
        'E5_positive_matching_execution_followed': e5['checks']['coord_decisions_followed_by_matching_action_execution'] > 0,
        'E5_positive_decay_transition_present': any(ent.get('coord_then_below_threshold') for ent in e5['entities'].values()),
        'E5_coord_off_contributions_present': len(coordoff.get('contributions_by_kind', {})) > 0,
        'E5_coord_off_no_coordination': coordoff['checks'].get('coord_decision_events', 0) == 0,
        'E5_contribution_off_no_contributions': len(contoff.get('contributions_by_kind', {})) == 0,
        'E5_contribution_off_no_coordination': contoff['checks'].get('coord_decision_events', 0) == 0,
        'E6_positive_cross_chunk_ledger_entries': sum(
            x['cross_chunk_origin_entries'] for chunk_list in e6['ledger_console'].values() for x in chunk_list) > 0,
        'E6_positive_both_contributors_coordinated': sum(
            1 for ent in e6['entities'].values() if ent['coordination_applied'] > 0) >= 2,
        'E6_positive_cross_chunk_observed_ids_unexplained_in_local_chunk': e6['checks']['coord_decisions_with_unexplained_observed_id'] > 0,
        'E6_no_propagation_has_no_cross_chunk_entries_before_merge': any(
            'SEPARATE' in label and all(x['cross_chunk_origin_entries'] == 0 for x in chunks)
            for label, chunks in noprop.get('ledger_console', {}).items()),
        'E6_no_propagation_has_local_only_entries': any(
            'SEPARATE' in label and all(x['hop_gt0_entries'] == 0 for x in chunks)
            for label, chunks in noprop.get('ledger_console', {}).items()),
        'E6_no_propagation_no_coordination_while_separated': no_prop_separated_coord == 0 and no_prop_separated_decisions > 0,
    }
    result['assertions'] = checks
    (OUT / 'phase8_analysis_summary.json').write_text(json.dumps(result, indent=2, default=str))
    # Human-readable concise report
    lines = ['# Phase 8 live telemetry analysis (generated)', '',
             f"Source sessions: `{S}`", '']
    for name, desc in SESSIONS:
        s = result['sessions'][name]
        lines += [f'## {name}', f'- {desc}', f"- telemetry lines: {s['telemetry_lines']}",
                  f"- event counts: {s['event_counts']}",
                  f"- contributions by kind: {s['contributions_by_kind']}"]
        for eid, ent in s['entities'].items():
            lines.append(
                f"  - entity `{eid}`: decisions={ent['decisions']}, coord={ent['coordination_applied']}, "
                f"reasons={ent['coordination_reasons']}, observed_ids_nonempty={ent['observed_nonempty']}, "
                f"executions applied/failed={ent['executions_applied']}/{ent['executions_failed']}, "
                f"chunks={ent['chunks']}, coord_ticks={ent.get('coord_tick_min')}..{ent.get('coord_tick_max')}, "
                f"below_threshold_max_tick={ent.get('below_threshold_tick_max')}, "
                f"contributions={ent['contributions_accepted']} {ent['contribution_kinds']}")
        lines.append(f"- checks: {json.dumps(s['checks'])}")
        if s['ledger_console']:
            lines.append('- console ledger outputs:')
            for label, chunks in s['ledger_console'].items():
                for c in chunks:
                    lines.append(f"  - {label} chunk={c['chunk']}: visible={c['visible_entries']}, "
                                 f"hop1={c['hop1_entries']}, cross_chunk_origin={c['cross_chunk_origin_entries']}, "
                                 f"contributors={c['contributors']}")
        lines.append('')
    lines += ['## Player perturbations A-E', '']
    p = result['perturbations']
    lines.append(f"- baritone chat commands sent: {p.get('baritone_chat_commands')}")
    for ph, v in p.get('phases', {}).items():
        lines.append(
            f"- {ph} ({v['description']}): samples={v['samples']}, start={v['start_pos']}, end={v['end_pos']}, "
            f"displacement={v['displacement']}, horizontal={v['horizontal_displacement']}, "
            f"max_y={v['max_y']}, samples_above_start_y={v['samples_above_start_y']}, "
            f"yaw_delta={v['yaw_delta_deg']}, pitch_delta={v['pitch_delta_deg']}, "
            f"decisions={v['decisions']}, coordinated={v['coordinated_decisions']}, "
            f"exec applied/failed={v['executed_applied']}/{v['executed_failed']}")
    lines += ['', '## Assertions', '']
    for k, v in checks.items():
        lines.append(f'- `{k}`: **{v}**')
    (OUT / 'phase8_analysis_summary.md').write_text('\n'.join(lines) + '\n')
    print('\n'.join(lines[-20:]))
    print('WROTE', OUT / 'phase8_analysis_summary.json')

if __name__ == '__main__':
    main()
