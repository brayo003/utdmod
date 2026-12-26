"""Render final pilot result tables into the required markdown reports."""
from __future__ import annotations

import json
import sys
from pathlib import Path

WORK = Path(__file__).resolve().parent.parent


def fmt(x, nd=2):
    if x is None:
        return "NA"
    return f"{float(x):.{nd}f}"


def main():
    stats = json.load(open(WORK / "STAGE5_PILOT_STATISTICS.json"))
    final = stats["pilot3_matched_final"]
    order = ["UTD_RAW", "SCALAR", "BLIND", "SCRAMBLED", "SCRAMBLED_RANDOM", "PRIVILEGED"]
    lines = ["| Condition | Seeds | Validation objective | Harvest credited | Recovery | Discovery rate | Discovered configs (of 8) | At-target steps | Harvest-at-target steps | Harvest-at-target reward | Toward | Away | Toward fraction |",
             "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for cond in order:
        if cond not in final:
            continue
        c = final[cond]; a = c["aggregate"]
        lines.append(
            f"| {cond} | {c['n_seed_records']} | {fmt(a['reward_objective']['mean'])} | "
            f"{fmt(a['harvest_credited']['mean'])} | {fmt(a['recovery_reward']['mean'])} | "
            f"{fmt(a['discovery_rate']['mean'], 3)} | {fmt(a['n_discovered']['mean'], 2)} | "
            f"{fmt(a['at_target_steps']['mean'])} | {fmt(a['harvest_at_target_steps']['mean'])} | "
            f"{fmt(a['harvest_at_target_reward']['mean'])} | {fmt(a['moves_toward']['mean'])} | "
            f"{fmt(a['moves_away']['mean'])} | {fmt(a['target_directed_fraction']['mean'], 3)} |")
    table = "\n".join(lines)

    seed_lines = ["| Condition | Seed | Obj | Harvest credited | Discoveries | At-target steps | Harvest-at-target reward | Toward | Away | Toward fraction |",
                  "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for cond in order:
        if cond not in final:
            continue
        for r in final[cond]["seed_rows"]:
            m = r["means"]
            seed_lines.append(
                f"| {cond} | {r['training_seed']} | {fmt(m['reward_objective'])} | "
                f"{fmt(m['harvest_credited'])} | {int(m['n_discovered'])}/8 | "
                f"{fmt(m['at_target_steps'])} | {fmt(m['harvest_at_target_reward'])} | "
                f"{fmt(m['moves_toward'])} | {fmt(m['moves_away'])} | "
                f"{fmt(m['target_directed_fraction'], 3)} |")
    seed_table = "\n".join(seed_lines)

    gate = stats["pilot3_gate_result"]
    ev = stats["pilot3_pass_evaluation"]
    decision = (f"**{gate['decision']}.** {gate['reason']}\n\n"
                "| Condition | Seeds with discovery | Seeds with harvest at target | Mean discovery rate | Mean harvest-at-target reward | Mean target-directed fraction |\n"
                "|---|---:|---:|---:|---:|---:|\n")
    for cond in order:
        if cond in ev:
            e = ev[cond]
            decision += (f"| {cond} | {e['seeds_with_discovery']}/3 | {e['seeds_with_harvest_at_target']}/3 | "
                         f"{fmt(e['mean_discovery_rate'], 3)} | {fmt(e['mean_harvest_at_target_reward'])} | "
                         f"{fmt(e['mean_target_directed_fraction'], 3)} |\n")
    if gate["decision"] != "PASS":
        decision += ("\nUTD_RAW did not satisfy the proposed behavioral-chain/control-separation criteria on held-out validation; "
                     "no mega-run is authorized. See `STAGE5_MEGA_RUN_READINESS.md` for remaining blockers.")

    p = WORK / "STAGE5_PILOT_EXECUTION_REPORT.md"
    s = p.read_text().replace("FINAL_RESULTS_TABLE", table).replace("FINAL_SEED_TABLE", seed_table).replace("FINAL_DECISION", decision)
    p.write_text(s)

    readiness = WORK / "STAGE5_MEGA_RUN_READINESS.md"
    rs = readiness.read_text()
    evidence = ("\n### Matched final pilot validation evidence (3 seeds x 8 held-out configs, 24 training episodes)\n\n"
                + table + "\n\n### Per-seed evidence\n\n" + seed_table + "\n\n"
                + "Pilot gate result: **" + gate["decision"] + "** - " + gate["reason"] + "\n")
    rs = rs.replace("FINAL_READINESS_EVIDENCE", evidence)
    readiness.write_text(rs)
    print("rendered final tables; gate", gate["decision"])


if __name__ == "__main__":
    main()
