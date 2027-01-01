#!/usr/bin/env python3
"""Train a shared Phase 10 policy on all six stages using Java-authoritative transitions."""
from __future__ import annotations
import argparse, json, math, sys, time
from pathlib import Path
import numpy as np
from phase10_core import *

P9SCRIPTS = ROOT/"simulation_lab"/"marl_phase9_emergent_substrate"/"scripts"
sys.path.insert(0,str(P9SCRIPTS))
from train_phase9 import init_adam, ppo_update
from phase9_core import sample_actions

def collect_normalizer(bridge:Bridge, seed_start:int, rng:np.random.RandomState):
    samples=[]
    for layout_i,layout in enumerate(LAYOUTS):
        seeds=list(range(seed_start+layout_i*48,seed_start+(layout_i+1)*48))
        reset=bridge.reset("FULL",seeds,layout)
        obs=np.asarray([r["observation"] for r in reset],dtype=np.float64); samples.append(obs)
        for _ in range(6):
            actions=rng.randint(0,7,size=len(reset))
            rows=bridge.step(actions.tolist())
            if _<5: samples.append(np.asarray([r["next_observation"] for r in rows],dtype=np.float64))
    all_obs=np.concatenate(samples,axis=0)
    offset=np.mean(all_obs,axis=0); std=np.std(all_obs,axis=0)
    scale=np.ones_like(std);np.divide(1.0,std,out=scale,where=std>1e-6)
    return offset,scale

def main():
    ap=argparse.ArgumentParser();ap.add_argument("--config",type=Path,default=PHASE_ROOT/"configs"/"phase10_training_config.json")
    ap.add_argument("--episodes",type=int);ap.add_argument("--seed",type=int);ap.add_argument("--pilot",action="store_true")
    args=ap.parse_args();cfg=json.loads(args.config.read_text())
    if args.episodes is not None:cfg["episodes"]=args.episodes
    if args.seed is not None:cfg["training_seed"]=args.seed
    if args.pilot:cfg["episodes"]=min(int(cfg["episodes"]),256)
    root=PHASE_ROOT;train=root/"training";episodes_dir=train/"episodes";metrics_dir=train/"metrics"
    checkpoints=root/"checkpoints";failed=root/"training"/"failed_runs"
    for p in (episodes_dir,metrics_dir,checkpoints,failed):p.mkdir(parents=True,exist_ok=True)
    run_id=f"phase10_seed{cfg['training_seed']}_{time.strftime('%Y%m%dT%H%M%SZ',time.gmtime())}"
    run_dir=train/"runs"/run_id;run_dir.mkdir(parents=True,exist_ok=False)
    checkpoint_dir=checkpoints/run_id;checkpoint_dir.mkdir(parents=True,exist_ok=False)
    (run_dir/"effective_config.json").write_text(json.dumps(cfg,indent=2)+"\n")
    cfg_hash=sha256_file(run_dir/"effective_config.json")
    rng=np.random.RandomState(int(cfg["training_seed"]))
    bridge=Bridge(classpath());metrics=(metrics_dir/f"{run_id}.jsonl").open("w")
    raw=(episodes_dir/f"{run_id}.jsonl").open("w")
    start=time.time();done=0
    try:
        offset,scale=collect_normalizer(bridge,int(cfg["train_seed_start"])-10000,rng)
        model=init_model(int(cfg["hidden_size"]),int(cfg["training_seed"]));adam=init_adam(model);grad_step=0
        while done<int(cfg["episodes"]):
            n=min(int(cfg["episodes_per_update"]),int(cfg["episodes"])-done)
            update=done//int(cfg["episodes_per_update"]);layout=cfg["layout_cycle"][update%len(cfg["layout_cycle"])]
            seeds=list(range(int(cfg["train_seed_start"])+done,int(cfg["train_seed_start"])+done+n))
            reset=bridge.reset("FULL",seeds,layout)
            obs=np.asarray([x["observation"] for x in reset],dtype=np.float64)
            episode_rows=[{"episode_id":r["episode_id"],"seed":r["seed"],"layout":layout,
                "agent_a_uuid":r["agent_a_uuid"],"agent_b_uuid":r["agent_b_uuid"],
                "private_bits_evaluator_only":[r["evaluator_bit_a"],r["evaluator_bit_b"]],"stages":[]} for r in reset]
            obs_buf=[];act_buf=[];logp_buf=[];val_buf=[];reward_buf=[[] for _ in range(n)]
            for stage in range(6):
                logits,values=forward(model,obs,offset,scale);probs=softmax(logits)
                acts=sample_actions(probs,rng); chosen=np.log(np.clip(probs[np.arange(n),acts],1e-12,1.0))
                rows=bridge.step(acts.tolist())
                obs_buf.append(obs);act_buf.append(acts);logp_buf.append(chosen);val_buf.append(values)
                for i,row in enumerate(rows):
                    reward_buf[i].append(float(row["reward"]))
                    episode_rows[i]["stages"].append({"stage_id":stage,"stage_name":STAGE_NAMES[stage],
                        "observation_features":obs[i].tolist(),
                        "action_id":int(acts[i]),"action_probabilities":probs[i].tolist(),"value":float(values[i]),
                        "reward":float(row["reward"]),"arrival":row["arrival"],
                        "contribution_accepted":row["contribution_accepted"],
                        "contribution_id":row["contribution_id"],"published_epoch":row["published_epoch"],
                        "observation_epoch":row["observation_epoch"],
                        "observed_contribution_ids":row["observed_contribution_ids"]})
                    if stage==5:
                        episode_rows[i]["episode_success"]=row["episode_success"]
                        episode_rows[i]["a_to_b_correct"]=row["a_to_b_correct"]
                        episode_rows[i]["b_to_a_correct"]=row["b_to_a_correct"]
                if stage<5:obs=np.asarray([r["next_observation"] for r in rows],dtype=np.float64)
            returns=np.zeros((n,6),dtype=np.float64)
            for i in range(n):
                acc=0.0
                for j in range(5,-1,-1):acc=reward_buf[i][j]+float(cfg["gamma"])*acc;returns[i,j]=acc
            # obs/actions are staged stage-major; transpose return targets to the same order.
            flat_rewards=returns.T.reshape(-1)
            stat=ppo_update(model,adam,grad_step,offset,scale,np.concatenate(obs_buf),np.concatenate(act_buf),
                np.concatenate(logp_buf),np.concatenate(val_buf),flat_rewards,cfg,rng)
            grad_step+=int(stat["grad_steps"]);done+=n
            accuracy_a=float(np.mean([r["a_to_b_correct"] for r in episode_rows]))
            accuracy_b=float(np.mean([r["b_to_a_correct"] for r in episode_rows]))
            full=float(np.mean([r["episode_success"] for r in episode_rows]))
            metrics.write(json.dumps({"update":update,"episodes_total":done,"layout":layout,
                "a_to_b":accuracy_a,"b_to_a":accuracy_b,"complete_episode":full,
                "mean_return":float(np.mean(flat_rewards)),"elapsed_seconds":time.time()-start})+"\n");metrics.flush()
            for row in episode_rows:raw.write(json.dumps(row,separators=(",",":"))+"\n")
            raw.flush()
            if update%int(cfg["save_every_updates"])==0 or done>=int(cfg["episodes"]):
                doc=model_doc(model,offset,scale,int(cfg["hidden_size"]),int(cfg["training_seed"]),
                    {"episodes_done":done,"train_config_sha256":cfg_hash,"train_run_id":run_id,
                     "layouts":cfg["layout_cycle"],"seed_start":cfg["train_seed_start"]})
                ck=checkpoint_dir/f"phase10_shared_seed{cfg['training_seed']}_episode{done:06d}.model.json"
                export_doc(ck,doc);export_doc(checkpoint_dir/"phase10_shared_latest.model.json",doc)
            if update%10==0 or done>=int(cfg["episodes"]):
                print(f"update={update} episodes={done} AtoB={accuracy_a:.3f} BtoA={accuracy_b:.3f} full={full:.3f}",flush=True)
        summary={"run_id":run_id,"episodes":done,"training_seed":cfg["training_seed"],"elapsed_seconds":time.time()-start,
            "config_sha256":cfg_hash,"metrics":str(metrics.name),"episodes_file":str(raw.name),
            "checkpoint_path":str(checkpoint_dir/"phase10_shared_latest.model.json"),
            "checkpoint_sha256":sha256_file(checkpoint_dir/"phase10_shared_latest.model.json")}
        (run_dir/"summary.json").write_text(json.dumps(summary,indent=2)+"\n")
    except BaseException as exc:
        (failed/f"{run_id}.failure.json").write_text(json.dumps({"run_id":run_id,"error":repr(exc),"episodes_completed":done},indent=2)+"\n")
        raise
    finally:metrics.close();raw.close();bridge.close()

if __name__=="__main__":main()
