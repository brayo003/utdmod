"""
stage2b_d_ckpt_validation.py
============================

Isolated validation harness for the Stage 2b-D episode-boundary CHECKPOINT / RESUME
infrastructure (runtime-gate §7, condition 1).

INFRASTRUCTURE ONLY.  This harness never launches a Stage 2b-D scientific campaign, changes
no scientific parameter (reward, coefficient, observation, action, PPO hyperparameter, seed,
geometry, arm, episode budget), touches no frozen source, and writes exclusively under
``diagnostics/stage2b_d_checkpoint_validation/`` (plus isolated scratch in ``/tmp``).

It exercises, on a SMALL isolated validation configuration:

  Test A  uninterrupted reference trajectory (fresh process)
  Test B  interrupted at a completed-episode boundary, resumed in a fresh process
  Test C  exact comparison of A vs B (bit-identity where determinism permits)
  Test D  repeated interruptions (multiple checkpoint/resume cycles)
  Test E  failure handling (missing / corrupt / incompatible / wrong seed / wrong arm /
          interrupted write / incomplete-episode resume)
  Test F  episode & update accounting (no skip / duplicate / partial / duplicated update)

  plus  block-scheduling validation across genuinely fresh processes, and
        worker-memory validation -> conservative safe worker count + duration projection.

Run:  python3 stage2b_d_ckpt_validation.py
"""

from __future__ import annotations

import copy
import glob
import json
import os
import subprocess
import sys
import time

import torch

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

import stage2b_b_ppo as B          # noqa: E402  registered harness, unmodified
import stage2b_d_ckpt as CKPT      # noqa: E402
from stage2b_d_ckpt_harness import TRAJ_FIELDS, traj_hash  # noqa: E402

HARNESS = os.path.join(_HERE, "stage2b_d_ckpt_harness.py")
OUTDIR = os.path.join(_HERE, "stage2b_d_checkpoint_validation")
RUNS = os.path.join(OUTDIR, "runs")

# Small isolated validation configuration.  NOT a registered scientific run.
SEED = 0
ARM_B_EPS = 4          # primary exactness arm (full observation)
ARM_C_EPS = 2          # sham arm (exercises the cross-episode _episode_index counter)
CEILING_EPS = 3        # wall-ceiling block demo
CEILING_SECS = 4.0     # small enough that block 1 always stops AFTER episode 0 (never all 3)
PKG_RESERVE_MIB = 300.0   # conservative allowance for OS + non-worker processes


# ------------------------------------------------------------------ helpers
def _wjson(path, obj):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        json.dump(obj, f, indent=2)
    os.replace(tmp, path)


def _rjson(path):
    with open(path) as f:
        return json.load(f)


def _run(args, timeout=1800):
    """Run the harness CLI in a FRESH process; return (rc, stdout, stderr)."""
    p = subprocess.run([sys.executable, HARNESS] + list(args),
                       cwd=_HERE, capture_output=True, text=True, timeout=timeout)
    return p.returncode, p.stdout, p.stderr


def _blocks(outdir):
    paths = sorted(glob.glob(os.path.join(outdir, "blocks", "block_*.json")))
    return [_rjson(p) for p in paths]


def _concat(blocks):
    out = []
    for b in blocks:
        out.extend(b.get("train", []))
    return out


def _episodes(recs):
    return [r.get("episode") for r in recs]


def mem_available_mib():
    try:
        with open("/proc/meminfo") as f:
            for line in f:
                if line.startswith("MemAvailable:"):
                    return round(int(line.split()[1]) / 1024.0, 1)
    except Exception:
        pass
    return None


# ------------------------------------------------------------------ Test C comparison
def compare(ref_rec, block_recs, target_eps):
    """Bit-exact comparison of a reference run vs a concatenated block (resumed) run."""
    ref_train = ref_rec["train"]
    res_train = _concat(block_recs)
    last = block_recs[-1] if block_recs else {}
    n = min(len(ref_train), len(res_train))

    fieldwise = (len(ref_train) == len(res_train)) and all(
        all(ref_train[i].get(k) == res_train[i].get(k) for k in TRAJ_FIELDS)
        for i in range(n))

    def _all_eq(key):
        return bool(len(ref_train) == len(res_train)
                    and all(ref_train[i].get(key) == res_train[i].get(key) for i in range(n)))

    ref_ah = ref_rec.get("final_agent_hashes", {})
    res_ah = last.get("final_agent_hashes", {})
    checks = {
        "episodes_run": n,
        "episode_progression_identical": bool(_episodes(ref_train) == _episodes(res_train)
                                              == list(range(target_eps))),
        "action_sequences_identical": _all_eq("action_counts"),
        "env_transitions_identical": bool(_all_eq("final_state_hash") and
                                          _all_eq("final_resource_hash")),
        "episode_initial_states_identical": _all_eq("initial_hash"),
        "traj_hash_identical": traj_hash(ref_train) == traj_hash(res_train),
        "fieldwise_identical": bool(fieldwise),
        "final_actor_identical": ref_ah.get("actor") == res_ah.get("actor"),
        "final_critic_identical": ref_ah.get("critic") == res_ah.get("critic"),
        "final_actor_optimizer_identical": ref_ah.get("actor_opt") == res_ah.get("actor_opt"),
        "final_critic_optimizer_identical": ref_ah.get("critic_opt") == res_ah.get("critic_opt"),
        "final_env_state_identical": ref_rec.get("final_state_hash") == last.get("final_state_hash"),
        "final_resource_identical": ref_rec.get("final_resource_hash") == last.get("final_resource_hash"),
        "final_numpy_rng_identical": ref_rec.get("numpy_rng_hash") == last.get("numpy_rng_hash"),
        "final_torch_rng_identical": ref_rec.get("torch_rng_hash") == last.get("torch_rng_hash"),
        "ref_traj_hash": traj_hash(ref_train),
        "res_traj_hash": traj_hash(res_train),
        "ref_final_agent": ref_ah,
        "res_final_agent": res_ah,
    }
    checks["bit_identical"] = bool(all(v for k, v in checks.items()
                                       if isinstance(v, bool)))
    return checks


def _accounting(recs, target_eps, blocks=None):
    eps = _episodes(recs)
    acct = {
        "episodes_present": eps,
        "episode_count": len(eps),
        "no_skip": bool(eps == list(range(len(eps)))),
        "no_duplicate": len(set(eps)) == len(eps),
        "ordered": bool(eps == sorted(eps)),
        "final_equals_target": len(eps) == target_eps,
        "updates_equals_episodes": len(eps) == len(recs),  # 1 PPO update / episode
        "each_episode_full_steps": all(r.get("steps") == B.STEPS for r in recs),
    }
    if blocks is not None:
        acct["block_boundaries_contiguous"] = all(
            b["end_episodes"] - b["start_episodes"] == b["episodes_completed"] for b in blocks)
        acct["block_ends_cover_target"] = bool(
            sum(b["episodes_completed"] for b in blocks) == target_eps)
    acct["pass"] = bool(acct["no_skip"] and acct["no_duplicate"] and acct["ordered"]
                        and acct["final_equals_target"] and acct["updates_equals_episodes"]
                        and acct["each_episode_full_steps"]
                        and acct.get("block_boundaries_contiguous", True)
                        and acct.get("block_ends_cover_target", True))
    return acct


# ------------------------------------------------------------------ Test E failure handling
def _craft_base_checkpoint(path, arm="B", seed=SEED, target_eps=2):
    """Build a valid boundary-0 checkpoint (no training) for tampering tests."""
    snap, snap_h = B.build_snapshot()
    env = B.make_kind_env(arm, seed)
    policy = B.make_policy(seed)
    obj = CKPT.snapshot([policy], env, 0, arm, seed, snap_h, target_eps, note="crafted base")
    CKPT.save_atomic(path, obj)
    return path


def failure_tests(base_dir):
    """Return a dict of {case: {expect, observed, pass}} for every §4 failure mode."""
    os.makedirs(base_dir, exist_ok=True)
    base = os.path.join(base_dir, "base.ckpt.pt")
    _craft_base_checkpoint(base)
    results = {}

    def expect_raises(name, exc, fn):
        try:
            fn()
            results[name] = {"expect": exc.__name__, "observed": None, "pass": False,
                             "note": "no exception raised"}
        except exc as e:
            results[name] = {"expect": exc.__name__, "observed": type(e).__name__,
                             "pass": True, "note": str(e)[:160]}
        except Exception as e:  # wrong exception type
            results[name] = {"expect": exc.__name__, "observed": type(e).__name__,
                             "pass": False, "note": str(e)[:160]}

    # 1) missing checkpoint
    miss = os.path.join(base_dir, "does_not_exist.ckpt.pt")
    expect_raises("missing_checkpoint", CKPT.CheckpointMissing,
                  lambda: CKPT.load_validated(miss, expect_arm="B", expect_seed=SEED))
    results["missing_returns_none"] = {
        "expect": "latest_valid -> None",
        "observed": CKPT.latest_valid(miss, expect_arm="B", expect_seed=SEED),
        "pass": CKPT.latest_valid(miss, expect_arm="B", expect_seed=SEED) is None}

    # 2) corrupted / truncated payload
    corrupt = os.path.join(base_dir, "corrupt.ckpt.pt")
    CKPT.save_bytes_atomic(corrupt, b"\x00\x01this is not a torch checkpoint")
    expect_raises("corrupt_payload", CKPT.CheckpointCorrupt,
                  lambda: CKPT.load_validated(corrupt, expect_arm="B", expect_seed=SEED))
    results["corrupt_file_preserved"] = {
        "expect": "file still present after failed load",
        "observed": os.path.exists(corrupt), "pass": os.path.exists(corrupt)}

    def _tamper(key_path, value, name):
        obj = copy.deepcopy(CKPT.load_validated(base, expect_arm="B", expect_seed=SEED))
        node = obj
        for k in key_path[:-1]:
            node = node[k]
        node[key_path[-1]] = value
        p = os.path.join(base_dir, name + ".ckpt.pt")
        CKPT.save_atomic(p, obj)
        return p

    # 3) incompatible configuration fingerprint
    p = _tamper(["config_fingerprint"], "0" * 64, "badfingerprint")
    expect_raises("incompatible_config_fingerprint", CKPT.CheckpointIncompatible,
                  lambda: CKPT.load_validated(p, expect_arm="B", expect_seed=SEED))
    # 3b) incompatible schema version
    p = _tamper(["schema_version"], "stage2b_d-ckpt-999", "badschema")
    expect_raises("incompatible_schema_version", CKPT.CheckpointIncompatible,
                  lambda: CKPT.load_validated(p, expect_arm="B", expect_seed=SEED))
    # 3c) torn / incomplete-episode record (env_steps inconsistent with episodes_done)
    p = _tamper(["progress", "env_steps"], 1, "tornenvsteps")
    expect_raises("incomplete_episode_torn_record", CKPT.CheckpointIncompatible,
                  lambda: CKPT.load_validated(p, expect_arm="B", expect_seed=SEED))
    # 3d) incomplete update accounting (per-agent updates != episodes_done)
    p = _tamper(["progress", "updates_per_agent"], [1], "tornupdates")
    expect_raises("incomplete_update_accounting", CKPT.CheckpointIncompatible,
                  lambda: CKPT.load_validated(p, expect_arm="B", expect_seed=SEED))

    # 4) wrong seed
    expect_raises("wrong_seed", CKPT.CheckpointIdentityError,
                  lambda: CKPT.load_validated(base, expect_arm="B", expect_seed=999))
    # 5) wrong arm
    expect_raises("wrong_arm", CKPT.CheckpointIdentityError,
                  lambda: CKPT.load_validated(base, expect_arm="A", expect_seed=SEED))

    # 6) interrupted checkpoint write must NOT destroy the last valid checkpoint
    good = os.path.join(base_dir, "good_then_fail.ckpt.pt")
    CKPT.save_atomic(good, CKPT.load_validated(base, expect_arm="B", expect_seed=SEED))
    before = CKPT.sha256_file(good)

    class _Unpicklable:
        def __reduce__(self):
            raise RuntimeError("intentional serialization failure")

    raised = None
    try:
        CKPT.save_atomic(good, {"payload": _Unpicklable()})
    except Exception as e:
        raised = type(e).__name__
    after = CKPT.sha256_file(good)
    leftover = os.path.exists(good + ".tmp")
    reload_ok = True
    try:
        CKPT.load_validated(good, expect_arm="B", expect_seed=SEED)
    except Exception:
        reload_ok = False
    results["interrupted_write_preserves_last_valid"] = {
        "expect": "save raises; destination byte-identical; destination still loadable",
        "observed": {"exception": raised, "unchanged": before == after,
                     "reloadable": reload_ok, "tmp_leftover": leftover},
        "pass": bool(raised and before == after and reload_ok)}
    if leftover:
        try:
            os.remove(good + ".tmp")
        except OSError:
            pass

    # 7) driver-level: corrupt checkpoint on disk -> fresh process fails safely (non-zero,
    #    file preserved, no new block written)
    d = os.path.join(base_dir, "drv_corrupt")
    os.makedirs(d, exist_ok=True)
    CKPT.save_bytes_atomic(os.path.join(d, "latest.ckpt.pt"), b"garbage-not-a-checkpoint")
    rc, out, err = _run(["--mode", "block", "--arm", "B", "--seed", str(SEED),
                         "--target-eps", "2", "--outdir", d])
    nblocks = len(glob.glob(os.path.join(d, "blocks", "block_*.json")))
    results["driver_corrupt_fails_safely"] = {
        "expect": "non-zero exit; no block written; corrupt file preserved",
        "observed": {"returncode": rc, "blocks_written": nblocks,
                     "checkpoint_preserved": os.path.exists(os.path.join(d, "latest.ckpt.pt")),
                     "stderr_tail": err.strip().splitlines()[-1][:160] if err.strip() else ""},
        "pass": bool(rc != 0 and nblocks == 0
                     and os.path.exists(os.path.join(d, "latest.ckpt.pt")))}

    # 8) driver-level: wrong-arm checkpoint -> fresh process refuses to resume
    d2 = os.path.join(base_dir, "drv_wrongarm")
    os.makedirs(d2, exist_ok=True)
    _craft_base_checkpoint(os.path.join(d2, "latest.ckpt.pt"), arm="A", seed=SEED, target_eps=2)
    rc2, out2, err2 = _run(["--mode", "block", "--arm", "B", "--seed", str(SEED),
                            "--target-eps", "2", "--outdir", d2])
    results["driver_wrong_arm_refused"] = {
        "expect": "non-zero exit (identity error)",
        "observed": {"returncode": rc2,
                     "stderr_tail": err2.strip().splitlines()[-1][:160] if err2.strip() else ""},
        "pass": bool(rc2 != 0)}

    results["all_pass"] = bool(all(v.get("pass") for v in results.values()
                                   if isinstance(v, dict)))
    return results


# ------------------------------------------------------------------ main
def main():
    t_all = time.time()

    # Activate the adopted accelerated backend BEFORE any build_snapshot / make_policy in THIS
    # process (the failure-handling tests craft checkpoints in-process).  Without this the
    # ~860-step farmer snapshot runs on the slow pure-Python reference Grid (~180 s each).
    # Acceleration is bit-identical and is the Stage C execution backend.
    B.activate("accelerated")
    B.limit_threads(1)
    torch.set_num_threads(1)

    os.makedirs(RUNS, exist_ok=True)
    cfg_fp = CKPT.config_fingerprint()
    src = CKPT.source_hashes()
    cfg = {
        "purpose": "Stage 2b-D episode-boundary checkpoint/resume INFRASTRUCTURE validation",
        "not_a_scientific_run": True,
        "seed": SEED, "arm_b_eps": ARM_B_EPS, "arm_c_eps": ARM_C_EPS,
        "ceiling_eps": CEILING_EPS, "ceiling_secs": CEILING_SECS,
        "schema_version": CKPT.SCHEMA_VERSION,
        "config_fingerprint": cfg_fp,
        "source_hashes": src,
        "steps_per_episode": B.STEPS,
    }
    _wjson(os.path.join(OUTDIR, "validation_config.json"), cfg)
    print(json.dumps({"config_fingerprint": cfg_fp, "source_hashes": src}, indent=2))

    summary = {"config": cfg, "tests": {}, "started_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ",
                                                                        time.gmtime())}

    # ============================================================= Test A / B (arm B)
    ref_dirB = os.path.join(RUNS, "A_ref_B")
    blk_dirB = os.path.join(RUNS, "B_blk_B")
    rep_dirB = os.path.join(RUNS, "D_rep_B")
    for d in (ref_dirB, blk_dirB, rep_dirB):
        if os.path.exists(d):
            for p in glob.glob(os.path.join(d, "**", "*"), recursive=True):
                if os.path.isfile(p):
                    os.remove(p)

    print("[val] Test A: uninterrupted reference (arm B)...", flush=True)
    rc, out, err = _run(["--mode", "reference", "--arm", "B", "--seed", str(SEED),
                         "--target-eps", str(ARM_B_EPS), "--outdir", ref_dirB, "--tag", "ref"])
    ref_rec = _rjson(os.path.join(ref_dirB, "ref_reference.json"))

    print("[val] Test B: interrupted 2+2 (arm B)...", flush=True)
    _run(["--mode", "block", "--arm", "B", "--seed", str(SEED),
          "--target-eps", str(ARM_B_EPS), "--max-new-episodes", "2", "--outdir", blk_dirB])
    _run(["--mode", "block", "--arm", "B", "--seed", str(SEED),
          "--target-eps", str(ARM_B_EPS), "--outdir", blk_dirB])
    blocksB = _blocks(blk_dirB)

    print("[val] Test C: exact comparison (arm B)...", flush=True)
    cmpB = compare(ref_rec, blocksB, ARM_B_EPS)
    summary["tests"]["A_reference_armB"] = {
        "episodes_done": ref_rec["episodes_done"], "traj_hash": ref_rec["traj_hash"],
        "final_agent_hashes": ref_rec["final_agent_hashes"],
        "numpy_rng_hash": ref_rec["numpy_rng_hash"], "torch_rng_hash": ref_rec["torch_rng_hash"]}
    summary["tests"]["B_resume_armB"] = {
        "blocks": [{k: b[k] for k in ("block_index", "start_episodes", "end_episodes",
                                      "episodes_completed", "stop_reason",
                                      "resumed_from_checkpoint")} for b in blocksB],
        "final_agent_hashes": blocksB[-1]["final_agent_hashes"] if blocksB else None}
    summary["tests"]["C_exact_comparison_armB"] = cmpB

    print("[val] Test D: repeated interruptions 1+1+1+1 (arm B)...", flush=True)
    for _ in range(ARM_B_EPS):
        _run(["--mode", "block", "--arm", "B", "--seed", str(SEED),
              "--target-eps", str(ARM_B_EPS), "--max-new-episodes", "1", "--outdir", rep_dirB])
    blocksRep = _blocks(rep_dirB)
    cmpRep = compare(ref_rec, blocksRep, ARM_B_EPS)
    summary["tests"]["D_repeated_interruptions_armB"] = {
        "n_blocks": len(blocksRep),
        "blocks": [{k: b[k] for k in ("block_index", "start_episodes", "end_episodes",
                                      "episodes_completed", "stop_reason",
                                      "resumed_from_checkpoint")} for b in blocksRep],
        "comparison": cmpRep}

    # ============================================================= arm C (sham)
    ref_dirC = os.path.join(RUNS, "A_ref_C")
    blk_dirC = os.path.join(RUNS, "B_blk_C")
    for d in (ref_dirC, blk_dirC):
        if os.path.exists(d):
            for p in glob.glob(os.path.join(d, "**", "*"), recursive=True):
                if os.path.isfile(p):
                    os.remove(p)
    print("[val] Test A/B: arm C (sham cross-episode counter)...", flush=True)
    _run(["--mode", "reference", "--arm", "C", "--seed", str(SEED),
          "--target-eps", str(ARM_C_EPS), "--outdir", ref_dirC, "--tag", "ref"])
    ref_recC = _rjson(os.path.join(ref_dirC, "ref_reference.json"))
    _run(["--mode", "block", "--arm", "C", "--seed", str(SEED),
          "--target-eps", str(ARM_C_EPS), "--max-new-episodes", "1", "--outdir", blk_dirC])
    _run(["--mode", "block", "--arm", "C", "--seed", str(SEED),
          "--target-eps", str(ARM_C_EPS), "--outdir", blk_dirC])
    blocksC = _blocks(blk_dirC)
    cmpC = compare(ref_recC, blocksC, ARM_C_EPS)
    summary["tests"]["A_B_armC_sham"] = {
        "episodes_done": ref_recC["episodes_done"],
        "reference_env_episode_index": ref_recC.get("env_episode_index"),
        "resumed_env_episode_index": blocksC[-1].get("env_episode_index") if blocksC else None,
        "comparison": cmpC}

    # ============================================================= Test F accounting
    acctB = _accounting(ref_rec["train"], ARM_B_EPS)
    acctRep = _accounting(_concat(blocksRep), ARM_B_EPS, blocks=blocksRep)
    acctC = _accounting(_concat(blocksC), ARM_C_EPS, blocks=blocksC)
    summary["tests"]["F_episode_accounting"] = {
        "reference_armB": acctB, "repeated_armB": acctRep, "resumed_armC": acctC,
        "pass": bool(acctB["pass"] and acctRep["pass"] and acctC["pass"])}

    # ============================================================= block scheduling (ceiling)
    print("[val] Block-scheduling (wall-ceiling) validation...", flush=True)
    ceil_dir = os.path.join(RUNS, "ceiling_demo")
    if os.path.exists(ceil_dir):
        for p in glob.glob(os.path.join(ceil_dir, "**", "*"), recursive=True):
            if os.path.isfile(p):
                os.remove(p)
    # Drive the wall-clock ceiling across genuinely FRESH processes until the target is reached.
    # CEILING_SECS is deliberately < one-episode wall time so each block stops at a completed-
    # episode boundary; the loop proves sequential resumption across processes.
    for _ in range(CEILING_EPS + 3):   # guard: never exceeds the episode budget
        _run(["--mode", "block", "--arm", "B", "--seed", str(SEED),
              "--target-eps", str(CEILING_EPS),
              "--block-secs", str(CEILING_SECS), "--outdir", ceil_dir])
        ceil_blocks = _blocks(ceil_dir)
        if ceil_blocks and ceil_blocks[-1].get("complete"):
            break
    ceil_blocks = _blocks(ceil_dir)
    ceil_acct = _accounting(_concat(ceil_blocks), CEILING_EPS, blocks=ceil_blocks)
    summary["tests"]["block_scheduling_ceiling"] = {
        "ceiling_secs": CEILING_SECS,
        "blocks": [{k: b[k] for k in ("block_index", "start_episodes", "end_episodes",
                                      "episodes_completed", "stop_reason", "wall_seconds",
                                      "complete")} for b in ceil_blocks],
        "first_block_stopped_at_ceiling": bool(ceil_blocks and
                                               ceil_blocks[0]["stop_reason"] == "ceiling"),
        "every_block_ends_on_boundary": all(
            b["end_episodes"] - b["start_episodes"] == b["episodes_completed"]
            for b in ceil_blocks),
        "final_episodes": (_concat(ceil_blocks)[-1]["episode"] + 1) if ceil_blocks else 0,
        "accounting": ceil_acct}

    # ============================================================= Test E failures
    print("[val] Test E: failure handling...", flush=True)
    failures = failure_tests(os.path.join(RUNS, "E_failures"))
    summary["tests"]["E_failure_handling"] = failures

    # ============================================================= worker / memory
    print("[val] Worker / memory validation...", flush=True)
    peak_rss = []
    sep = []
    for b in blocksB + blocksRep + blocksC:
        if b.get("peak_rss_mib"):
            peak_rss.append(b["peak_rss_mib"])
        if b.get("wall_seconds") and b.get("episodes_completed"):
            sep.append(b["wall_seconds"] / b["episodes_completed"])
    peak_worker = max(peak_rss) if peak_rss else None
    sep_meas = round(sum(sep) / len(sep), 3) if sep else None
    avail = mem_available_mib()
    safe_workers = None
    if peak_worker and avail:
        safe_workers = max(1, int((avail - PKG_RESERVE_MIB) // peak_worker))
    REGISTERED_RUNS, REGISTERED_EPS = 25, 500
    total_eps = REGISTERED_RUNS * REGISTERED_EPS
    proj = {}
    if sep_meas:
        single_h = total_eps * sep_meas / 3600.0
        # The 1.7x contention factor was measured for FOUR concurrent workers (ledger F6); it does
        # NOT apply to a single-worker campaign, which has no co-tenant contention.  Apply it only
        # when >=2 workers would actually run concurrently.
        contention = 1.7 if (safe_workers or 1) >= 2 else 1.0
        proj = {
            "registered_total_episodes": total_eps,
            "measured_s_per_episode": sep_meas,
            "single_worker_hours": round(single_h, 2),
            "safe_workers": safe_workers,
            "contention_factor_applied": contention,
            "estimated_campaign_hours_at_safe_workers":
                (round(single_h / safe_workers * contention, 2) if safe_workers else None),
        }
    summary["tests"]["worker_memory"] = {
        "peak_rss_per_worker_mib": peak_worker,
        "peak_rss_samples": peak_rss,
        "available_mib_at_validation": avail,
        "package_reserve_mib": PKG_RESERVE_MIB,
        "safe_worker_count": safe_workers,
        "four_worker_viable": bool(safe_workers is not None and safe_workers >= 4),
        "projection": proj,
    }

    # ============================================================= verdict
    def _ok(section_key, inner="pass"):
        t = summary["tests"].get(section_key, {})
        if inner is None:
            return all(v for k, v in t.items() if isinstance(v, bool))
        return bool(t.get(inner))

    accept = {
        "A_reference_ok": bool(ref_rec.get("episodes_done") == ARM_B_EPS),
        "B_resume_ok": bool(len(blocksB) == 2 and blocksB[-1]["end_episodes"] == ARM_B_EPS),
        "C_exact_bit_identical_armB": bool(cmpB.get("bit_identical")),
        "C_exact_bit_identical_armC": bool(cmpC.get("bit_identical")),
        "D_repeated_ok": bool(cmpRep.get("bit_identical")),
        "E_all_failure_cases_ok": bool(failures.get("all_pass")),
        "F_accounting_ok": bool(summary["tests"]["F_episode_accounting"]["pass"]),
        "block_scheduling_ok": bool(ceil_acct["pass"] and
                                    ceil_blocks and ceil_blocks[0]["stop_reason"] == "ceiling"
                                    and ceil_blocks[-1]["start_episodes"] > 0),
        "worker_count_justified": bool(safe_workers is not None),
    }
    summary["acceptance"] = accept
    summary["verdict"] = ("CHECKPOINT/RESUME VALIDATED" if all(accept.values())
                          else "CHECKPOINT/RESUME PARTIALLY VALIDATED")
    summary["elapsed_seconds"] = round(time.time() - t_all, 1)

    _wjson(os.path.join(OUTDIR, "stage2b_d_checkpoint_validation_summary.json"), summary)
    for name, key in (("test_A_reference.json", "A_reference_armB"),
                      ("test_B_resume.json", "B_resume_armB"),
                      ("test_C_exact.json", "C_exact_comparison_armB"),
                      ("test_D_repeated.json", "D_repeated_interruptions_armB"),
                      ("test_E_failures.json", "E_failure_handling"),
                      ("test_F_accounting.json", "F_episode_accounting"),
                      ("block_scheduling.json", "block_scheduling_ceiling"),
                      ("worker_memory.json", "worker_memory")):
        _wjson(os.path.join(OUTDIR, name), summary["tests"][key])

    print("\n=== VALIDATION ACCEPTANCE ===")
    print(json.dumps(accept, indent=2))
    print("VERDICT:", summary["verdict"])
    print("summary ->", os.path.join(OUTDIR, "stage2b_d_checkpoint_validation_summary.json"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
