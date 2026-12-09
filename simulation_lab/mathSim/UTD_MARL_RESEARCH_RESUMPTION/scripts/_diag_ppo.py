import os, sys, numpy as np, torch
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from faithful_marl_env import FaithfulMARLEnv, N_ACTIONS
import run_phase4_learned_stigmergy as P

env = FaithfulMARLEnv(grid_size=(4,4), n_agents=2, max_steps=500, obs_mode="full", seed=1)
agents = [P.make_ppo(env.obs_dim, seed=1*101+i) for i in range(2)]

for ep in range(150):
    obs = env.reset()
    bufs = [__import__("ppo_architecture").RolloutBuffer(env.obs_dim, N_ACTIONS, 500, gamma=P.GAMMA, lam=P.LAM, estimator="gae") for _ in range(2)]
    tot=[0.0,0.0]; actcount=[np.zeros(N_ACTIONS), np.zeros(N_ACTIONS)]
    for t in range(500):
        actions,lps,vals=[],[],[]
        for i in range(2):
            a,lp=agents[i].select_action(obs[i])
            with torch.no_grad(): v=agents[i].critic(torch.tensor(obs[i],dtype=torch.float32)).item()
            actions.append(a);lps.append(lp);vals.append(v);actcount[i][a]+=1
        nobs,rews,dones,_=env.step(actions)
        for i in range(2):
            bufs[i].add(obs[i],actions[i],lps[i],rews[i],vals[i],done=False,truncated=bool(dones[i])); tot[i]+=rews[i]
        obs=nobs
        if dones[0]: break
    for i in range(2): agents[i].update(bufs[i],epochs=4,mini_batch_size=128)
    if ep % 10 == 0 or ep == 149:
        print(f"ep {ep:3d}  sampled_ret={np.mean(tot):8.2f}  entropy={float(torch.mean(torch.distributions.Categorical(logits=agents[0].actor(obs[0])).entropy())):.3f}  "
              f"act0={actcount[0].astype(int).tolist()}")

# greedy eval
recs,ret = P.evaluate(agents, "full", 2, seed=1, episodes=3)
print("GREEDY eval return:", round(ret,2))
# sampled eval
recs2,ret2 = P.evaluate(agents, "full", 2, seed=1, episodes=3, deterministic=False)
print("SAMPLED eval return:", round(ret2,2))
