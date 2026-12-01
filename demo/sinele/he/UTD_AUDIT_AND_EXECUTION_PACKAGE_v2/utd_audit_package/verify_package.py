#!/usr/bin/env python3
"""Sanity-check the packaged UTD audit artifacts; does not compile/run Minecraft."""
import csv, hashlib, json, pathlib, re, zipfile
ROOT=pathlib.Path(__file__).resolve().parent
report=(ROOT/'UTD_ARCHITECTURE_AND_MATH_AUDIT.md').read_text()
assert len(report.splitlines()) >= 1000, f'audit too short: {len(report.splitlines())} lines'
assert '0.0162495555' in report
assert '0.0162156057' not in report
for name in ['utd_reproducibility.py','utd_spatial_reproducibility.py','KIRO_EXECUTION_PROMPT.md','ANTIGRAVITY_EXECUTION_PROMPT.md']:
    assert (ROOT/name).is_file(), f'missing {name}'
results=json.loads((ROOT/'results/utd_reproducibility_results.json').read_text())
spatial=json.loads((ROOT/'results/utd_spatial_reproducibility_results.json').read_text())
assert abs(results['single_stone_current_threshold_0.02']['after_impulse_step']['A']-0.00441)<1e-12
assert not results['single_stone_current_threshold_0.02']['memory_positive_after_second_step']
assert results['single_stone_calibration_threshold_0.003']['memory_positive_after_second_step']
assert spatial['linearization']['zero_state_linearly_unstable']
assert abs(spatial['linearization']['largest_real_eigenvalue_per_integration_step']-0.016249555531708544)<1e-12
assert spatial['seeded_nonlinear_run']['external_events_after_seed']==0
expected={'gameplay_events.csv':1007,'substrate_snapshots_sampled.csv':3261,'actuator_decisions.csv':3817,'field_summaries.csv':15,'interpretation_snapshots_sampled.csv':3160}
for name,n in expected.items():
    with (ROOT/'data'/name).open(newline='') as f: rows=list(csv.DictReader(f))
    assert len(rows)==n,(name,len(rows),n)
with (ROOT/'data/gameplay_events.csv').open(newline='') as f:
    event_rows=list(csv.DictReader(f))
assert 'player' not in event_rows[0].keys()
assert all(float(row['magnitude']) == 0.0 for row in event_rows), 'expected historical logging gap: all event magnitudes zero'
with (ROOT/'data/actuator_decisions.csv').open(newline='') as f:
    actuator_rows=list(csv.DictReader(f))
assert min(int(row['tick']) for row in actuator_rows) > 15093, 'historical tick-clock mismatch should remain visible'
summary=json.loads((ROOT/'data/session_summary.json').read_text())
assert summary['final_tick']==15093 and summary['total_mining_events']==1007
print('PASS: audit line count',len(report.splitlines()))
print('PASS: reproducibility outputs and threshold invariants')
print('PASS: full 3x3 Jacobian eigenvalue',spatial['linearization']['largest_real_eigenvalue_per_integration_step'])
print('PASS: historical telemetry row counts',expected)
print('PASS: historical logging/tick anomalies preserved and player column anonymized')
print('LIMITATION: no Java compilation or live Minecraft test was run by this script')
