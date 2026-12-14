"""p12_smoke.py — quick import + tiny episode sanity check (not a deliverable)."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import p12_common as P
from faithful_marl_env import HARVEST, REST

if __name__ == "__main__":
    v = P.verify_sources()
    print("sources all_ok:", v["all_ok"])
    res = P.run_episode(lambda t, p, e: HARVEST, lambda t, p, e: REST,
                        steps=5, record_positions=[P.CENTER])
    print("sender total:", res["agents"][0]["total"])
    print("receiver total:", res["agents"][1]["total"])
    print("M_center seq:", res["traces"][P.CENTER]["M"])
    print("res_min:", res["res_min"], "M_max:", res["field_peaks"]["M_max"])
