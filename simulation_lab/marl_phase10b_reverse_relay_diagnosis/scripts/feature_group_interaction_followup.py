#!/usr/bin/env python3
"""Discovery-selected interaction and held-out validation for Phase 10B groups."""
import datetime, hashlib, itertools, json
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[3]
DIR = ROOT / "simulation_lab/marl_phase10b_reverse_relay_diagnosis/feature_group_interference"
RAW = DIR / "phase10b_feature_group_interference_raw.json"
DATA = json.loads(RAW.read_text())
P10 = ROOT / "simulation_lab/marl_phase10_reciprocal_substrate"
CK = P10 / "checkpoints/phase10_seed101001_20270101T184835Z/phase10_shared_seed101001_episode001664.model.json"
DOC = json.loads(CK.read_text())
O, S = np.asarray(DOC["input_offset"]), np.asarray(DOC["input_scale"])
W1, b1, W2, b2 = (np.asarray(DOC[k], dtype=np.float64) for k in ("W1", "b1", "W2", "b2"))
GROUPS = DATA["group_map"]

def matrix(records):
    return np.asarray([r["observation"] for r in records], dtype=np.float64), np.asarray([r["private_bits_evaluator_only"][1] for r in records], dtype=np.int64)

def run(obs, bits, indices=None, donor=None):
    x = (obs - O) * S
    if indices:
        if donor is None: x[:, indices] = 0.0
        else: x[:, indices] = x[np.asarray(donor), :][:, indices]
    z = x @ W1.T + b1; h = np.tanh(z); logits = h @ W2.T + b2
    shifted = logits - logits.max(axis=1, keepdims=True); p = np.exp(np.clip(shifted, -60, 60)); p /= p.sum(axis=1, keepdims=True)
    act = p.argmax(axis=1); right = np.where(bits == 1, 1, 2); wrong = np.where(bits == 1, 2, 1)
    return {"accuracy_by_cue": {str(b): float(np.mean(act[bits == b] == (1 if b else 2))) for b in (0, 1)},
      "actions_by_cue": {str(b): {str(a): int(np.sum(act[bits == b] == a)) for a in range(7)} for b in (0, 1)},
      "mean_correct_probability_by_cue": {str(b): float(np.mean(p[bits == b, 1 if b else 2])) for b in (0, 1)},
      "mean_incorrect_probability_by_cue": {str(b): float(np.mean(p[bits == b, 2 if b else 1])) for b in (0, 1)},
      "correct_minus_incorrect_logit_margin_by_cue": {str(b): float(np.mean((logits[np.arange(len(bits)), right]-logits[np.arange(len(bits)), wrong])[bits == b])) for b in (0, 1)},
      "mean_probabilities_by_cue": {str(b): p[bits == b].mean(axis=0).tolist() for b in (0, 1)},
      "hidden_tanh_abs_ge_0_99_fraction": float(np.mean(np.abs(h) >= .99)),
      "hidden_preactivation_absolute_max": float(np.max(np.abs(z))),
      "probabilities": p, "logits": logits}

discovery, dbits = matrix(DATA["raw_observations"]["diagnostic"])
held, hbits = matrix(DATA["raw_observations"]["heldout_b_send"])
base_groups = ["legacy_published_activation", "utd_published_activation", "ledger_other_contribution_total", "ledger_target_magnitude"]
combo_results = []
for n in range(1, len(base_groups) + 1):
    for names in itertools.combinations(base_groups, n):
        idx = sorted({i for name in names for i in GROUPS[name]["indices"]})
        res = run(discovery, dbits, idx)
        combo_results.append({"groups": list(names), "indices": idx, "diagnostic": {k:v for k,v in res.items() if k not in ("probabilities", "logits")}})
# Pick only with discovery data: maximize high-cue correct count, then choose the
# smallest group set; require no more than 2/32 low-cue errors.
eligible = [r for r in combo_results if r["diagnostic"]["accuracy_by_cue"]["0"] >= 30/32]
winner = sorted(eligible, key=lambda r: (-r["diagnostic"]["accuracy_by_cue"]["1"], len(r["groups"]), r["groups"]))[0] if eligible else None
if winner:
    idx = winner["indices"]
    candidate = run(held, hbits, idx)
    baseline = run(held, hbits)
    # Empirical same-cue donor, nearest over ordinary dimensions excluding cue.
    feat = held[:, :18].copy(); feat[:, 14] = 0.0
    donors=[]
    for i in range(len(held)):
        q=np.where(hbits==hbits[i])[0];q=q[q!=i]
        donors.append(int(q[np.argmin(np.sum((feat[q]-feat[i])**2,axis=1))]))
    donorres=run(held,hbits,idx,donors)
    # Compare message sensitivity on paired Java stage-2 observations under the
    # selected candidate and its same-cue empirical donor replacement.
    nr,_=matrix(DATA["raw_observations"]["heldout_a_to_b_pair_north"])
    sr,_=matrix(DATA["raw_observations"]["heldout_a_to_b_pair_south"])
    def pair_metrics(donor_mode=False):
        def p_of(x):
            xx=(x-O)*S
            if donor_mode:
                # Within each branch, substitute values from the same-index episode
                # donor determined from its stage-2 ordinary context.
                return None
            xx[:,idx]=0.0
            z=xx@W1.T+b1;h=np.tanh(z);lo=z if False else h@W2.T+b2
            e=np.exp(np.clip(lo-lo.max(axis=1,keepdims=True),-60,60));return e/e.sum(axis=1,keepdims=True)
        pn,ps=p_of(nr),p_of(sr)
        an,as_=pn.argmax(axis=1),ps.argmax(axis=1)
        return {"north_correct_rate":float(np.mean(an==1)),"south_correct_rate":float(np.mean(as_==2)),
          "paired_receiver_action_changed":int(np.sum(an!=as_)),
          "mean_max_action_probability_delta":float(np.mean(np.max(np.abs(pn-ps),axis=1))),
          "mean_abs_approach_probability_delta":float(np.mean(np.abs(pn[:,1]-ps[:,1]))),
          "mean_abs_retreat_probability_delta":float(np.mean(np.abs(pn[:,2]-ps[:,2])))}
    msg=pair_metrics()
    heldout_validation={"baseline":{k:v for k,v in baseline.items() if k not in ("probabilities","logits")},
      "selected_combo_zero":{k:v for k,v in candidate.items() if k not in ("probabilities","logits")},
      "selected_combo_empirical_same_cue_donor":{k:v for k,v in donorres.items() if k not in ("probabilities","logits")},
      "donor_indices":donors,"donor_same_private_cue":True,
      "donor_mean_nearest_ordinary_squared_distance":float(np.mean([np.sum((feat[i]-feat[j])**2) for i,j in enumerate(donors)])),
      "message_sensitivity_with_selected_combo_zero":msg}
else:
    heldout_validation={"status":"no diagnostic combination met low-cue constraint"}

out={"experiment_id":"phase10b_feature_group_interactions_20270102",
  "created_utc":datetime.datetime.now(datetime.timezone.utc).isoformat(),
  "raw_feature_group_record":str(RAW.relative_to(ROOT)),"raw_feature_group_sha256":hashlib.sha256(RAW.read_bytes()).hexdigest(),
  "checkpoint_path":str(CK.relative_to(ROOT)),"checkpoint_sha256":hashlib.sha256(CK.read_bytes()).hexdigest(),
  "interaction_groups_preselected_from_individual_diagnostic_effects":base_groups,
  "interaction_matrix_scope":"all 15 nonempty combinations of four discovery-supported feature groups; no held-out scores used for selection",
  "diagnostic_combinations":combo_results,"selected_on_diagnostic_only":winner,
  "heldout_validation":heldout_validation,
  "interpretation_limit":"Diagnostic feature ablation only; not a production feature transformation or recovered policy."}
path=DIR/"phase10b_feature_group_interactions.json";path.write_text(json.dumps(out,indent=2)+"\n")
print(json.dumps({"path":str(path.relative_to(ROOT)),"selected":None if winner is None else winner["groups"],
 "diagnostic_accuracy":None if winner is None else winner["diagnostic"]["accuracy_by_cue"],"heldout":heldout_validation},indent=2))
