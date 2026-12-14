"""
PHASE 12C — Stage 1 debug: per-step trace of the B2 clean-sequential arm to explain the
zero-recovery outcome for agent 1 (suspected head-on corridor deadlock under the frozen
contested-destination rule, not a memory effect). Read-only; writes only inside this audit dir.
"""
from __future__ import annotations

import json
import os
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
_P12 = os.path.join(os.path.dirname(os.path.dirname(_HERE)), "phase12_substrate_economics")
for _p in (_P12, _HERE):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import p12_common as P                                   # noqa: E402
from faithful_marl_env import HARVEST, REST              # noqa: E402

CENTER = P.CENTER
AWAY = (16, 12)
D = 400


def at(target, action):
    def fn(t, pos, env):
        if tuple(pos) != target:
            return P.move_toward(pos, target)
        return action
    return fn


def until(ts, inner, after):
    def fn(t, pos, env):
        return inner(t, pos, env) if t < ts else after(t, pos, env)
    return fn


def main():
    a0 = until(D, at(CENTER, HARVEST),
               until(D + 200, at(CENTER, REST), at(AWAY, REST)))
    a1 = until(D, at(CENTER, HARVEST),
               until(D + 200, at(AWAY, HARVEST), at(CENTER, REST)))

    env = P.make_env("BASELINE", initial_resource=100.0, coupling=True)
    env.pos = [tuple(CENTER), tuple(CENTER)]
    trace = []
    agg = {0: {"recovery": 0.0, "eligible": 0}, 1: {"recovery": 0.0, "eligible": 0}}
    for t in range(P.STEPS):
        acts = [int(a0(t, env.pos[0], env)), int(a1(t, env.pos[1], env))]
        env.step(acts)
        recs = env.last_records
        for i in (0, 1):
            r = recs[i]
            agg[i]["recovery"] += r["recovery"]
            agg[i]["eligible"] += 1 if r["recovery_eligible"] else 0
        if t in range(390, 420) or t in range(590, 660) or t % 100 == 0 or t >= P.STEPS - 5:
            st = env.grid.states[CENTER]
            trace.append({
                "t": t, "acts": acts,
                "pos0": list(env.pos[0]), "pos1": list(env.pos[1]),
                "same_cell": tuple(env.pos[0]) == tuple(env.pos[1]),
                "elig0": bool(recs[0]["recovery_eligible"]),
                "elig1": bool(recs[1]["recovery_eligible"]),
                "A_center": round(float(st.activation), 6),
                "M_center": round(float(st.memory), 6),
            })

    out = {"recovery_totals": {i: agg[i]["recovery"] for i in (0, 1)},
           "eligible_steps": {i: agg[i]["eligible"] for i in (0, 1)},
           "final_pos0": list(env.pos[0]), "final_pos1": list(env.pos[1]),
           "trace": trace}
    path = os.path.join(os.path.dirname(_HERE), "results",
                        "phase12c_b2_debug_trace.json")
    with open(path, "w") as f:
        json.dump(out, f, indent=1)
    print("wrote", path)
    print("recovery:", out["recovery_totals"], "eligible:", out["eligible_steps"],
          "final pos:", out["final_pos0"], out["final_pos1"])
    for tr in trace:
        print(tr)


if __name__ == "__main__":
    main()
