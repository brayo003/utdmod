"""
field_ablation_lib.py
=====================

Stage 2b-D **Per-Field Evaluation-Time Ablation** (additive, evaluation-only).

READ-ONLY w.r.t. every frozen source and every existing Stage 2b-D artifact.  This module
imports the registered harness (``stage2b_b_ppo``) and the registered Gate-2 machinery
(``stage2b_d_gate2_common``, ``stage2b_d_gate2_eval``, ``stage2b_d_gate2_stats``,
``stage2b_d_ckpt``) UNMODIFIED and adds ONLY an observation-level field adapter plus the
evaluation harness for the new report package.

WHAT IS TESTED
--------------
The trained Stage 2b-D full-substrate policy (arm **B**, checkpoints
``stage2b_d_gate2_runs/armB_seed{0..5}/latest.ckpt.pt``) is evaluated, WITHOUT any retraining or
checkpoint modification, under eight observation conditions that differ ONLY in which substrate
field(s) the policy can observe:

    BASE           full substrate observation (no intervention)      [reference]
    A_ZERO         activation           zeroed in every observation block
    M_ZERO         memory               zeroed in every observation block
    D_ZERO         fieldDepth           zeroed in every observation block
    B_ZERO         baseline             zeroed in every observation block
    S_ZERO         structuralResistance zeroed in every observation block
    RESOURCE_ONLY  all five substrate fields zeroed (resource + position retained)
    SPATIAL_SHAM   the registered joint cell-permutation sham (ShamMARLEnv)

CRUCIAL SEPARATION (§4/§5 of the mandate)
-----------------------------------------
Zeroing a field in the POLICY OBSERVATION is NOT removing it from the SUBSTRATE.  The adapter
only rewrites the returned observation tensor; the underlying ``grid`` state, the reward
computation (``reward_recovery * memory`` gated by ``activation<0.01 and memory>0.1``, computed
from ``grid.states``), the resource bookkeeping, the action mapping and the episode schedule are
byte-for-byte the registered ones.  The reward therefore continues to read the REAL A/M at the
agent's cell even when the policy can no longer see them.

Observation layout (verified from ``faithful_marl_env.FaithfulMARLEnv._block/_obs_single``):

    obs[1] is a 32-vector = [ self block ][ N ][ S ][ W ][ E ][ pos_x, pos_y ]
    each block = [ activation, memory, fieldDepth, baseline, structuralResistance, res_norm ]
    => field indices inside a block:  A=0  M=1  D=2  B=3  S=4  resource=5

    absolute field indices (block b in 0..4, base = 6*b):
        A : 0,  6, 12, 18, 24
        M : 1,  7, 13, 19, 25
        D : 2,  8, 14, 20, 26
        B : 3,  9, 15, 21, 27
        S : 4, 10, 16, 22, 28
        res: 5, 11, 17, 23, 29
        pos: 30, 31

The ablation affects EVERY occurrence of the selected field (own cell AND all four neighbours),
exactly as the registered ``m_ablation`` zeroes ``b[1]`` in every block.
"""
from __future__ import annotations

import json
import os
import sys
import time

import numpy as np

_HERE = os.path.dirname(os.path.abspath(__file__))
_DIAG = os.path.dirname(_HERE)                      # .../UTD_MARL_RESEARCH_RESUMPTION/diagnostics
for _p in (_HERE, _DIAG):
    if _p not in sys.path:
        sys.path.insert(0, _p)

# Registered harnesses (imported UNMODIFIED).
import stage2b_b_ppo as B                      # noqa: E402
import stage2b_d_gate2_common as G2            # noqa: E402
import stage2b_d_gate2_eval as GE2             # noqa: E402
import stage2b_d_gate2_stats as GS             # noqa: E402
import stage2b_d_ckpt as CKPT                  # noqa: E402

from faithful_marl_env import FaithfulMARLEnv  # noqa: E402
from stagec_env import ShamMARLEnv             # noqa: E402

import field_ablation_config_v2 as CFG         # noqa: E402  V2 config (no G2 edits)

# ------------------------------------------------------------------ field / condition maps
FIELD_IDX = {"A": 0, "M": 1, "D": 2, "B": 3, "S": 4}
FIELD_NAMES = ("A", "M", "D", "B", "S")
FIELD_LONG = {"A": "activation", "M": "memory", "D": "fieldDepth",
              "B": "baseline", "S": "structuralResistance"}

SINGLE_FIELD = ["A_ZERO", "M_ZERO", "D_ZERO", "B_ZERO", "S_ZERO"]
CONDITIONS = ["BASE"] + SINGLE_FIELD + ["RESOURCE_ONLY", "SPATIAL_SHAM"]

# Absolute observation indices (block b in 0..4, field i in 0..5): idx = 6*b + i
ABS_FIELD_IDX = {f: tuple(6 * b + i for b in range(5)) for f, i in FIELD_IDX.items()}
ABS_RESOURCE_IDX = tuple(6 * b + 5 for b in range(5))
ABS_POS_IDX = (30, 31)
ABS_SUBSTRATE_IDX = tuple(6 * b + i for b in range(5) for i in range(5))

OUTPUT_DIR = _HERE
RUNS_DIR = os.path.join(_HERE, "runs")

# The registered primary endpoint for the whole Stage 2b-D Gate-2 family.
PRIMARY_SET = "E_prim"


def cond_fields(cond: str):
    """Return the tuple of block-field indices whose observation is zeroed by ``cond``."""
    if cond == "BASE":
        return ()
    if cond == "RESOURCE_ONLY":
        return (0, 1, 2, 3, 4)
    if cond == "SPATIAL_SHAM":
        return (0, 1, 2, 3, 4)   # handled by ShamMARLEnv, not by zeroing
    return (FIELD_IDX[cond[0]],)


def zeroed_abs_indices(cond):
    """Absolute observation indices the condition is expected to zero (or None if permuted)."""
    if cond == "SPATIAL_SHAM":
        return None
    if cond == "BASE":
        return ()
    if cond == "RESOURCE_ONLY":
        return ABS_SUBSTRATE_IDX
    return ABS_FIELD_IDX[cond[0]]


# ------------------------------------------------------------------ reward-component accumulator
class _RewardAccumMixin:
    """Accumulate agent-1 reward components per episode WITHOUT altering any returned value.

    ``FaithfulMARLEnv.step`` already publishes a read-only per-step decomposition in
    ``self.last_records``; this mixin only *reads* it and adds the per-agent-1 components into
    ``self._acc``.  It never changes the returned ``(obs, rewards, dones, info)`` tuple, the
    substrate, the resource bookkeeping or the RNG stream.
    """

    _ACC_KEYS = ("harvest", "degradation", "recovery", "survival", "total")

    def _acc_init(self):
        self._acc = {k: 0.0 for k in self._ACC_KEYS}
        self._acc_steps = 0

    def reset(self):
        self._acc_init()
        return super().reset()

    def step(self, actions):
        out = super().step(actions)
        rec = [r for r in self.last_records if r["agent"] == 1]
        if rec:
            r = rec[0]
            for k in self._ACC_KEYS:
                self._acc[k] += float(r[k])
            self._acc_steps += 1
        return out

    def reward_components(self):
        d = {k: float(self._acc[k]) for k in self._ACC_KEYS}
        d["steps"] = int(self._acc_steps)
        return d


# ------------------------------------------------------------------ observation adapter
class FullFaithfulEnv(_RewardAccumMixin, FaithfulMARLEnv):
    """The registered ``FaithfulMARLEnv`` (e.g. obs_mode m_ablation / resource_only) with the
    additive reward-component accumulator.  Observation masking is the registered one."""


class FieldAblationEnv(_RewardAccumMixin, FaithfulMARLEnv):
    """FaithfulMARLEnv with selected substrate block-fields zeroed in the OBSERVATION only.

    ``obs_mode`` is forced to ``"full"`` and the masking is applied inside ``_block`` on the
    returned float32 array — the same place the registered ``m_ablation``/``resource_only``
    masking is applied.  ``res_norm`` (block index 5) and the position vector are never touched.
    """

    def __init__(self, zero_fields=(), **kwargs):
        self._zero_fields = tuple(int(i) for i in zero_fields)
        assert all(0 <= i <= 4 for i in self._zero_fields), self._zero_fields
        kwargs["obs_mode"] = "full"
        super().__init__(**kwargs)

    def _block(self, x, y):
        b = super()._block(x, y)
        for i in self._zero_fields:
            b[i] = 0.0
        return b


class ShamFieldEnv(_RewardAccumMixin, ShamMARLEnv):
    """The registered ``ShamMARLEnv`` (joint 5-field cell permutation) + reward accumulator."""


def make_condition_env(cond, seed, max_steps=B.STEPS):
    """Build the frozen environment for one observation condition (arm-B geometry/seed)."""
    common = dict(grid_size=B.GRID, n_agents=B.N_AGENTS, max_steps=max_steps,
                  impulse_magnitude=B.IMPULSE, resource_regen_rate=B.REGEN,
                  harvest_yield=B.YIELD, seed=int(seed))
    if cond == "BASE":
        return FullFaithfulEnv(obs_mode="full", **common)
    if cond == "M_ZERO":                       # reuse the registered m_ablation obs_mode verbatim
        return FullFaithfulEnv(obs_mode="m_ablation", **common)
    if cond == "RESOURCE_ONLY":                # reuse the registered resource_only obs_mode
        return FullFaithfulEnv(obs_mode="resource_only", **common)
    if cond == "SPATIAL_SHAM":                 # reuse the registered ShamMARLEnv verbatim
        return ShamFieldEnv(sham_seed=B.SHAM_BASE + int(seed), **common)
    return FieldAblationEnv(zero_fields=cond_fields(cond), **common)


# ------------------------------------------------------------------ checkpoint access
def _runs_root(root=None):
    return root or os.path.join(_DIAG, "stage2b_d_gate2_runs")


def b_ckpt_path(seed, root=None):
    if root is not None:
        return os.path.join(root, f"armB_seed{int(seed)}", "latest.ckpt.pt")
    return os.path.join(CFG.runs_root_for_seed(seed), f"armB_seed{int(seed)}", "latest.ckpt.pt")


def c_ckpt_path(seed, root=None):
    if root is not None:
        return os.path.join(root, f"armC_seed{int(seed)}", "latest.ckpt.pt")
    if int(seed) in CFG.LEGACY_SEEDS:
        return os.path.join(os.path.join(_DIAG, "stage2b_d_gate2_runs"),
                            f"armC_seed{int(seed)}", "latest.ckpt.pt")
    return os.path.join(CFG.EXTENSION_RUNS_ROOT, f"armC_seed{int(seed)}", "latest.ckpt.pt")


def load_b_policy(seed, root=None):
    """Load the validated arm-B policy for ``seed`` (env-agnostic; env is handled by caller)."""
    ckpt = CKPT.latest_valid(b_ckpt_path(seed, root), expect_arm="B", expect_seed=int(seed))
    if ckpt is None:
        raise FileNotFoundError(f"no arm-B checkpoint for seed {seed}")
    policy = B.make_policy(int(seed))
    ag = ckpt["agents"][0]
    policy.actor.load_state_dict(ag["actor"], strict=True)
    policy.critic.load_state_dict(ag["critic"], strict=True)
    policy.actor_optimizer.load_state_dict(ag["actor_opt"])
    policy.critic_optimizer.load_state_dict(ag["critic_opt"])
    policy.total_steps = int(ag.get("total_steps", 0))
    policy.update_count = int(ag.get("update_count", 0))
    policy.epoch = int(ag.get("epoch", 0))
    np.random.set_state(ckpt["numpy_rng_state"])
    import torch
    torch.set_rng_state(ckpt["torch_rng_state"].cpu())
    return policy, ckpt


def registered_sham_start_index(seed, root=None):
    """The ``_episode_index`` the registered arm-C evaluation used for ``seed``.

    Reproducing the registered spatial-scramble control requires the sham permutation schedule to
    start where the arm-C evaluation started it: ``ShamMARLEnv._episode_index`` as stored in the
    arm-C checkpoint (``restore_into`` set it there, then the eval's first ``reset()`` advanced
    it by one, exactly as it does here).
    """
    ckpt = CKPT.latest_valid(c_ckpt_path(seed, root), expect_arm="C", expect_seed=int(seed))
    if ckpt is None:
        raise FileNotFoundError(f"no arm-C checkpoint for seed {seed}")
    idx = ckpt.get("env_state", {}).get("episode_index")
    if idx is None:
        raise RuntimeError(f"arm-C checkpoint for seed {seed} carries no episode_index")
    return int(idx)


def sham_start_for(seed):
    """Spatial-sham schedule anchor for any registered V2 seed.

    Legacy seeds 0-5 use the registered arm-C checkpoint anchor verbatim.  Fresh seeds 7-9 use the
    pre-registered deterministic constant 501 documented in FIELD_ABLATION_DESIGN_V2.json
    (the Gate-2 training convention: initial -1, constructor reset -> 0, mirror_setup reset -> 1,
    then 500 episode resets -> 501).  The constant is verified against all legacy arm-C
    checkpoints by the V2 pre-flight.
    """
    seed = int(seed)
    if seed in CFG.LEGACY_SEEDS:
        return registered_sham_start_index(seed)
    if seed in CFG.FRESH_SEEDS:
        return int(CFG.SHAM_START_EPISODE_INDEX)
    raise ValueError(f"unregistered V2 seed {seed}")


def _sha256_file(path):
    import hashlib
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


# ------------------------------------------------------------------ augmented rollout
def _agent_cell_fields(env):
    x, y = env.pos[1]
    st = env.grid.states[(x, y)]
    return {
        "A": float(st.activation), "M": float(st.memory), "D": float(st.fieldDepth),
        "B": float(st.baseline), "S": float(st.structuralResistance),
        "res": float(env.resource[y, x]),
        "recovery_eligible": bool(st.activation < 0.01 and st.memory > 0.1),
    }


def rollout(env, policy, snap_cache, centre, offset, seed, ep_key, mode):
    """One no-update rollout at (centre, offset), mirroring ``GE2.rollout_g2`` + substrate context."""
    start = G2.start_for(centre, offset)
    r, _ = G2.run_episode_g2(env, policy, snap_cache[centre], centre, start, seed, ep_key, mode,
                             rng_base=GE2.EVAL_BASE)
    r["mode"] = mode
    r["offset"] = [int(offset[0]), int(offset[1])]
    r["agent_cell_fields"] = _agent_cell_fields(env)
    r["agent_final_pos"] = [int(env.pos[1][0]), int(env.pos[1][1])]
    r["reward_components"] = env.reward_components()
    return r


def eval_geometries(env, policy, snap_cache, seed, geometries, mode, ep_key_base):
    return [rollout(env, policy, snap_cache, c, o, seed, ep_key_base + j, mode)
            for j, (c, o) in enumerate(geometries)]


def eval_both(env, policy, snap_cache, seed, geometries, ep_key_base):
    """Sampled + greedy evaluation over ``geometries`` (sampled primary, greedy secondary)."""
    sampled = eval_geometries(env, policy, snap_cache, seed, geometries, "sampled", ep_key_base)
    greedy = eval_geometries(env, policy, snap_cache, seed, geometries, "greedy", ep_key_base + 100)
    return {
        "sampled": G2.summarize(sampled), "greedy": G2.summarize(greedy),
        "sampled_records": sampled, "greedy_records": greedy,
        "geometries": [[list(c), list(o)] for (c, o) in geometries],
    }


# ------------------------------------------------------------------ forced-action reward probe
def forced_action_reward_probe(env, cond, seed, snap, actions=(B.REST, B.MOVE_N, B.MOVE_E)):
    """Apply a fixed action sequence from a fixed geometry; return substrate hashes + reward sums.

    Substrate evolution depends ONLY on the applied actions and the restored grid, never on the
    observation channel.  If the adapter left the substrate / reward / resource bookkeeping
    untouched, this probe is identical across every condition (this is the reward-integrity proof).
    """
    centre, offset = G2.TRAIN_CENTRES[0], G2.D4_ODD[0]
    start = G2.start_for(centre, offset)
    snap2 = G2.translate_snapshot(snap, centre)
    G2.restore_at(env, snap2, centre, start, seed, ep_key=3100, rng_base=GE2.EVAL_BASE)
    h0 = B._env_state_hash(env)
    r0 = B._resource_hash(env)
    for i in range(24):
        env.step([actions[i % len(actions)], actions[(i + 1) % len(actions)]])
    return {
        "state_hash_after": B._env_state_hash(env),
        "resource_hash_after": B._resource_hash(env),
        "initial_state_hash": h0,
        "initial_resource_hash": r0,
        "reward_components": env.reward_components(),
    }


def _probe_obs(env, cond, seed, snap):
    """Reset at a fixed registered geometry and capture the agent-1 observation + substrate hashes.

    Used to assert (a) the intended field indices are zeroed, (b) all other indices are unchanged
    relative to BASE, and (c) the underlying substrate state hash is identical across conditions
    (the adapter never touches the grid).
    """
    centre, offset = G2.TRAIN_CENTRES[0], G2.D4_ODD[0]
    start = G2.start_for(centre, offset)
    snap2 = G2.translate_snapshot(snap, centre)
    obs = G2.restore_at(env, snap2, centre, start, seed, ep_key=3000, rng_base=GE2.EVAL_BASE)
    return {
        "obs_agent1": np.asarray(obs[1], dtype=np.float64).tolist(),
        "grid_state_hash": B._env_state_hash(env),
        "resource_hash": B._resource_hash(env),
        "agent_cell_fields": _agent_cell_fields(env),
        "probe_centre": list(centre), "probe_offset": list(offset),
    }


# ------------------------------------------------------------------ one (condition, seed) worker
def run_condition_seed(job):
    """Worker: evaluate the arm-B policy for one (condition, seed).  Deterministic; no training."""
    cond = job["condition"]
    seed = int(job["seed"])
    outdir = job.get("outdir")
    expected_snap = job.get("expected_snap")

    B.activate("accelerated")
    B.limit_threads(1)
    import torch
    torch.set_num_threads(1)

    t0 = time.time()
    snap, snap_h = B.build_snapshot()
    if expected_snap is not None and snap_h != expected_snap:
        raise RuntimeError(f"snapshot hash mismatch: worker {snap_h} != expected {expected_snap}")
    snap_cache = G2.build_snap_cache(snap)
    e_prim, e_gen = G2.eval_sets()

    ckpt_file = b_ckpt_path(seed)
    ckpt_file_sha = _sha256_file(ckpt_file)
    expected_ckpt = job.get("expected_ckpt_sha256")
    if expected_ckpt is not None and ckpt_file_sha != expected_ckpt:
        raise RuntimeError(f"arm-B checkpoint hash mismatch for seed {seed}: "
                           f"{ckpt_file_sha} != expected {expected_ckpt}")
    policy, ckpt = load_b_policy(seed)
    if ckpt.get("snapshot_hash") != snap_h:
        raise RuntimeError(f"arm-B checkpoint snapshot {ckpt.get('snapshot_hash')} != {snap_h}")

    env = make_condition_env(cond, seed)

    # Integrity probes (do NOT affect the eval: the sham counter is re-set after the probe).
    probe = _probe_obs(env, cond, seed, snap)
    reward_probe = forced_action_reward_probe(env, cond, seed, snap)

    # Reproduce the registered spatial-scramble schedule AFTER the probe consumed one reset.
    sham_start = None
    if cond == "SPATIAL_SHAM":
        sham_start = sham_start_for(seed)
        env._episode_index = sham_start

    with GE2._rng_guard():
        prim = eval_both(env, policy, snap_cache, seed, e_prim, ep_key_base=3000)
        gen = eval_both(env, policy, snap_cache, seed, e_gen, ep_key_base=4000)

    rec = {
        "condition": cond,
        "seed": seed,
        "arm_policy": "B",
        "checkpoint": os.path.relpath(b_ckpt_path(seed), _DIAG),
        "checkpoint_actor_hash": ckpt["agents"][0]["hashes"]["actor"],
        "checkpoint_file_sha256": ckpt_file_sha,
        "design_v2_sha256": CFG.DESIGN_SHA256,
        "protocol_version": "field_ablation_v2",
        "snapshot_hash": snap_h,
        "config_fingerprint": CKPT.config_fingerprint(),
        "zeroed_block_fields": list(cond_fields(cond)),
        "zeroed_absolute_indices": (zeroed_abs_indices(cond)
                                     if cond != "SPATIAL_SHAM" else "ALL_5_FIELDS_VIA_SHAM"),
        "sham_start_episode_index": sham_start,
        "sham_seed": (B.SHAM_BASE + seed) if cond == "SPATIAL_SHAM" else None,
        "probe": probe,
        "reward_probe": reward_probe,
        "E_prim": {"sampled": prim["sampled"], "greedy": prim["greedy"],
                   "geometries": prim["geometries"],
                   "sampled_records": prim["sampled_records"],
                   "greedy_records": prim["greedy_records"]},
        "E_gen": {"sampled": gen["sampled"], "greedy": gen["greedy"],
                  "geometries": gen["geometries"],
                  "sampled_records": gen["sampled_records"],
                  "greedy_records": gen["greedy_records"]},
        "wall_seconds": round(time.time() - t0, 2),
    }
    if outdir:
        _write_json_atomic(os.path.join(outdir, "runs", f"{cond}_seed{seed}.json"), rec)
    return rec


# ------------------------------------------------------------------ io helpers
def _write_json_atomic(path, obj):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        json.dump(obj, f, indent=2)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)


def _read_json(path):
    with open(path) as f:
        return json.load(f)


def runs_file(outdir, cond, seed):
    return os.path.join(outdir, "runs", f"{cond}_seed{int(seed)}.json")
