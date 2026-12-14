"""
Phase 14G analysis and report.

Reads arm JSON results, applies the pre-registered selection rule, classifies
the scientific outcome and writes PHASE14G_REPORT.md. No training happens here.
"""
from __future__ import annotations

import json
import os

import numpy as np

import phase14g_config as C


# --------------------------------------------------------------------------- helpers
def load_json(path: str):
    with open(path) as fh:
        return json.load(fh)


def arm_digest(raw: dict) -> dict:
    history = raw["history"]
    recovery_events = int(sum(row.get("recovery_events", 0) for row in history))
    qualifying = int(sum(row.get("qualifying_rest_runs", 0) for row in history))
    eligible_runs = int(sum(row.get("runs_reaching_eligibility", 0) for row in history))
    payout_runs = int(sum(row.get("runs_with_recovery", 0) for row in history))
    max_run = int(max((row.get("max_rest_run", 0) for row in history), default=0))
    returns = [float(row.get("mean_return", 0.0)) for row in history]
    final = history[-1] if history else {}
    auto = raw.get("eval_autonomous", {})
    forced = raw.get("eval_forced", {})
    return {
        "name": raw["name"],
        "family": raw["cfg"].get("family"),
        "label": raw["cfg"].get("label"),
        "seed": raw.get("seed"),
        "updates": int(len(history)),
        "training_recovery_events": recovery_events,
        "training_qualifying_rest_runs": qualifying,
        "training_runs_reaching_eligibility": eligible_runs,
        "training_runs_with_recovery": payout_runs,
        "training_max_rest_run": max_run,
        "training_return_sd": float(np.std(returns)) if returns else 0.0,
        "final_policy_entropy": final.get("policy_entropy"),
        "final_mean_p_rest": final.get("mean_p_rest"),
        "final_mean_return": final.get("mean_return"),
        "autonomous_total": auto.get("aggregate", {}).get("total"),
        "autonomous_recovery": auto.get("aggregate", {}).get("recovery"),
        "autonomous_max_rest_run": auto.get("max_rest_run"),
        "autonomous_episodes_with_recovery": auto.get("episodes_with_recovery"),
        "forced_total": forced.get("aggregate", {}).get("total"),
        "forced_recovery": forced.get("aggregate", {}).get("recovery"),
        "forced_max_rest_run": forced.get("max_rest_run"),
    }


def _score(entry: dict):
    return (
        float(entry.get("autonomous_recovery") or 0.0),
        int(entry.get("training_recovery_events") or 0),
        int(entry.get("training_qualifying_rest_runs") or 0),
        -float(entry.get("training_return_sd") or 0.0),
    )


def select_combined(screening: dict, baseline: dict) -> dict:
    """Apply the pre-registered rule. Returns a resolved combined configuration."""
    entries = {name: arm_digest(raw) for name, raw in screening.items()}
    all_entries = dict(entries)
    all_entries["baseline"] = arm_digest(baseline)
    baseline_qual = all_entries["baseline"]["training_qualifying_rest_runs"]
    baseline_events = all_entries["baseline"]["training_recovery_events"]

    recovery_arms = [n for n, e in entries.items() if e["training_recovery_events"] > 0]
    qualifying_arms = [n for n, e in entries.items()
                       if e["training_qualifying_rest_runs"] > baseline_qual]
    pool = recovery_arms or qualifying_arms
    if not pool:
        pool = list(entries)

    temporal = [n for n in pool if entries[n]["family"] in ("B1", "B2")]
    entropy = [n for n in pool if entries[n]["family"] == "C"]
    best_temporal = max(temporal, key=lambda n: _score(entries[n])) if temporal else None
    best_entropy = max(entropy, key=lambda n: _score(entries[n])) if entropy else None

    cfg = C.combined_cfg()
    rationale = {
        "baseline_qualifying": baseline_qual,
        "baseline_recovery_events": baseline_events,
        "recovery_arms": recovery_arms,
        "qualifying_arms": qualifying_arms,
        "pool": pool,
        "best_temporal": best_temporal,
        "best_entropy": best_entropy,
    }

    if best_temporal:
        tcfg = screening[best_temporal]["cfg"]
        cfg["sticky_p"] = float(tcfg.get("sticky_p", 0.0))
        cfg["k"] = int(tcfg.get("k", 1))
        cfg["temporal_from"] = best_temporal
        # A mechanism absent from the winning arm is added only if its own arm
        # was eligible for combination.
        if cfg["k"] == 1 and "b2_persist_16" in pool:
            cfg["k"] = 16
            rationale["added_persistence"] = "b2_persist_16 (eligible: qualified runs)"
        if cfg["sticky_p"] <= 0.0 and "b1_sticky_085" in pool:
            cfg["sticky_p"] = 0.85
            rationale["added_stickiness"] = "b1_sticky_085 (eligible: qualified runs)"
    else:
        # No temporal arm was eligible. Do not add a persistence mechanism
        # that failed its own screening test; keep the baseline action process.
        cfg["sticky_p"] = 0.0
        cfg["k"] = 1
        rationale["fallback"] = (
            "no eligible temporal arm; combined arm keeps baseline persistence "
            "and adds entropy only if that arm is eligible")

    if best_entropy:
        ecfg = screening[best_entropy]["cfg"]
        final_entropy = entries[best_entropy].get("final_policy_entropy") or 0.0
        if entries[best_entropy]["training_recovery_events"] > 0 or final_entropy > 0.9:
            cfg["entropy_coeff"] = float(ecfg.get("entropy_coeff", C.ENTROPY_BASELINE))
            cfg["entropy_final"] = ecfg.get("entropy_final")
            cfg["entropy_from"] = best_entropy
            rationale["added_entropy"] = best_entropy
        else:
            rationale["entropy_rejected"] = (
                f"{best_entropy} was not eligible or collapsed (entropy {final_entropy:.3f})")
    cfg["description"] = (
        "Combined exploration selected by the pre-registered rule: "
        f"sticky_p={cfg['sticky_p']}, k={cfg['k']}, "
        f"entropy_coeff={cfg['entropy_coeff']}.")
    cfg["selection_rationale"] = rationale
    cfg["selection_rule"] = C.SELECTION_RULE
    return cfg


def classify(combined: dict) -> dict:
    seeds = combined.get("seeds", [])
    primary = [s for s in seeds if s.get("seed") == 0]
    primary = primary[0] if primary else (seeds[0] if seeds else None)
    if primary is None:
        return {"outcome_classes": ["E"], "note": "no seed results"}

    claims = primary["claims"]
    auto_recovery = float(claims["intact_recovery"])
    forced_recovery = float(primary.get("forced", {}).get("aggregate", {})
                            .get("recovery") or 0.0)
    zeroed_total = float(claims["zeroed_total"])
    intact_total = float(claims["intact_total"])
    substrate_used = bool(intact_total - zeroed_total > C.GAIN_EPS)

    classes = []
    if claims["claim1_recovery_discovery"] and claims["claim2_substrate_dependent"] \
            and claims["claim3_economic_advantage"]:
        classes.append("A")
    if claims["claim1_recovery_discovery"] and not claims["claim3_economic_advantage"]:
        classes.append("B")
    if forced_recovery > 0.0 and auto_recovery <= 0.0:
        classes.append("C")
    if not claims["claim1_recovery_discovery"] and substrate_used:
        classes.append("D")
    if not classes and not claims["claim1_recovery_discovery"]:
        classes.append("E")
    if not claims["claim2_substrate_dependent"] and claims["claim1_recovery_discovery"]:
        classes.append("substrate_independence_caveat")

    two = combined.get("two_agent", {})
    if two.get("partner_dependence_demonstrated"):
        classes.append("F")

    return {
        "outcome_classes": classes,
        "primary_seed": primary.get("seed"),
        "autonomous_recovery": auto_recovery,
        "forced_recovery": forced_recovery,
        "substrate_used": substrate_used,
        "note": (
            "A: profitable autonomous self-conditioning; B: recovery without "
            "economic advantage; C: forced-only; D: substrate-aware but no "
            "recovery; E: no meaningful improvement; F: partner-dependent "
            "exploitation (separate multi-agent finding)."),
    }


# --------------------------------------------------------------------------- report
def _fmt(value, digits=2):
    if value is None:
        return "n/a"
    try:
        return f"{float(value):.{digits}f}"
    except (TypeError, ValueError):
        return str(value)


def _table(headers, rows) -> list:
    lines = ["| " + " | ".join(headers) + " |",
             "|" + "|".join(["---"] * len(headers)) + "|"]
    for row in rows:
        lines.append("| " + " | ".join(str(x) for x in row) + " |")
    return lines


def write_report(summary: dict) -> str:
    s = summary
    stages = s["stages"]
    lines = []
    lines += ["# Phase 14G — Temporally Correlated Exploration and Autonomous UTD Discovery", ""]
    lines.append(f"Generated: {s['generated_utc']}")
    lines.append("")
    lines.append(
        "The production substrate, reward, observation, movement and collision "
        "logic are unchanged. Only the exploration/action-selection layer and "
        "the PPO entropy coefficient differ between arms. No dwell duration, "
        "harvest-then-rest schedule or deposit instruction is encoded in any "
        "learned policy.")
    lines.append("")
    lines.append(
        "Action selection uses one persistence clock. A configured horizon k "
        "is k environment steps in both training and forced evaluation: one "
        "policy or sticky draw, then that action is held, and the PPO "
        "transition is the whole segment. Sticky behaviour log-probability is "
        "the mixture b(a|s) = p 1[a = a_prev] + (1-p) pi(a|s), and the PPO "
        "ratio is pi_new(a|s) / b(a|s). When p=0 and k=1 the ratio is the "
        "Phase 14 ratio. An earlier execution applied k a second time inside "
        "the trainer and stored log pi for sticky repeats; that run is archived "
        "under invalidated_double_persistence/ and is not used for any claim.")
    lines.append("")

    # Headline
    classification = s.get("classification", {})
    classes = classification.get("outcome_classes", ["E"])
    lines += ["## Headline", ""]
    lines.append(f"**Outcome class(es): {', '.join(classes)}.**")
    lines.append("")
    lines.append(classification.get("note", ""))
    lines.append("")
    primary_seed = classification.get("primary_seed")
    if primary_seed is not None:
        lines.append(
            f"Primary seed {primary_seed}: autonomous deterministic recovery "
            f"{_fmt(classification.get('autonomous_recovery'))}, forced-exploration "
            f"recovery {_fmt(classification.get('forced_recovery'))}, substrate "
            f"information used: {classification.get('substrate_used')}.")
        lines.append("")

    # Integrity
    integrity = s.get("integrity", {})
    lines += ["## Production integrity", ""]
    lines.append(f"- Git HEAD: `{integrity.get('git_head', 'unknown')}`")
    lines.append(f"- Production files unchanged: {integrity.get('production_unchanged')}")
    lines.append(f"- Phase 14 artefacts unchanged: {integrity.get('phase14_unchanged')}")
    lines.append(f"- Phase 14F artefacts unchanged: {integrity.get('phase14f_unchanged')}")
    lines.append(f"- Protected-path working-tree state unchanged: "
                 f"{integrity.get('protected_status_unchanged')}")
    lines.append(f"- New Phase 14G directory was empty before the run: "
                 f"{integrity.get('directory_was_new')}")
    lines.append("")

    # A
    a = stages.get("baseline")
    if a:
        digest = arm_digest(a)
        rep = a.get("reproduction", {})
        lines += ["## 14G-A — Baseline reproduction", ""]
        lines.append(f"- Arm: original Phase 14 configuration, 40 updates, seed 0.")
        lines.append(f"- Phase 14 recorded returns matched: {rep.get('matched')}")
        lines.append(f"- Max absolute update-level return difference: "
                     f"{_fmt(rep.get('max_abs_difference'), 6)}")
        lines.append(f"- Training recovery events: {digest['training_recovery_events']}; "
                     f"final autonomous recovery: {_fmt(digest['autonomous_recovery'])}.")
        lines.append(f"- Final policy entropy {_fmt(digest['final_policy_entropy'], 3)}, "
                     f"mean p(REST) {_fmt(digest['final_mean_p_rest'], 3)}.")
        lines.append("")

    # Screening
    screening = stages.get("screening", {})
    if screening:
        lines += ["## 14G-B/C — Exploration screening", ""]
        rows = []
        for name in sorted(screening):
            d = arm_digest(screening[name])
            rows.append([
                name, d["updates"], d["training_recovery_events"],
                d["training_qualifying_rest_runs"], d["training_max_rest_run"],
                _fmt(d["final_policy_entropy"], 3), _fmt(d["final_mean_p_rest"], 3),
                _fmt(d["autonomous_recovery"]), _fmt(d["forced_recovery"]),
            ])
        lines += _table(
            ["arm", "updates", "recovery events", ">=76 runs", "max run",
             "entropy", "p(REST)", "auto recovery", "forced recovery"], rows)
        lines.append("")
        selection = stages.get("selection", {})
        rationale = selection.get("selection_rationale", {})
        lines.append(f"- Pre-registered rule: {C.SELECTION_RULE}")
        lines.append(f"- Best temporal arm: {rationale.get('best_temporal')}")
        lines.append(f"- Best entropy arm: {rationale.get('best_entropy')}")
        lines.append(f"- Combined configuration: sticky={selection.get('sticky_p')}, "
                     f"k={selection.get('k')}, entropy={selection.get('entropy_coeff')} "
                     f"(annealed to {selection.get('entropy_final')})")
        for key in ("added_persistence", "added_stickiness", "added_entropy",
                    "entropy_rejected", "fallback"):
            if key in rationale:
                lines.append(f"- {key}: {rationale[key]}")
        lines.append("")

    # D
    d = stages.get("combined")
    if d:
        lines += ["## 14G-D — Combined exploration", ""]
        hist = d["history"]
        rows = []
        for row in hist:
            if row["update"] in (1, 2, 4, 8, 12, 16, 20, 24, 28, 32, 36, 40) \
                    or row["update"] == hist[-1]["update"]:
                rows.append([
                    row["update"], _fmt(row["mean_return"]), _fmt(row["mean_recovery"]),
                    row["rest_steps"], row["max_rest_run"],
                    row["qualifying_rest_runs"], row["recovery_events"],
                    _fmt(row["mean_p_rest"], 3), _fmt(row["policy_entropy"], 3),
                    _fmt(row["approx_kl"], 4),
                ])
        lines += _table(
            ["update", "return", "recovery", "rest steps", "max run", ">=76 runs",
             "recovery events", "p(REST)", "entropy", "KL"], rows)
        lines.append("")

    # E
    e = stages.get("final")
    if e:
        lines += ["## 14G-E — Frozen-policy scientific evaluation", ""]
        rows = []
        for seed in e["seeds"]:
            c = seed["claims"]
            rows.append([
                seed["seed"], _fmt(c["intact_total"]), _fmt(c["intact_recovery"]),
                _fmt(c["zeroed_total"]), _fmt(c["zeroed_recovery"]),
                _fmt(c["local_total"]), _fmt(c["gain_over_local"]),
                c["claim1_recovery_discovery"], c["claim2_substrate_dependent"],
                c["claim3_economic_advantage"],
            ])
        lines += _table(
            ["seed", "intact total", "intact rec", "zeroed total", "zeroed rec",
             "local total", "gain vs local", "claim 1", "claim 2", "claim 3"], rows)
        lines.append("")
        primary = next((x for x in e["seeds"] if x["seed"] == 0), e["seeds"][0])
        lines.append(
            f"- Primary-seed maximum REST run: intact "
            f"{primary['intact']['max_rest_run']}, zeroed "
            f"{primary['zeroed']['max_rest_run']}, permuted "
            f"{primary['permuted']['max_rest_run']}, M-ablation "
            f"{primary['m_ablation']['max_rest_run']}.")
        lines.append(
            f"- Primary-seed recovery: intact {_fmt(primary['intact']['aggregate']['recovery'])}, "
            f"zeroed {_fmt(primary['zeroed']['aggregate']['recovery'])}, permuted "
            f"{_fmt(primary['permuted']['aggregate']['recovery'])}, M-ablation "
            f"{_fmt(primary['m_ablation']['aggregate']['recovery'])}.")
        lines.append(f"- Forced-exploration recovery (same checkpoint): "
                     f"{_fmt(primary['forced']['aggregate']['recovery'])}; autonomous "
                     f"recovery {_fmt(primary['claims']['intact_recovery'])}.")
        lines.append(f"- Matched action comparison intact vs zeroed: mean action "
                     f"agreement {_fmt(primary['matched_actions']['mean_action_agreement'], 3)}, "
                     f"recovery delta {_fmt(primary['matched_actions']['recovery_delta'])}.")
        lines.append("")
        stats = e.get("seed_statistics", {})
        if stats:
            lines.append(
                f"- Across {stats['n_seeds']} seeds: total mean "
                f"{_fmt(stats['total_mean'])} (sd {_fmt(stats['total_sd'])}), "
                f"recovery mean {_fmt(stats['recovery_mean'])} "
                f"(sd {_fmt(stats['recovery_sd'])}), local harvest "
                f"{_fmt(stats['local_total'])}.")
            lines.append(f"- Seeds with recovery: {stats['seeds_with_recovery']}/"
                         f"{stats['n_seeds']}; seeds beating local harvest: "
                         f"{stats['seeds_beating_local']}/{stats['n_seeds']}.")
            lines.append("")
        held = e.get("held_out", {})
        if held:
            lines += ["### Held-out layouts (primary seed)", ""]
            rows = []
            for geometry, block in held.items():
                rows.append([
                    geometry, _fmt(block["intact"]["aggregate"]["total"]),
                    _fmt(block["intact"]["aggregate"]["recovery"]),
                    _fmt(block["zeroed"]["aggregate"]["total"]),
                ])
            lines += _table(["geometry", "intact total", "intact recovery",
                             "zeroed total"], rows)
            lines.append("")
        if "low_resource" in e:
            lines.append(f"- Low-resource intact total: "
                         f"{_fmt(e['low_resource']['aggregate']['total'])}; "
                         f"shifted-start intact total: "
                         f"{_fmt(e['shifted_start']['aggregate']['total'])}.")
            lines.append("")
        cp = e.get("checkpoint_change", {})
        if cp:
            lines.append(f"- First-checkpoint to final intact total change: "
                         f"{_fmt(cp.get('total_delta'))}; recovery change "
                         f"{_fmt(cp.get('recovery_delta'))}.")
            lines.append("")

    two = stages.get("two_agent", {})
    if two:
        lines += ["## Two-agent experiment", ""]
        if two.get("skipped"):
            lines.append(f"Skipped: {two['skipped']}")
        else:
            ct = two["causal_test"]
            lines.append(f"- Each agent's recovery: "
                         f"{[_fmt(m['recovery']) for m in ct['free_metrics']]}")
            lines.append(f"- Action-matched partner gain: "
                         f"{_fmt(ct['agent1_partner_gain_action_matched'])}; "
                         f"free-running gain {_fmt(ct['agent1_partner_gain_free_running'])}")
            lines.append(f"- Partner dependence demonstrated: "
                         f"{ct['partner_dependence_demonstrated']}")
            lines.append(f"- Partner recovery split: {two.get('partner_split')}")
            lines.append(f"- Both agents beat matched local harvest: "
                         f"{two.get('both_beat_local')}")
            lines.append("- Independent self-exploitation is classified as "
                         "substrate exploitation, not cooperation.")
        lines.append("")

    # Comparison
    ref = s.get("reference", {})
    if ref:
        p14 = ref.get("phase14", {})
        p12 = ref.get("phase12d", {})
        fd = ref.get("phase14g", {})
        lines += ["## Comparison with Phase 14 and Phase 12D", ""]
        lines.append(
            f"- Phase 14 (same production substrate, original exploration): "
            f"UTD learned total {_fmt(p14.get('learned_total'))}, production "
            f"recovery {_fmt(p14.get('learned_recovery'))}, local-harvest "
            f"{_fmt(p14.get('local_total'))}, zeroed-substrate total "
            f"{_fmt(p14.get('zeroed_total'))}; self-conditioning demonstrated: "
            f"{p14.get('self_conditioning_demonstrated')}.")
        lines.append(
            f"- Phase 14G final configuration: mean intact total "
            f"{_fmt(fd.get('total_mean'))}, mean recovery "
            f"{_fmt(fd.get('recovery_mean'))}, matched local harvest "
            f"{_fmt(fd.get('local_total'))}, substrate information used: "
            f"{classification.get('substrate_used')}.")
        lines.append(
            f"- Phase 12D (controlled schedules, not learned): reciprocal swap "
            f"was both-positive in {p12.get('swap_both_positive')}/"
            f"{p12.get('swap_n')} primary rows with mean combined gain "
            f"{_fmt(p12.get('swap_mean_combined'))}; natural policies produced "
            f"partner-cell recovery in {p12.get('natural_partner_count')} "
            f"episodes and action-matched partner causality in "
            f"{p12.get('self_return_partner_causal_geometries')} geometries. "
            "Those schedules are prescribed and are not evidence of learned "
            "cooperation.")
        lines.append(
            "- Attribution: screening differences isolate the exploration "
            "wrapper; frozen k=1/sticky=0 evaluation isolates the learned "
            "policy; forced evaluation isolates externally repeated actions; "
            "substrate ablations isolate substrate-mediated reward; the local "
            "comparison isolates economic advantage.")
        lines.append("")

    # Required answers
    lines += ["## Required questions", ""]
    answers = s.get("answers", {})
    for question, answer in answers.items():
        lines.append(f"**{question}** {answer}")
        lines.append("")

    # Classification detail
    lines += ["## Scientific classification", ""]
    lines.append(f"- Phase 14G classes: {', '.join(classes)}")
    lines.append(f"- Claim 1 (recovery discovery): "
                 f"{classification.get('autonomous_recovery', 0.0) > 0}")
    lines.append(f"- Forced-only check: forced recovery "
                 f"{_fmt(classification.get('forced_recovery'))}, autonomous "
                 f"{_fmt(classification.get('autonomous_recovery'))}.")
    lines.append("- A policy that rests without paid recovery is not counted as "
                 "having discovered self-conditioning.")
    lines.append("")

    lines += ["## Limitations", "",
              "- The screening budget is 16 updates; the combined arm uses 40. "
              "Screening can miss late-emerging behaviour.",
              "- Sticky-action PPO uses the mixture behaviour probability as the "
              "ratio denominator. Repeated actions therefore receive credit "
              "only in proportion to pi(a|s)/b(a|s), which is small when the "
              "wrapper, not the policy, produced the action.",
              "- K-step arms optimise a decision-epoch MDP. The frozen policy "
              "is evaluated at k=1. Recovery that exists only while an external "
              "hold is applied is classified as forced exploration.",
              "- Only three seeds were run for the final configuration. This is "
              "enough to show variance, not enough for tight confidence intervals.",
              "- The production observation is one-cell radius; leave-and-return "
              "strategies beyond local dwell remain weakly observable.", ""]

    lines += ["## Prohibitions honoured", ""]
    for item in C.PROHIBITIONS:
        lines.append(f"- {item}")
    lines.append("")
    lines.append("No claim of global UTD superiority is made. No recovery produced "
                 "by forced action repetition is described as autonomous discovery.")

    text = "\n".join(lines) + "\n"
    path = os.path.join(C._HERE, "PHASE14G_REPORT.md")
    with open(path, "w") as fh:
        fh.write(text)
    return path
