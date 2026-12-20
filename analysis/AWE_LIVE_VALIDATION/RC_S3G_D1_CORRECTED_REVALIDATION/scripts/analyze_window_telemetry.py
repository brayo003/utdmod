#!/usr/bin/env python3
"""Analyze S3-G D1 corrected observation-window causal telemetry.

Usage: analyze_window_telemetry.py T0 T_END [session_mutations.jsonl]
Writes JSON summary and TSV sequence into the evidence directory.
"""
import collections
import json
import os
import re
import sys

EV = '/home/lenovo/Git/new_world/analysis/AWE_LIVE_VALIDATION/RC_S3G_D1_CORRECTED_REVALIDATION'
SESSION = '/home/lenovo/Git/new_world/analysis/AWE_LIVE_VALIDATION/runtime/server/utd_logs/causal_mutations/cmt-1797729201282/mutations.jsonl'
T0 = int(sys.argv[1])
T_END = int(sys.argv[2])
if len(sys.argv) > 3:
    SESSION = sys.argv[3]

STRUCT = {(x, y, z) for x in (-16, -15, -14) for z in (-32, -31, -30) for y in (90, -14)}
EVID = (-12, 66, -28)


def block_name(v):
    if not isinstance(v, str):
        return str(v)
    return v.replace('block.minecraft.', '')


def cell_index(world_x, world_z):
    lx = int(world_x) - ((-1) * 16)
    lz = int(world_z) - ((-2) * 16)
    return (lz // 4) * 4 + (lx // 4)


rows = []
with open(SESSION, encoding='utf-8', errors='replace') as f:
    for line in f:
        line = line.strip()
        if not line:
            continue
        try:
            d = json.loads(line)
        except json.JSONDecodeError:
            continue
        tick = d.get('tick')
        if isinstance(tick, int) and T0 <= tick <= T_END:
            rows.append(d)

mut = [d for d in rows if d.get('event') == 'causal_mutation']
policy = [d for d in rows if d.get('event') == 'policy_evaluation']
other = [d for d in rows if d.get('event') not in ('causal_mutation', 'policy_evaluation')]

by_cat = collections.defaultdict(list)
by_pos = collections.defaultdict(list)
for d in mut:
    cat = d.get('category') or '<none>'
    by_cat[cat].append(d)
    by_pos[(d.get('x'), d.get('y'), d.get('z'))].append(d)

labels = collections.Counter()
for d in mut:
    labels[(d.get('category'), d.get('subsystem'), d.get('class'), d.get('method'))] += 1

transitions = collections.Counter()
for d in mut:
    transitions[(d.get('category'), block_name(d.get('prev')), block_name(d.get('result')))] += 1

# Same-position category pairs / alternations.
overlap = {}
for pos, evs in by_pos.items():
    cats = {e.get('category') for e in evs}
    if len(cats) > 1:
        seq = sorted(evs, key=lambda e: (e.get('seq', 0), e.get('tick', 0)))
        ordered = [e.get('category') for e in seq]
        alternations = sum(1 for a, b in zip(ordered, ordered[1:]) if a != b)
        overlap[str(pos)] = {
            'categories': sorted(cats),
            'count': len(seq),
            'alternations': alternations,
            'first_tick': seq[0].get('tick'),
            'last_tick': seq[-1].get('tick'),
        }

# Evidence-position ordered sequence.
evid_events = sorted(by_pos.get(EVID, []), key=lambda e: (e.get('seq', 0), e.get('tick', 0)))
evid_seq = []
for e in evid_events:
    evid_seq.append({
        'seq': e.get('seq'),
        'tick': e.get('tick'),
        'category': e.get('category'),
        'subsystem': e.get('subsystem'),
        'method': e.get('method'),
        'prev': block_name(e.get('prev')),
        'result': block_name(e.get('result')),
        'triggerEventId': e.get('triggerEventId'),
    })

# Restoration events and labels.
rest = [d for d in mut if d.get('category') == 'GROUND_RESTORATION']
rest_positions = collections.Counter((d.get('x'), d.get('y'), d.get('z')) for d in rest)
rest_labels = collections.Counter((d.get('subsystem'), d.get('class'), d.get('method')) for d in rest)
claimed_rest = [d for d in rest if cell_index(d.get('x'), d.get('z')) in (4, 5, 6, 7)
                 and (int(d.get('x', 0)) // 16) == -1 and (int(d.get('z', 0)) // 16) == -2]

structure_mut = [d for d in mut if (d.get('x'), d.get('y'), d.get('z')) in STRUCT]

chunks = collections.Counter(d.get('chunk') for d in mut)
cat_positions = {c: len({(d.get('x'), d.get('y'), d.get('z')) for d in by_cat[c]}) for c in by_cat}
cat_labels = {}
for c, evs in by_cat.items():
    cat_labels[c] = dict(collections.Counter(
        f"{d.get('subsystem')} / {d.get('class')} / {d.get('method')}" for d in evs))

# Evidence overlapping category counts.
evid_cats = collections.Counter(e.get('category') for e in evid_events)

summary = {
    'session': os.path.basename(os.path.dirname(SESSION)),
    'session_file': SESSION,
    't0': T0,
    't_end_requested': T0 + 5000,
    't_end_analyzed': T_END,
    'in_window_total_records': len(rows),
    'event_counts': dict(collections.Counter(d.get('event') for d in rows)),
    'other_events': len(other),
    'causal_mutation_total': len(mut),
    'categories': {c: len(v) for c, v in sorted(by_cat.items())},
    'category_distinct_positions': dict(sorted(cat_positions.items())),
    'category_labels': dict(sorted(cat_labels.items())),
    'transitions': {f'{a}: {b} -> {c}': n for (a, b, c), n in sorted(transitions.items())},
    'mutation_chunk_distribution': dict(sorted(chunks.items())),
    'mutation_tick_range': [min((d.get('tick') for d in mut), default=None),
                            max((d.get('tick') for d in mut), default=None)],
    'positions_with_multiple_categories': overlap,
    'evidence_position': list(EVID),
    'evidence_position_counts': dict(evid_cats),
    'evidence_position_cell_index': cell_index(EVID[0], EVID[2]),
    'evidence_position_sequence': evid_seq,
    'ground_restoration_total': len(rest),
    'ground_restoration_positions': {str(k): v for k, v in rest_positions.items()},
    'ground_restoration_labels': {f'{s} / {c} / {m}': n for (s, c, m), n in rest_labels.items()},
    'ground_restoration_on_target_claimed_cells': len(claimed_rest),
    'ground_restoration_on_target_claimed_cells_detail': [
        {k: d.get(k) for k in ('seq', 'tick', 'x', 'y', 'z', 'subsystem', 'class', 'method',
                               'prev', 'result', 'chunk', 'triggerEventId')} for d in claimed_rest],
    'structure_coordinate_mutations': len(structure_mut),
    'structure_coordinate_mutation_detail': [
        {k: d.get(k) for k in ('seq', 'tick', 'x', 'y', 'z', 'category', 'method')} for d in structure_mut],
}

json.dump(summary, open(EV + '/scenarios/s3g_d1_corrected_mutation_analysis.json', 'w'), indent=1)
with open(EV + '/scenarios/s3g_d1_corrected_evidence_position_sequence.tsv', 'w') as f:
    f.write('seq\ttick\tcategory\tsubsystem\tmethod\tprev\tresult\ttriggerEventId\n')
    for e in evid_seq:
        f.write('\t'.join(str(e[k]) for k in ('seq', 'tick', 'category', 'subsystem', 'method',
                                              'prev', 'result', 'triggerEventId')) + '\n')
with open(EV + '/scenarios/s3g_d1_corrected_all_mutations.tsv', 'w') as f:
    f.write('seq\ttick\tcategory\tsubsystem\tclass\tmethod\tx\ty\tz\tchunk\tprev\tresult\ttriggerEventId\n')
    for d in sorted(mut, key=lambda e: (e.get('seq', 0), e.get('tick', 0))):
        f.write('\t'.join(str(d.get(k, '')) for k in ('seq', 'tick', 'category', 'subsystem', 'class',
                                                     'method', 'x', 'y', 'z', 'chunk', 'prev', 'result',
                                                     'triggerEventId')) + '\n')

print(json.dumps({k: summary[k] for k in (
    'session', 't0', 't_end_analyzed', 'in_window_total_records', 'event_counts',
    'causal_mutation_total', 'categories', 'category_distinct_positions',
    'mutation_chunk_distribution', 'mutation_tick_range',
    'positions_with_multiple_categories', 'evidence_position_counts',
    'evidence_position_cell_index', 'ground_restoration_total',
    'ground_restoration_positions', 'ground_restoration_labels',
    'ground_restoration_on_target_claimed_cells', 'structure_coordinate_mutations')}, indent=1))
