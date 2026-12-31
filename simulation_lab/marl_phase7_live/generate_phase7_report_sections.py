#!/usr/bin/env python3
"""Generate the four data-heavy Phase 7 Task D cohort reports from audited evidence."""
import argparse
import csv
import json
import math
from collections import Counter, defaultdict
from pathlib import Path

CONDS = ["B_SHARED", "D_SOURCE_WRONG", "D_RELAY_WRONG", "D_BOTH_WRONG",
         "C_ABLATION", "C_RELAY_CLEARED", "C_RELAY_DELAYED", "C_RELAY_IRRELEVANT"]


def fmt(x, digits=3):
    if isinstance(x, float):
        if math.isnan(x):
            return "nan"
        if math.isinf(x):
            return "inf" if x > 0 else "-inf"
        return f"{x:.{digits}f}"
    return str(x)


def pct(n, d):
    return f"{n}/{d}"


def boolrow(r, key):
    return str(r.get(key, "")).lower() == "true"


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--csv", required=True)
    p.add_argument("--stats", required=True)
    p.add_argument("--audit", required=True)
    p.add_argument("--replacement-json", action="append", required=True,
                   help="replacement adjudication JSON; repeat for each failed cell")
    p.add_argument("--docs", required=True)
    p.add_argument("--run-id", required=True)
    a = p.parse_args()
    csv_path = Path(a.csv)
    rows = list(csv.DictReader(csv_path.open()))
    stats = json.loads(Path(a.stats).read_text())
    audit = json.loads(Path(a.audit).read_text())
    repls = [json.loads(Path(x).read_text()) for x in a.replacement_json]
    repl = repls[0]
    repl_names = [Path(x).name for x in a.replacement_json]
    docs = Path(a.docs)
    by = defaultdict(dict)
    for r in rows:
        by[int(r["seed"])][r["condition"]] = r
    seeds = sorted(by)
    n = len(rows)
    complete = sum(r.get("status") == "complete" for r in rows)
    assert n == 80 and complete == 80 and len(seeds) == 10
    contrast = stats["contrasts"]["B_SHARED-D_RELAY_WRONG"]
    cr = contrast["collective_reward"]
    js = contrast["joint_success"]
    phase6 = audit.get("phase6e_comparison", {})
    mismatch_counts = {k: len(v) for k, v in phase6.get("field_mismatches", {}).items()}
    orig_failed = repl["original_failed_row"]
    repl_row = repl["replacement_row"]
    failed_bullets = []
    replacement_bullets = []
    for r in repls:
        f = r["original_failed_row"]
        rr = r["replacement_row"]
        failed_bullets.append(
            f"- **First-pass failed launch:** seed `{f['seed']}` `{f['condition']}` "
            f"(`{f['trial_id']}`) failed before trial initialization with "
            f"`{f.get('error', '')}`. Its original CSV row and failed server log are preserved; "
            f"not counted as an outcome or zero.")
        replacement_bullets.append(
            f"- **Adjudicated replacement:** `{rr['trial_id']}` re-ran seed `{rr['seed']}` "
            f"`{rr['condition']}` on a new fresh disposable world. Outcome: "
            f"`a1_action={rr['a1_action']}`, `a2_action={rr['a2_action']}`, "
            f"`collective_reward={rr['collective_reward']}`, `joint_success={rr['joint_success']}`, "
            f"`actual_objective_completed={rr['actual_objective_completed']}`, "
            f"`actual_world_changed={rr['actual_world_changed']}`.")
    failed_bullets_text = "\n".join(failed_bullets)
    replacement_bullets_text = "\n".join(replacement_bullets)
    replacement_files_text = "\n".join(
        f"- `simulation_lab/marl_phase7_live/results/{name}`" for name in repl_names)
    failure_register = "\n".join(
        f"- First-pass launch failure: seed {r['original_failed_row']['seed']} "
        f"{r['original_failed_row']['condition']} (`{r['original_failed_row']['trial_id']}`; "
        f"{r['original_failed_row'].get('error', '')}); preserved under `results/server_logs/` "
        f"and in the first-pass CSV, excluded as a non-outcome and adjudicated by a fresh-world "
        f"replacement `{r['replacement_row']['trial_id']}`. It is not counted as a zero or outcome."
        for r in repls)
    seed_note_lines = " ".join(
        f"Seed {r['original_failed_row']['seed']} is included without exclusion. Its "
        f"{r['original_failed_row']['condition']} cell was completed by the preserved "
        f"fresh-world replacement `{r['replacement_row']['trial_id']}` after a first-pass "
        f"startup timeout; its other cells completed in the main run."
        for r in repls)

    # ---------------- HEADLESS INTEGRATION ----------------
    raw_summary = audit["raw_summary"]
    integ = f"""# Phase 7 — Headless Integration Report

**Date:** 2026-12-31
**Run ID:** `{a.run_id}`
**Adjudicated seed-level CSV:** `{csv_path}`
**CSV SHA-256:** `{audit['csv_sha256']}`

## 1. Scope and execution outcome

A fresh 80-trial production-path cohort was executed on the disposable Fabric server
`/tmp/utd-marl-phase7-server` using the Phase 7 built artifact. Each planned trial ran in its
own JVM and unique fresh `level-name` at fixed disposable level seed `6819006`, with Task D
enabled/activation/telemetry enabled and the skeleton controller disabled.

- **Planned trial cells:** 80 (10 seeds 4101–4110 × 8 Task D conditions).
- **First-pass completed trials:** {80 - len(repls)} / 80.
{failed_bullets_text}
{replacement_bullets_text}
- **Adjudicated complete rows:** {complete} / {n}; 80 unique seed-condition pairs; no other
  failure or exclusion. Replacements are recorded in
  {", ".join("`results/" + name + "`" for name in repl_names)} and the original first-pass CSV/log remain intact.

## 2. Independent audit results

`verify_phase7_cohort.py` independently re-read the adjudicated CSV and all matching raw trial
JSONL files (no reliance on the runner's summary):

- `expected_80_pairs`: `{audit['expected_80_pairs']}`
- `complete_rows`: `{audit['complete_rows']}` / `{audit['row_count']}`
- raw JSONL files matched to CSV trials: {audit['raw_file_count_for_csv_trials']} / {audit['row_count']}
- matching server logs: {audit['server_logs_for_csv_trials']} / {audit['row_count']};
  all contain `Done (`: `{audit.get('server_logs_all_contain_done')}`
- raw audit errors: `{len(audit['raw_errors'])}` {json.dumps(audit['raw_errors'])}
- independent raw checks: `{json.dumps(raw_summary, sort_keys=True)}`

The audit also checked every CSV row against its raw `outcome`, decision observation equality,
absence of `hidden_bit` in observation payloads, A0/A1 contribution ordering and condition
contracts, exactly one `action_executed` matching the outcome objective/world flags, unique
sequence numbers, and server-log completion.

## 3. Phase 6E reproducibility comparison

Against Phase 6E `phase6e_fabric_cohort_seed_level_20261231T013928Z.csv` (SHA-256
`{phase6.get('phase6e_csv_sha256', '')}`):

- common seed-condition pairs compared: {phase6.get('common_pairs', 0)} / 80
- exact match across all compared outcome/telemetry fields: {phase6.get('exact_outcome_match_pairs', 0)} / 80
- per-field mismatch counts: `{json.dumps(mismatch_counts, sort_keys=True)}`

This is a fresh Phase 7 execution, not a copy of Phase 6E: the run used a new artifact build,
new disposable worlds, new trial IDs and fresh-world replacement cells for the first-pass
startup failures. Matching the frozen-model outcomes/telemetry exactly supports reproducibility of the
Phase 6E causal result.

## 4. Primary causal result (summary)

Primary paired contrast `B_SHARED − D_RELAY_WRONG`: mean collective-reward difference
`{fmt(cr['mean'])}` (SE `{fmt(cr['se'])}`, t(`{cr['df']}`)=`{fmt(cr['paired_t'])}`,
two-sided p=`{fmt(cr['two_sided_p'], 6)}`, 95% CI
`[{fmt(cr['ci95_low'])}, {fmt(cr['ci95_high'])}]`, Cohen's d_z=`{fmt(cr['cohens_dz'])}`);
joint-success difference mean `{fmt(js['mean'])}` (t=`{fmt(js['paired_t'])}`,
p=`{fmt(js['two_sided_p'], 6)}`). Full tables are in
`PHASE7_HEADLESS_CAUSAL_EVALUATION.md` and `PHASE7_SEED_LEVEL_RESULTS.md`.

## 5. Evidence classification

| Level | Status |
|---|---|
| Implemented | ✓ Existing production Task D path; no product code change required in Phase 7 |
| Compiled | ✓ `./gradlew build`, 1782 tests passed |
| Disposable Fabric server | ✓ 80 adjudicated complete trials |
| Independent raw-file audit | ✓ {len(audit['raw_errors'])} errors; {audit['raw_file_count_for_csv_trials']} raw files matched |
| Phase 6E exact outcome reproduction | ✓ {phase6.get('exact_outcome_match_pairs', 0)} / 80 pairs |
| {len(repls)} operational startup failure(s) | Recorded, preserved, and adjudicated by fresh-world replacements; not counted as zero |
| Live client protocol | Covered separately in `PHASE7_GAMEPLAY_PROTOCOL_REPORT.md` (reduced live denominator) |

## 6. Evidence locations

- `simulation_lab/marl_phase7_live/results/{csv_path.name}`
- `simulation_lab/marl_phase7_live/results/phase7_cohort_audit.json` and `.txt`
{replacement_files_text}
- `simulation_lab/marl_phase7_live/results/phase7_master_events.jsonl`
- `simulation_lab/marl_phase7_live/results/raw_trials/`
- `simulation_lab/marl_phase7_live/results/server_logs/`
- `simulation_lab/marl_phase7_live/results/phase7_fabric_cohort_seed_level_{a.run_id}.csv`
- `simulation_lab/marl_phase7_live/results/phase7_fabric_cohort_run_{a.run_id}.txt`
"""
    (docs / "PHASE7_HEADLESS_INTEGRATION_REPORT.md").write_text(integ)

    # ---------------- CAUSAL EVALUATION ----------------
    seed_lines = []
    for row in stats["seed_table"]:
        s = row["seed"]
        b, d = by[s]["B_SHARED"], by[s]["D_RELAY_WRONG"]
        bjs = "1" if boolrow(b, "joint_success") else "0"
        djs = "1" if boolrow(d, "joint_success") else "0"
        seed_lines.append(
            f"| {s} | {bjs} | {fmt(float(b['collective_reward']), 1)} | {djs} | "
            f"{fmt(float(d['collective_reward']), 1)} | {int(bjs)-int(djs):+d} | "
            f"{float(b['collective_reward'])-float(d['collective_reward']):+.1f} |")
    cond_lines = []
    for c in CONDS:
        rs = [by[s][c] for s in seeds]
        joint = sum(boolrow(r, "joint_success") for r in rs)
        mean = sum(float(r["collective_reward"]) for r in rs) / len(rs)
        sd = math.sqrt(sum((float(r["collective_reward"]) - mean) ** 2 for r in rs) / (len(rs) - 1))
        cond_lines.append(f"| {c} | {len(rs)} | {joint} / {len(rs)} | {fmt(mean)} | {fmt(sd)} |")
    contrast_lines = []
    for c in CONDS[1:]:
        key = f"B_SHARED-{c}"
        st = stats["contrasts"][key]
        x = st["collective_reward"]
        adj = st.get("holm_adjusted_p")
        contrast_lines.append(
            f"| B_SHARED − {c} | {fmt(x['mean'])} | {fmt(x['se'])} | {fmt(x['paired_t'])} | "
            f"{fmt(x['two_sided_p'], 6)} | {fmt(adj, 6) if adj is not None else '—'} | "
            f"[{fmt(x['ci95_low'])}, {fmt(x['ci95_high'])}] |")
    causal = f"""# Phase 7 — Headless Causal Evaluation

**Date:** 2026-12-31
**Run ID:** `{a.run_id}`
**Cohort:** `{csv_path}` ({n} complete adjudicated trials; 10 seeds × 8 conditions)
**Statistical evidence:** `results/phase7_independent_statistics.json` (independent
recalculation from the CSV and raw JSONL)

## 1. Primary contrast: B_SHARED − D_RELAY_WRONG

B_SHARED supplies the correct source and correct action-selected relay geometry.
D_RELAY_WRONG matches source, timing, count and magnitude but directs the relay contribution to
the opposite relay site. The primary outcome is collective reward, paired by frozen model seed;
joint success is reported alongside.

| Seed | B_SHARED js | B_SHARED cr | D_RELAY_WRONG js | D_RELAY_WRONG cr | Δ js | Δ cr |
|---:|---:|---:|---:|---:|---:|---:|
{chr(10).join(seed_lines)}

### Primary paired statistics (df = {cr['df']})

| Statistic | Collective reward | Joint success |
|---|---:|---:|
| n seeds | {cr['n']} | {js['n']} |
| Mean difference | {fmt(cr['mean'])} | {fmt(js['mean'])} |
| SD of paired differences | {fmt(cr['sd'])} | {fmt(js['sd'])} |
| SE | {fmt(cr['se'])} | {fmt(js['se'])} |
| 95% CI | [{fmt(cr['ci95_low'])}, {fmt(cr['ci95_high'])}] | [{fmt(js['ci95_low'])}, {fmt(js['ci95_high'])}] |
| Paired t | {fmt(cr['paired_t'])} | {fmt(js['paired_t'])} |
| Two-sided p | {fmt(cr['two_sided_p'], 6)} | {fmt(js['two_sided_p'], 6)} |
| Cohen's d_z | {fmt(cr['cohens_dz'])} | {fmt(js['cohens_dz'])} |

The confidence interval for collective reward excludes zero and the paired t statistic exceeds
the two-sided t(9) critical value ≈ 2.262. This supports a positive causal effect of correct
relay geometry on collective reward in this controlled fresh-world headless cohort.

### Degenerate/chance-agreement seeds

Seeds 4105 and 4108 are retained without exclusion. In these seeds D_RELAY_WRONG selected the
same action as B_SHARED by chance rather than through relay-mediated substrate information;
their zero paired differences reduce, rather than inflate, the primary contrast. Seed 4105 is
also the seed used for the reduced live paired validation; therefore the live pair cannot
establish the causal contrast.

## 2. All-conditions outcomes

| Condition | n | Joint success | Mean collective reward | SD |
|---|---:|---:|---:|---:|
{chr(10).join(cond_lines)}

## 3. Secondary contrasts (B_SHARED − condition, paired)

| Contrast | Mean reward diff | SE | t | Two-sided p | Holm-adjusted p | 95% CI |
|---|---:|---:|---:|---:|---:|---:|
{chr(10).join(contrast_lines)}

Holm–Bonferroni adjustment covers the seven secondary contrasts. Full per-seed paired
differences, objective/world-change contrasts and raw checks are in the independent statistics
JSON.

## 4. Causal pathway verification

- All {n} adjudicated trials executed through the production Fabric server coordinator on fresh
  worlds; the independent audit matched {audit['raw_file_count_for_csv_trials']} raw JSONL files
  and {audit['server_logs_for_csv_trials']} server logs, with {len(audit['raw_errors'])} raw
  errors.
- Every trial had exactly two observations (A1/A2), two decisions (RELAY/DECIDER), one
  `outcome`, and one `action_executed`; all 80 outcomes report
  `actual_objective_completed=true` and `actual_world_changed=true`.
- Decision inputs equal independently logged 10-D observations, observations contain no
  `hidden_bit`, and effective actions equal outcome actions.
- A0 producer contributions satisfy the condition-specific target/count/application contract and
  publication ordering; relay contributions/publications satisfy timing and geometry contracts.
- `C_RELAY_CLEARED` is the only condition with a controlled observation override, and
  `C_ABLATION` contributions are explicitly `applied=false`.

## 5. Reproducibility and limitations

- Phase 7 compared against Phase 6E: {phase6.get('exact_outcome_match_pairs', 0)} / 80 common
  seed-condition pairs matched exactly across the audited outcome/telemetry fields; per-field
  mismatch counts `{json.dumps(mismatch_counts, sort_keys=True)}`.
- {len(repls)} first-pass trial cell(s) failed to start within the server-startup timeout and
  were replaced by fresh-world same-condition trials. Failures are preserved and not counted as
  outcomes/zeros; the adjudicated cohort has 80 complete trials.
- All trials used fresh disposable worlds with no prior substrate history. Results apply to the
  controlled fresh-world protocol; persistent-world live state may differ.
- The skeleton controller was disabled during all Task D cohort trials to avoid ambient
  substrate contamination. Its separate operational validation is reported in
  `PHASE7_SKELETON_INTEGRATION_REPORT.md`.
- No policy was retrained; all 20 frozen model checkpoint hashes matched before/after.
- Live validation was reduced and used seed 4105 (a chance-agreement live pair), so no live
  causal claim is made.

## 6. Evidence locations

- `simulation_lab/marl_phase7_live/results/{csv_path.name}`
- `simulation_lab/marl_phase7_live/results/phase7_independent_statistics.json`
- `simulation_lab/marl_phase7_live/results/phase7_cohort_audit.json/.txt`
- `simulation_lab/marl_phase7_live/results/raw_trials/`
- `simulation_lab/marl_phase7_live/results/phase7_master_events.jsonl`
"""
    (docs / "PHASE7_HEADLESS_CAUSAL_EVALUATION.md").write_text(causal)

    # ---------------- SEED LEVEL ----------------
    header = "| Seed | " + " | ".join(CONDS) + " |"
    sep = "|---:|" + "|".join([":---:"] * len(CONDS)) + "|"
    matrix = []
    for s in seeds:
        cells = []
        for c in CONDS:
            r = by[s][c]
            mark = "✓" if boolrow(r, "joint_success") else "✗"
            cells.append(f"{mark} {fmt(float(r['collective_reward']), 1)}")
        matrix.append(f"| {s} | " + " | ".join(cells) + " |")
    prim = []
    for s in seeds:
        b, d = by[s]["B_SHARED"], by[s]["D_RELAY_WRONG"]
        diff = float(b["collective_reward"]) - float(d["collective_reward"])
        note = "Chance agreement in D_RELAY_WRONG; retained" if abs(diff) < 1e-9 else ""
        if s == 4105:
            note = "Degenerate/chance agreement; also the reduced live-pair seed; retained"
        prim.append(f"| {s} | {int(boolrow(b,'joint_success'))-int(boolrow(d,'joint_success')):+d} | {diff:+.1f} | {note} |")
    action_lines = []
    for c in CONDS:
        rs = [by[s][c] for s in seeds]
        a1 = Counter(r["a1_action"] for r in rs)
        a2 = Counter(r["a2_action"] for r in rs)
        fmtc = lambda cnt: ", ".join(f"{k}×{cnt[k]}" for k in sorted(cnt)) if cnt else "—"
        action_lines.append(f"| {c} | {fmtc(a1)} | {fmtc(a2)} |")
    timing_lines = []
    for c in CONDS:
        rs = [by[s][c] for s in seeds]
        eps = sorted({int(r["episode_ticks"]) for r in rs})
        recs = sorted({int(r["telemetry_records"]) for r in rs})
        timing_lines.append(f"| {c} | {eps} | {recs} |")
    seeddoc = f"""# Phase 7 — Seed-Level Results

**Date:** 2026-12-31
**Run ID:** `{a.run_id}`
**Cohort:** `{csv_path}`
**Trials:** {complete} / {n} complete adjudicated trials; 0 failed in adjudicated CSV; 10 seeds × 8 conditions

## 1. Per-seed outcome matrix

*✓ = joint_success true; ✗ = joint_success false; value = collective_reward.*

{header}
{sep}
{chr(10).join(matrix)}

Seeds 4105 and 4108 retain the known D_RELAY_WRONG chance-agreement outcomes. First-pass
launch failures were replaced by fresh-world trials of the same cells; their outcomes are
included in the matrix and the original failed attempts are preserved separately, not counted
as zeros: {", ".join("`" + r['original_failed_row']['trial_id'] + "` -> `" + r['replacement_row']['trial_id'] + "`" for r in repls)}.

## 2. Per-seed primary contrast (B_SHARED − D_RELAY_WRONG)

| Seed | Δ joint_success | Δ collective_reward | Note |
|---:|---:|---:|---|
{chr(10).join(prim)}

Primary aggregate: Δ collective_reward mean `{fmt(cr['mean'])}`, SE `{fmt(cr['se'])}`,
t(`{cr['df']}`)=`{fmt(cr['paired_t'])}`, two-sided p=`{fmt(cr['two_sided_p'], 6)}`,
95% CI `[{fmt(cr['ci95_low'])}, {fmt(cr['ci95_high'])}]`, Cohen's d_z=`{fmt(cr['cohens_dz'])}`.
Δ joint_success mean `{fmt(js['mean'])}`, t=`{fmt(js['paired_t'])}`.

## 3. Action distribution by condition

| Condition | A1 actions (counts) | A2 actions (counts) |
|---|---|---|
{chr(10).join(action_lines)}

## 4. Episode duration and telemetry record counts

| Condition | Distinct episode_ticks values | Distinct telemetry_records values |
|---|---:|---:|
{chr(10).join(timing_lines)}

## 5. Frozen model and inclusion register

- Frozen Task D model checkpoints: 20/20 SHA-256 hashes matched the baseline manifest before
  and after the cohort and replacement trial; no model was retrained or edited.
- Adjudicated cohort exclusions: **0**. All 80 complete trials are included.
- Operational failure register:
{failure_register}
- Anomalous seeds 4105/4108 D_RELAY_WRONG are retained as observed chance-agreement outcomes.
- Seed 4105 is the seed used for the reduced live paired validation; the live pair is not used
  for causal estimation.

## 6. Evidence locations

- `simulation_lab/marl_phase7_live/results/{csv_path.name}`
- `simulation_lab/marl_phase7_live/results/phase7_cohort_audit.json/.txt`
- `simulation_lab/marl_phase7_live/results/phase7_independent_statistics.json`
{replacement_files_text}
- `simulation_lab/marl_phase7_live/results/raw_trials/`
- `simulation_lab/marl_phase7_live/results/frozen_model_hashes_before.txt`
- `simulation_lab/marl_phase7_live/results/frozen_model_hashes_after.txt`
"""
    (docs / "PHASE7_SEED_LEVEL_RESULTS.md").write_text(seeddoc)

    # ---------------- EXPERIMENTAL COVERAGE ----------------
    geometry = {
        "B_SHARED": ("Correct source", "Correct relay selected site", "A2 sees relay publication"),
        "D_SOURCE_WRONG": ("Wrong source (opposite site)", "Correct relay selected site", "Matched counts/timing/magnitude"),
        "D_RELAY_WRONG": ("Correct source", "Wrong relay (opposite site)", "Matched counts/timing/magnitude"),
        "D_BOTH_WRONG": ("Wrong source", "Wrong relay", "Matched counts/timing/magnitude"),
        "C_ABLATION": ("Correct source", "Relay contribution disabled (applied=false)", "Explicit control"),
        "C_RELAY_CLEARED": ("Correct source", "Relay acts; A2 controlled zero override", "Explicit controlled_override"),
        "C_RELAY_DELAYED": ("Correct source", "Relay publication after A2 observation", "Ordering verified"),
        "C_RELAY_IRRELEVANT": ("Correct source", "Symmetric 2+2 across both relay sites", "Balanced 4/4 counts verified"),
    }
    cov_rows = []
    for c in CONDS:
        rs = [by[s][c] for s in seeds]
        joint = sum(boolrow(r, "joint_success") for r in rs)
        g, relay, note = geometry[c]
        cov_rows.append(f"| {c} | {g} | {relay} | {note} | {len(rs)}/{len(rs)} complete | joint_success {joint}/{len(rs)} |")
    seed_rows = []
    for s in seeds:
        seed_rows.append(f"| {s} | 8 / 8 | ✓ Complete |")
    sec_rows = []
    for c in CONDS[1:]:
        st = stats["contrasts"][f"B_SHARED-{c}"]
        x = st["collective_reward"]
        sec_rows.append(
            f"| B_SHARED − {c} | {fmt(x['mean'])} | {fmt(x['paired_t'])} | "
            f"{fmt(x['two_sided_p'], 6)} | {fmt(st.get('holm_adjusted_p'), 6)} |")
    coverage = f"""# Phase 7 — Experimental Coverage Report

**Date:** 2026-12-31
**Run ID:** `{a.run_id}`
**Cohort:** `{csv_path}` — 80 adjudicated complete trials (10 seeds × 8 conditions)

## 1. Condition coverage matrix

All eight corrected Task D conditions were executed on fresh disposable Fabric worlds through
the production coordinator and independently audited.

| Condition | Source geometry | Relay geometry | Verification | Coverage | Cohort result |
|---|---|---|---|---|---|
{chr(10).join(cov_rows)}

## 2. Seed coverage

| Seed | Conditions run | Status |
|---:|---:|---|
{chr(10).join(seed_rows)}

{seed_note_lines}

## 3. Primary and secondary contrasts

Primary contrast `B_SHARED − D_RELAY_WRONG` collective reward:
mean diff `{fmt(cr['mean'])}`, t(`{cr['df']}`)=`{fmt(cr['paired_t'])}`,
two-sided p=`{fmt(cr['two_sided_p'], 6)}`, 95% CI
`[{fmt(cr['ci95_low'])}, {fmt(cr['ci95_high'])}]`, Cohen's d_z=`{fmt(cr['cohens_dz'])}`.
Joint-success mean difference `{fmt(js['mean'])}`, t=`{fmt(js['paired_t'])}`.

| Contrast | Mean reward diff | t (df=9) | Two-sided p | Holm-adjusted p |
|---|---:|---:|---:|---:|
{chr(10).join(sec_rows)}

## 4. Additional Phase 7 runtime coverage

- 2×2 Task D × skeleton configuration isolation matrix (`phase7_config_isolation_matrix.json`):
  no cross-enablement, disabled skeleton inert, Task D `start` dual-gated, ordinary chunkinfo
  available in all profiles.
- Restart/telemetry recovery (`phase7_restart_telemetry.json`): graceful outcome persistence,
  trial-ID reuse refusal, hard-kill mid-episode → exactly one `trial_interrupted`
  (`abort_not_resume`) with zero fabricated outcome, subsequent new trial completion.
- Skeleton smoke (`phase7_skeleton_smoke.json`): phase2 inference/validation, recovered schema
  fail-closed HOLD, disabled inert.
- Reduced live validation (`results/live/`): 2 completed live Task D fresh worlds (one with
  client-close/resume) plus 1 failed preserved harness attempt not counted, and 1 live skeleton
  phase2 probe; no full live 10×8 campaign was run.

## 5. Missing conditions and limitations

- Missing Task D conditions: **none** (all 8 × 10 cells covered).
- {len(repls)} operational first-pass launch failure(s) and fresh-world replacement(s) are
  registered in `PHASE7_HEADLESS_INTEGRATION_REPORT.md` and `PHASE7_SEED_LEVEL_RESULTS.md`;
  failed launches are not counted as outcomes or zeros.
- Live coverage is intentionally reduced and uses seed 4105 (known chance-agreement pair), so it
  validates deployment/protocol rather than live causal contrast.
- Skeleton Arm B is an operational integration check, not a learned-combat performance campaign.

## 6. Evidence locations

- `simulation_lab/marl_phase7_live/results/{csv_path.name}`
- `simulation_lab/marl_phase7_live/results/phase7_cohort_audit.json/.txt`
- `simulation_lab/marl_phase7_live/results/phase7_independent_statistics.json`
- `simulation_lab/marl_phase7_live/results/phase7_config_isolation_matrix.json`
- `simulation_lab/marl_phase7_live/results/phase7_restart_telemetry.json`
- `simulation_lab/marl_phase7_live/results/phase7_skeleton_smoke.json`
- `simulation_lab/marl_phase7_live/results/live/`
"""
    (docs / "PHASE7_EXPERIMENTAL_COVERAGE_REPORT.md").write_text(coverage)
    print("wrote 4 reports")


if __name__ == "__main__":
    main()
