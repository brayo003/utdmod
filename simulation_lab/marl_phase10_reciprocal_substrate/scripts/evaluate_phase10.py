#!/usr/bin/env python3
"""Frozen-policy Phase 10 paired ablation, latency, layout and counterfactual evaluation."""
from __future__ import annotations
import argparse,json,subprocess,time,hashlib,datetime
from pathlib import Path
import numpy as np
from phase10_core import *

def infer(doc,obs):
    m={k:np.asarray(doc[k],dtype=np.float64) for k in ("W1","b1","W2","b2","Wv","bv")}
    z,v=forward(m,np.asarray(obs,dtype=np.float64),np.asarray(doc["input_offset"]),np.asarray(doc["input_scale"]))
    p=softmax(z);return int(np.argmax(p)),p.tolist(),float(v)

def run_batch(bridge,doc,condition,seeds,layout,delay_ticks=0,forced=None):
    resets=bridge.reset(condition,seeds,layout,delay_ticks); n=len(resets)
    obs=np.asarray([r["observation"] for r in resets],dtype=np.float64)
    rows_out=[{"episode_id":r["episode_id"],"seed":r["seed"],"layout":layout,"condition":condition,
        "evaluator_bits":[r["evaluator_bit_a"],r["evaluator_bit_b"]],
        "agent_a_uuid":r["agent_a_uuid"],"agent_b_uuid":r["agent_b_uuid"],"stages":[]} for r in resets]
    for stage in range(6):
        actions=[];probs=[]
        for i in range(n):
            action,p,_=infer(doc,obs[i]);
            if forced and stage in forced and forced[stage] is not None:action=int(forced[stage][i] if isinstance(forced[stage],list) else forced[stage])
            actions.append(action);probs.append(p)
        results=bridge.step(actions,delay_ticks)
        for i,r in enumerate(results):
            rows_out[i]["stages"].append({"stage_id":stage,"stage_name":STAGE_NAMES[stage],
                "decision_id":f"{r['episode_id']}-decision-{stage}",
                "headless_transition_id":f"{r['episode_id']}-transition-{stage}",
                "raw_probabilities":probs[i],"selected_action":actions[i],"reward":r["reward"],
                "arrival":r["arrival"],"contribution_accepted":r["contribution_accepted"],
                "contribution_published":r.get("published_contribution_present",False),
                "contribution_id":r["contribution_id"],"published_epoch":r["published_epoch"],
                "observation_epoch":r["observation_epoch"],
                "actual_publication_delay_ticks":r.get("actual_publication_delay_ticks"),
                "contributor_uuid":r.get("contributor_uuid"),"origin_chunk":r.get("origin_chunk"),
                "contribution_category":r.get("contribution_category"),
                "contribution_magnitude":r.get("contribution_magnitude"),
                "contribution_created_tick":r.get("contribution_created_tick"),
                "contribution_expiry_tick":r.get("contribution_expiry_tick"),
                "observed_contribution_ids":r["observed_contribution_ids"]})
            if stage==5:
                rows_out[i].update({"a_to_b_correct":r["a_to_b_correct"],"b_to_a_correct":r["b_to_a_correct"],
                    "episode_success":r["episode_success"],"stage_outcomes":r.get("stage_outcomes",[])})
            if stage==2:rows_out[i]["receiver_b_observation"]=obs[i].tolist()
            if stage==5:rows_out[i]["receiver_a_observation"]=obs[i].tolist()
        if stage<5:obs=np.asarray([r["next_observation"] for r in results],dtype=np.float64)
    return rows_out

def metrics(rows):
    n=max(1,len(rows))
    def cue_correct(r, role, stage):
        return r["stages"][stage]["selected_action"] == (1 if r["evaluator_bits"][role] else 2)
    return {"n":len(rows),"a_private_cue":sum(cue_correct(r,0,0) for r in rows)/n,
      "b_private_cue":sum(cue_correct(r,1,4) for r in rows)/n,
      "a_return":sum(bool(r["stages"][1]["arrival"]) for r in rows)/n,
      "b_return":sum(bool(r["stages"][3]["arrival"]) for r in rows)/n,
      "a_to_b":sum(bool(r["a_to_b_correct"]) for r in rows)/n,
      "b_to_a":sum(bool(r["b_to_a_correct"]) for r in rows)/n,
      "complete_episode":sum(bool(r["episode_success"]) for r in rows)/n,
      "a_to_b_n":sum(bool(r["a_to_b_correct"]) for r in rows),
      "b_to_a_n":sum(bool(r["b_to_a_correct"]) for r in rows),
      "complete_n":sum(bool(r["episode_success"]) for r in rows)}

def main():
    ap=argparse.ArgumentParser();ap.add_argument("--model",type=Path,default=PHASE_ROOT/"checkpoints"/"phase10_shared_latest.model.json")
    ap.add_argument("--seeds",type=int,default=128);ap.add_argument("--seed-start",type=int,default=20270000)
    ap.add_argument("--primary-only",action="store_true");args=ap.parse_args()
    doc=json.loads(args.model.read_text());model_hash=sha256_file(args.model)
    run_id="phase10_eval_"+time.strftime("%Y%m%dT%H%M%SZ",time.gmtime())
    started_utc=datetime.datetime.now(datetime.timezone.utc).isoformat()
    conditions=["FULL","ORDINARY_ONLY","SUBSTRATE_ONLY","LEDGER_ONLY","SUBSTRATE_DISABLED",
        "SPATIALLY_SCRAMBLED","SPATIAL_REVERSAL","FROZEN_SUBSTRATE","EXPIRY_DECAY","PROPAGATION_ON"]
    root=PHASE_ROOT/"eval";raw=root/"primary"/f"{run_id}_episodes.jsonl";summary=root/"primary"/f"{run_id}_summary.json"
    raw.parent.mkdir(parents=True,exist_ok=True);(root/"ablations").mkdir(exist_ok=True)
    n=args.seeds;seeds=list(range(args.seed_start,args.seed_start+n));bridge=Bridge(classpath())
    config={"experiment_id":run_id,"model_path":str(args.model),"model_sha256":model_hash,
        "evaluation_seed_start":args.seed_start,"evaluation_seed_count":n,"conditions":conditions,
        "layouts":LAYOUTS,"latency_requested_ticks":[0,1,2,4,8,16,24],
        "counterfactual_conditions":["FULL","SUBSTRATE_ONLY","SUBSTRATE_DISABLED","SPATIALLY_SCRAMBLED"],
        "headless_motion":"discrete Java transition simulator; not physical Minecraft"}
    config_path=root/"configs"/f"{run_id}_evaluation_config.json"
    config_path.parent.mkdir(parents=True,exist_ok=True);config_path.write_text(json.dumps(config,indent=2)+"\n")
    config_hash=sha256_file(config_path)
    git_head=subprocess.run(["git","rev-parse","HEAD"],capture_output=True,text=True,check=True).stdout.strip()
    git_status=subprocess.run(["git","status","--short","--branch"],capture_output=True,text=True,check=True).stdout
    jar_files=sorted((ROOT/"build"/"libs").glob("*.jar"))
    results={};start=time.time()
    try:
        for condition in conditions:
            rows=run_batch(bridge,doc,condition,seeds,"standard")
            results[condition]=metrics(rows)
            with raw.open("a") as f:
                for row in rows:f.write(json.dumps(row,separators=(",",":"))+"\n")
        generalisation={}
        for layout in LAYOUTS:
            rows=run_batch(bridge,doc,"FULL",seeds,layout);generalisation[layout]=metrics(rows)
            with raw.open("a") as f:
                for row in rows:f.write(json.dumps(row,separators=(",",":"))+"\n")
        latency={}
        for delay in (0,1,2,4,8,16,24):
            rows=run_batch(bridge,doc,"FULL",seeds[:min(n,64)],"standard",delay)
            successful_events=[x["actual_publication_delay_ticks"] for row in rows
                for x in (row["stages"][0],row["stages"][4])
                if x["actual_publication_delay_ticks"] is not None]
            latency[str(delay)]={**metrics(rows),"requested_delay_ticks":delay,
                "measured_publication_delay_ticks":successful_events}
        counterfactual={}
        for condition in ("FULL","SUBSTRATE_ONLY","SUBSTRATE_DISABLED","SPATIALLY_SCRAMBLED"):
            left=run_batch(bridge,doc,condition,seeds[:min(n,64)],"standard",0,{0:1})
            right=run_batch(bridge,doc,condition,seeds[:min(n,64)],"standard",0,{0:2})
            obs_equal=[np.array_equal(np.asarray(x["receiver_b_observation"][:18]),
                np.asarray(y["receiver_b_observation"][:18])) for x,y in zip(left,right)]
            delta=[float(np.max(np.abs(np.asarray(x["stages"][2]["raw_probabilities"])-
                np.asarray(y["stages"][2]["raw_probabilities"])))) for x,y in zip(left,right)]
            action_change=[x["stages"][2]["selected_action"]!=y["stages"][2]["selected_action"]
                for x,y in zip(left,right)]
            counterfactual[condition]={"direction":"A_to_B","ordinary_equal_all":all(obs_equal),
                "probability_change_rate":sum(d>1e-8 for d in delta)/max(1,len(delta)),
                "meaningful_probability_change_rate":sum(d>0.01 for d in delta)/max(1,len(delta)),
                "selected_action_change_rate":sum(action_change)/max(1,len(action_change)),
                "mean_max_probability_delta":float(np.mean(delta)),"paired_n":len(delta)}
            with raw.open("a") as f:
                for row in left+right:row["counterfactual_condition"]=condition;f.write(json.dumps(row,separators=(",",":"))+"\n")
            # B->A: use same initial A cue and A->B path, force only B's physical branch at stage 4.
            west=run_batch(bridge,doc,condition,seeds[:min(n,64)],"standard",0,{4:2})
            east=run_batch(bridge,doc,condition,seeds[:min(n,64)],"standard",0,{4:1})
            oeq=[np.array_equal(np.asarray(x["receiver_a_observation"][:18]),np.asarray(y["receiver_a_observation"][:18]))
                for x,y in zip(west,east)]
            dd=[float(np.max(np.abs(np.asarray(x["stages"][5]["raw_probabilities"])-
                np.asarray(y["stages"][5]["raw_probabilities"])))) for x,y in zip(west,east)]
            action_change=[x["stages"][5]["selected_action"]!=y["stages"][5]["selected_action"]
                for x,y in zip(west,east)]
            counterfactual[condition+"_B_to_A"]={"direction":"B_to_A","ordinary_equal_all":all(oeq),
                "probability_change_rate":sum(d>1e-8 for d in dd)/max(1,len(dd)),
                "meaningful_probability_change_rate":sum(d>0.01 for d in dd)/max(1,len(dd)),
                "selected_action_change_rate":sum(action_change)/max(1,len(action_change)),
                "mean_max_probability_delta":float(np.mean(dd)),"paired_n":len(dd)}
            with raw.open("a") as f:
                for row in west+east:f.write(json.dumps(row,separators=(",",":"))+"\n")
        report={"experiment_id":run_id,"evidence_class":"headless_java_substrate_simulation",
            "git_head":git_head,"working_tree_status":git_status,
            "model_path":str(args.model),"model_sha256":model_hash,"evaluation_seeds":seeds,
            "config_path":str(config_path),"config_sha256":config_hash,
            "jar_artifacts":[{"path":str(p),"sha256":sha256_file(p)} for p in jar_files],
            "analysis_script_sha256":sha256_file(Path(__file__)),"started_utc":started_utc,
            "ended_utc":datetime.datetime.now(datetime.timezone.utc).isoformat(),
            "results":results,"generalisation":generalisation,"latency_requested_ticks":latency,
            "counterfactuals":counterfactual,"raw_episodes":str(raw),"elapsed_seconds":time.time()-start,
            "headless_motion":"discrete transitions; not physical Minecraft execution"}
        summary.write_text(json.dumps(report,indent=2)+"\n")
        manifest={"experiment_id":run_id,"git_head":git_head,"working_tree_status":git_status,
            "config_path":str(config_path),"config_sha256":config_hash,"model_path":str(args.model),
            "model_sha256":model_hash,"raw_episode_path":str(raw),"raw_episode_sha256":sha256_file(raw),
            "summary_path":str(summary),"summary_sha256":sha256_file(summary),
            "analysis_script_path":str(Path(__file__)),"analysis_script_sha256":sha256_file(Path(__file__)),
            "jar_artifacts":[{"path":str(p),"sha256":sha256_file(p)} for p in jar_files],
            "started_utc":started_utc,"ended_utc":datetime.datetime.now(datetime.timezone.utc).isoformat()}
        (root/"primary"/f"{run_id}_manifest.json").write_text(json.dumps(manifest,indent=2)+"\n")
        print(json.dumps(report,indent=2))
    except BaseException as exc:
        failure=root/"primary"/f"{run_id}_failure.json"
        failure.write_text(json.dumps({"experiment_id":run_id,"error":repr(exc),
            "model_sha256":model_hash,"raw_partial":str(raw)},indent=2)+"\n")
        raise
    finally:bridge.close()

if __name__=="__main__":main()
