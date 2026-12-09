import os, sys, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from faithful_marl_env import FaithfulMARLEnv
import run_phase4_learned_stigmergy as P

# env smoke
env = FaithfulMARLEnv(seed=0, obs_mode="full")
obs = env.reset()
print("obs_dim", len(obs[0]), "n_agents", env.n_agents)
for t in range(20):
    acts = [int(np.random.randint(6)) for _ in range(env.n_agents)]
    obs, rews, dones, _ = env.step(acts)
print("env step ok; sample rews", [round(r,4) for r in rews])
print("sample M values", [round(env.local_memory(i),5) for i in range(env.n_agents)])

# PPO smoke: 2 episodes
ag = P.train("full", 2, episodes=2, seed=1, max_steps=60)
recs, ret = P.evaluate(ag, "full", 2, seed=1, episodes=1)
print("PPO train+eval ok; return", round(ret,3), "recs", len(recs))
tv, thr, dph = P.m_sensitivity(recs)
print("m_sensitivity", round(tv,3), "thr", round(thr,5), "dph", round(dph,3))
print("SMOKE OK")
