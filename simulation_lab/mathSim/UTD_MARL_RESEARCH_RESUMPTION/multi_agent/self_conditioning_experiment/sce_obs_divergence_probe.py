"""
sce_obs_divergence_probe.py  (PHASE 6 diagnostic)
=================================================
Reconcile: the S1 report found the RECEIVER OBSERVATION stream differs between BASELINE and
the other three conditions (2.18e-04), yet a field/resource/position bisection of the shared
grid found NO divergence.  This probe captures BOTH in one process for config C1 with the real
scripts, and if the observation streams differ, prints the exact step / obs index and the
receiver-cell substrate fields at that step.

Evidence-gathering only.
"""
from __future__ import annotations

import numpy as np

import sce_common as S
import sce_env as E
from faithful_marl_env import HARVEST, REST
from oracle_v2_common import DwellThenRestSender

CFG = {c["id"]: c for c in S.CONFIGURATIONS}
CONDS = ("BASELINE", "YD", "SE", "YD_SE")
FIELDS = ("activation", "memory", "fieldDepth", "baseline", "structuralResistance")


class SenderDwellRest:
    def __init__(self, target, t_dwell):
        self._s = DwellThenRestSender(target, t_dwell)

    def act(self, env):
        return self._s.act(tuple(env.pos[0]))


class ReceiverRestAfter:
    def __init__(self, t_switch):
        self.t_switch = int(t_switch)

    def act(self, env):
        return HARVEST if int(env.t) < self.t_switch else REST


def run(cond, steps=800):
    cfg = CFG["C1"]
    sender = SenderDwellRest(tuple(cfg["target"]), 400)
    receiver = ReceiverRestAfter(500)
    env = E.make_sce_env(cond, seed=0)
    env.reset()
    env.pos = [tuple(S.CENTER), tuple(cfg["receiver_start"])]
    env.t = 0
    env.last_records = []
    obs = np.empty((steps, 32), dtype=np.float32)
    cell = np.empty((steps, 6), dtype=np.float64)   # receiver-cell A,M,D,B,S,res
    for step in range(steps):
        o, _r, _d, _i = env.step([sender.act(env), receiver.act(env)])
        obs[step] = np.asarray(o[1], dtype=np.float32)
        x, y = env.pos[1]
        st = env.grid.states[(x, y)]
        cell[step] = [st.activation, st.memory, st.fieldDepth, st.baseline,
                      st.structuralResistance, float(env.resource[y, x])]
    return obs, cell


def main():
    runs = {c: run(c) for c in CONDS}
    print("receiver-observation fingerprints:")
    for c in CONDS:
        print(f"  {c:<9} {S.sha256_bytes(runs[c][0].tobytes())}")
    print("receiver-cell-field (A,M,D,B,S,res) fingerprints:")
    for c in CONDS:
        print(f"  {c:<9} {S.sha256_bytes(runs[c][1].tobytes())}")

    print("\npairwise observation diffs:")
    for i, ci in enumerate(CONDS):
        for cj in CONDS[i + 1:]:
            d = np.abs(runs[ci][0].astype(np.float64) - runs[cj][0].astype(np.float64))
            m = float(d.max())
            line = f"  {ci:<9} vs {cj:<7} max={m:.6e}"
            if m > 0:
                t, k = np.unravel_index(int(d.argmax()), d.shape)
                c = runs[ci][1][t]
                print(line + f"  at step={t} obs_idx={k}  "
                             f"cellA={ci}({c[k] if k<6 else 'pos'})")
                print(f"       A_cell={runs[ci][1][t]}  B_cell={runs[cj][1][t]}")
                print(f"       A_obs={runs[ci][0][t]}  B_obs={runs[cj][0][t]}")
            else:
                print(line)


if __name__ == "__main__":
    main()
