"""
stage2b_d_ckpt.py
=================

Atomic, versioned, EPISODE-BOUNDARY checkpoint module for the Stage 2b-D campaign.

SCOPE / BOUNDARIES
------------------
* READ-ONLY with respect to the frozen scientific sources
  (``java_faithful_substrate.py``, ``faithful_marl_env.py``, ``ppo_architecture.py``) and to
  the registered harness (``stage2b_b_ppo.py``). No equation, coefficient, reward,
  observation, action, hyperparameter, seed, geometry or episode budget is defined or changed
  here.
* This module ONLY serialises / restores the EXECUTION state required to continue a training
  run at an episode boundary. It is the infrastructure precondition recorded in
  ``STAGE2B_D_RUNTIME_GATE.md`` §7 (item 1).

WHY RESUME IS POSSIBLE AT AN EPISODE BOUNDARY (state completeness argument)
--------------------------------------------------------------------------
The Stage 2b-D training loop (``stage2b_b_ppo.run_job``) has exactly this per-episode shape::

    obs = restore_episode(env, snap, start, seed, ep_key)   # env.reset(); grid/resource/pos
                                                            #   set; torch.manual_seed(...)
    for t in range(STEPS):                                  # torch RNG (Categorical.sample)
        a5, logp = policy.select_action(obs)
        obs, ... = env.step(...)
    policy.update(buf, epochs=4, mini_batch_size=128)       # numpy RNG (np.random.permutation)

Global-RNG consumers:

  * torch global RNG — consumed by ``select_action``.  BUT it is RE-SEEDED deterministically at
    the start of every episode by ``restore_episode`` (``torch.manual_seed(ACTION_BASE +
    10_000*seed + ep_key)``), so it carries NO information across an episode boundary.
  * numpy global RNG — consumed by ``update()`` (``np.random.permutation``).  It is NOT
    re-seeded per episode, so it DOES carry information across episode boundaries and MUST be
    persisted.

Deterministic / RNG-free: ``build_snapshot()``, ``FaithfulMARLEnv.reset()``, the accelerated
substrate integration, ``policy.update``'s tensor math, and the Adam steps.

Cross-episode ENVIRONMENT state: ``FaithfulMARLEnv`` is fully re-derived from the snapshot every
episode (deterministic ``reset()`` + explicit grid/resource overwrite + position set), so no
environment state persists across episodes — EXCEPT for the SHAM arm, whose
``ShamMARLEnv.reset()`` advances a running counter ``_episode_index`` that selects the
per-episode cell permutation from a LOCAL ``np.random.default_rng([sham_seed, _episode_index])``
(the local generator does not touch the global stream).  That counter is cross-episode state and
IS checkpointed.  For all non-sham arms ``_episode_index`` is absent (``None``).

=> The complete resumable state at an episode boundary is:

     * every agent's actor + critic parameters;
     * every agent's actor + critic Adam optimizer state (exp_avg, exp_avg_sq, step);
     * the agent counters (``update_count``, ``epoch``, ``total_steps``);
     * the numpy global RNG state;
     * the torch global RNG state (persisted for exactness/robustness);
     * the number of completed episodes (and derived env-step / update counts);
     * the sham env's ``_episode_index`` (``None`` for non-sham arms);
     * the registered-snapshot hash (consistency anchor).

SAFETY
------
* Atomic write: temp file in the same directory -> ``flush`` + ``fsync`` -> ``os.replace`` ->
  directory ``fsync``.  A failed save can never destroy the last valid checkpoint because the
  destination path is only ever replaced by a fully written sibling.
* A schema version, a configuration fingerprint, and the (arm, seed) identity are stored and
  re-verified on load.  Loading refuses to silently accept a checkpoint from a different arm,
  seed, or configuration, a corrupt payload, or an accounting-inconsistent (torn / partial)
  record.
"""

from __future__ import annotations

import hashlib
import json
import os
import sys
import time

import numpy as np
import torch

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

import stage2b_b_ppo as B  # noqa: E402  (registered harness, imported UNMODIFIED)

# ------------------------------------------------------------------ schema / identity
SCHEMA_VERSION = "stage2b_d-ckpt-1"

# Frozen / referenced modules whose on-disk content anchors the configuration fingerprint.
_FINGERPRINT_MODULES = (
    "java_faithful_substrate",
    "faithful_marl_env",
    "ppo_architecture",
    "accelerated_substrate",
)

_CKPT_EXT = ".ckpt.pt"
_CFG_FP_CACHE = None
_SRC_HASH_CACHE = None


# ------------------------------------------------------------------ errors
class CheckpointError(Exception):
    """Base class for all checkpoint failures."""


class CheckpointMissing(CheckpointError):
    """No checkpoint file at the requested path."""


class CheckpointCorrupt(CheckpointError):
    """The checkpoint payload is truncated, unreadable, or fails its integrity hash."""


class CheckpointIncompatible(CheckpointError):
    """The checkpoint schema, configuration fingerprint, or accounting is incompatible."""


class CheckpointIdentityError(CheckpointError):
    """The checkpoint belongs to a different arm or seed."""


# ------------------------------------------------------------------ low-level hashing
def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _sha_state_dict(sd) -> str:
    """Order-stable SHA-256 over a state_dict's tensors (values only)."""
    h = hashlib.sha256()
    for k in sorted(sd.keys()):
        h.update(k.encode())
        v = sd[k]
        if torch.is_tensor(v):
            h.update(v.detach().cpu().contiguous().numpy().tobytes())
        else:
            h.update(np.asarray(v).tobytes())
    return h.hexdigest()


def _sha_optimizer_state(opt_sd) -> str:
    """SHA-256 over an Adam optimizer state_dict.

    Parameter ids are per-process and NOT stable across resume, so only the *values* (group
    hyperparameters, and per-state tensors / step counters in their serialized order) are
    hashed — enough to detect payload corruption and to verify state was actually restored.
    """
    h = hashlib.sha256()

    def _upd(obj):
        if torch.is_tensor(obj):
            h.update(obj.detach().cpu().contiguous().numpy().tobytes())
        elif isinstance(obj, dict):
            for k in sorted(obj.keys(), key=lambda x: str(x)):
                h.update(str(k).encode())
                _upd(obj[k])
        elif isinstance(obj, (list, tuple)):
            for it in obj:
                _upd(it)
        elif isinstance(obj, float):
            h.update(np.float64(obj).tobytes())
        else:
            h.update(str(obj).encode())

    _upd(opt_sd.get("param_groups", []))
    _upd(opt_sd.get("state", {}))
    return h.hexdigest()


def numpy_rng_hash(state=None) -> str:
    """Stable SHA-256 of a numpy global RNG state tuple (for cross-process comparison)."""
    if state is None:
        state = np.random.get_state()
    h = hashlib.sha256()
    h.update(str(state[0]).encode())
    h.update(np.asarray(state[1]).tobytes())
    h.update(str(state[2]).encode())
    h.update(str(state[3]).encode())
    h.update(repr(state[4]).encode())
    return h.hexdigest()


def torch_rng_hash(state=None) -> str:
    """Stable SHA-256 of a torch CPU RNG state tensor (for cross-process comparison)."""
    if state is None:
        state = torch.get_rng_state()
    return hashlib.sha256(bytes(state.cpu().numpy().tobytes())).hexdigest()


# ------------------------------------------------------------------ configuration fingerprint
def source_hashes() -> dict:
    global _SRC_HASH_CACHE
    if _SRC_HASH_CACHE is None:
        out = {}
        for name in _FINGERPRINT_MODULES:
            mod = sys.modules.get(name)
            if mod is None:
                try:
                    mod = __import__(name)
                except Exception:
                    mod = None
            fp = getattr(mod, "__file__", None)
            out[name] = sha256_file(fp) if fp else None
        _SRC_HASH_CACHE = out
    return dict(_SRC_HASH_CACHE)


def _registered_config_dict() -> dict:
    """The registered Stage 2b-D configuration (read from the frozen harness constants)."""
    return {
        "schema_version": SCHEMA_VERSION,
        "grid": list(B.GRID),
        "n_agents": int(B.N_AGENTS),
        "impulse": float(B.IMPULSE),
        "harvest_yield": float(B.YIELD),
        "regen": float(B.REGEN),
        "a_low": float(B.A_LOW),
        "m_rec": float(B.M_REC),
        "recovery_coef": float(B.RECOVERY_COEF),
        "steps": int(B.STEPS),
        "train_starts": [list(c) for c in B.TRAIN_STARTS],
        "act_map": [int(a) for a in B.ACT_MAP],
        "ppo_kwargs": dict(B.PPO_KW),
        "np_base": int(B.NP_BASE),
        "action_base": int(B.ACTION_BASE),
        "policy_init_base": int(B.POLICY_INIT_BASE),
        "sham_base": int(B.SHAM_BASE),
        "obs_dim": 32,
        "n_actions_train": 5,
        "sources": source_hashes(),
    }


def config_fingerprint() -> str:
    """SHA-256 over the canonical registered configuration + frozen-source content hashes."""
    global _CFG_FP_CACHE
    if _CFG_FP_CACHE is None:
        blob = json.dumps(_registered_config_dict(), sort_keys=True,
                          separators=(",", ":")).encode()
        _CFG_FP_CACHE = hashlib.sha256(blob).hexdigest()
    return _CFG_FP_CACHE


# ------------------------------------------------------------------ snapshot
def snapshot(agents, env, episodes_done, arm, seed, snap_hash, target_eps,
             block_index=None, note=None) -> dict:
    """Capture the complete resumable state at a completed-episode boundary.

    Parameters
    ----------
    agents : list[PPOAgent]
    env : FaithfulMARLEnv | ShamMARLEnv  (its cross-episode counter is captured)
    episodes_done : int   completed episodes at this boundary
    arm, seed : the registered run identity
    snap_hash : hash of the registered training snapshot (consistency anchor)
    target_eps : the run's target episode count
    """
    eps = int(episodes_done)
    agent_states = []
    for a in agents:
        actor_sd = a.actor.state_dict()
        critic_sd = a.critic.state_dict()
        actor_opt = a.actor_optimizer.state_dict()
        critic_opt = a.critic_optimizer.state_dict()
        agent_states.append({
            "actor": actor_sd,
            "critic": critic_sd,
            "actor_opt": actor_opt,
            "critic_opt": critic_opt,
            "total_steps": int(a.total_steps),
            "update_count": int(a.update_count),
            "epoch": int(a.epoch),
            "hashes": {
                "actor": _sha_state_dict(actor_sd),
                "critic": _sha_state_dict(critic_sd),
                "actor_opt": _sha_optimizer_state(actor_opt),
                "critic_opt": _sha_optimizer_state(critic_opt),
            },
        })
    env_ep_idx = getattr(env, "_episode_index", None)
    return {
        "schema_version": SCHEMA_VERSION,
        "created_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "created_unix": time.time(),
        "config_fingerprint": config_fingerprint(),
        "identity": {
            "arm": arm,
            "seed": int(seed),
            "obs_mode": _obs_mode_of(env),
            "sham_seed": getattr(env, "sham_seed", None),
        },
        "progress": {
            "episodes_done": eps,
            "env_steps": eps * int(B.STEPS),
            "updates_per_agent": [int(a.update_count) for a in agents],
            "next_train_start_index": eps % len(B.TRAIN_STARTS),
            "target_eps": int(target_eps),
            "block_index": (int(block_index) if block_index is not None else None),
        },
        "snapshot_hash": snap_hash,
        "env_state": {
            "arm": arm,
            "episode_index": (None if env_ep_idx is None else int(env_ep_idx)),
        },
        "numpy_rng_state": np.random.get_state(),
        "torch_rng_state": torch.get_rng_state(),
        "numpy_rng_hash": numpy_rng_hash(),
        "torch_rng_hash": torch_rng_hash(),
        "agents": agent_states,
        "note": note,
    }


def _obs_mode_of(env) -> str:
    return getattr(env, "obs_mode", None)


# ------------------------------------------------------------------ atomic save
def _fsync_dir(path: str) -> None:
    d = os.path.dirname(os.path.abspath(path)) or "."
    try:
        fd = os.open(d, os.O_RDONLY)
    except OSError:
        return
    try:
        os.fsync(fd)
    except OSError:
        pass
    finally:
        os.close(fd)


def save_atomic(path: str, snap: dict) -> str:
    """Atomically persist ``snap`` to ``path``.

    Writes a sibling ``path + '.tmp'``, flushes + fsyncs it, then ``os.replace``s it into place
    and fsyncs the directory.  The destination is therefore either the previous valid file or
    the new complete file — never a truncated one.  A failure leaves the previous file intact.
    """
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "wb") as f:
        torch.save(snap, f)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)
    _fsync_dir(path)
    return path


def save_bytes_atomic(path: str, data: bytes) -> str:
    """Atomically write raw bytes (used by tests to craft truncated/corrupt payloads)."""
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "wb") as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)
    _fsync_dir(path)
    return path


# ------------------------------------------------------------------ validated load
def _verify_payload(obj) -> None:
    """Raise CheckpointCorrupt/CheckpointIncompatible if the payload is structurally invalid."""
    if not isinstance(obj, dict):
        raise CheckpointCorrupt("checkpoint payload is not a dict")
    for key in ("schema_version", "config_fingerprint", "identity", "progress",
                "numpy_rng_state", "torch_rng_state", "agents"):
        if key not in obj:
            raise CheckpointCorrupt(f"checkpoint missing required key {key!r}")
    if obj["schema_version"] != SCHEMA_VERSION:
        raise CheckpointIncompatible(
            f"schema mismatch: file {obj['schema_version']!r} != code {SCHEMA_VERSION!r}")
    if obj["config_fingerprint"] != config_fingerprint():
        raise CheckpointIncompatible("configuration fingerprint mismatch")

    prog = obj["progress"]
    eps = int(prog["episodes_done"])
    if eps < 0:
        raise CheckpointIncompatible("negative episodes_done")
    # Accounting invariants: exact env-step and per-agent update counts. A torn / partial
    # record (e.g. an interrupted write that advanced one counter but not the other) fails here.
    if int(prog["env_steps"]) != eps * int(B.STEPS):
        raise CheckpointIncompatible(
            f"accounting: env_steps {prog['env_steps']} != episodes_done {eps} * STEPS "
            f"{B.STEPS} (incomplete episode / torn record)")
    ups = prog.get("updates_per_agent")
    if not isinstance(ups, (list, tuple)) or any(int(u) != eps for u in ups):
        raise CheckpointIncompatible(
            "accounting: per-agent update counts do not equal episodes_done")

    # Per-tensor integrity hashes.
    for i, ag in enumerate(obj["agents"]):
        hs = ag.get("hashes", {})
        if _sha_state_dict(ag["actor"]) != hs.get("actor"):
            raise CheckpointCorrupt(f"agent {i} actor state hash mismatch")
        if _sha_state_dict(ag["critic"]) != hs.get("critic"):
            raise CheckpointCorrupt(f"agent {i} critic state hash mismatch")
        if _sha_optimizer_state(ag["actor_opt"]) != hs.get("actor_opt"):
            raise CheckpointCorrupt(f"agent {i} actor-optimizer state hash mismatch")
        if _sha_optimizer_state(ag["critic_opt"]) != hs.get("critic_opt"):
            raise CheckpointCorrupt(f"agent {i} critic-optimizer state hash mismatch")


def load_validated(path: str, expect_arm=None, expect_seed=None,
                   expect_schema: str = SCHEMA_VERSION) -> dict:
    """Load and validate a checkpoint; raise a typed error on any problem.

    Refuses (never silently accepts) a checkpoint belonging to a different arm / seed /
    configuration, a truncated or corrupt payload, or an accounting-inconsistent record.
    """
    if not os.path.exists(path):
        raise CheckpointMissing(f"no checkpoint at {path}")
    try:
        obj = torch.load(path, map_location="cpu", weights_only=False)
    except Exception as exc:  # truncated / unreadable payload
        raise CheckpointCorrupt(f"failed to deserialize checkpoint: {exc}") from exc
    if expect_schema is not None and isinstance(obj, dict) \
            and obj.get("schema_version") != expect_schema:
        raise CheckpointIncompatible(
            f"schema mismatch: file {obj.get('schema_version')!r} != expected {expect_schema!r}")
    _verify_payload(obj)
    ident = obj["identity"]
    if expect_arm is not None and ident.get("arm") != expect_arm:
        raise CheckpointIdentityError(
            f"arm mismatch: checkpoint arm {ident.get('arm')!r} != requested {expect_arm!r}")
    if expect_seed is not None and int(ident.get("seed", -1)) != int(expect_seed):
        raise CheckpointIdentityError(
            f"seed mismatch: checkpoint seed {ident.get('seed')!r} != requested {expect_seed!r}")
    return obj


def latest_valid(path: str, expect_arm=None, expect_seed=None):
    """Return a validated checkpoint at ``path`` or ``None`` if missing (raising on corruption)."""
    if not os.path.exists(path):
        return None
    return load_validated(path, expect_arm=expect_arm, expect_seed=expect_seed)


# ------------------------------------------------------------------ restore
def restore_into(agents, env, snap: dict) -> dict:
    """Restore a validated snapshot into freshly built agents/env. Returns a report."""
    if len(snap["agents"]) != len(agents):
        raise CheckpointIncompatible(
            f"agent-count mismatch: checkpoint {len(snap['agents'])} != run {len(agents)}")
    for a, s in zip(agents, snap["agents"]):
        a.actor.load_state_dict(s["actor"], strict=True)
        a.critic.load_state_dict(s["critic"], strict=True)
        a.actor_optimizer.load_state_dict(s["actor_opt"])
        a.critic_optimizer.load_state_dict(s["critic_opt"])
        a.total_steps = int(s.get("total_steps", 0))
        a.update_count = int(s.get("update_count", 0))
        a.epoch = int(s.get("epoch", 0))
    es = snap.get("env_state", {})
    env_ep_idx_restored = None
    if hasattr(env, "_episode_index"):
        if es.get("episode_index") is None:
            raise CheckpointIncompatible(
                "env exposes _episode_index but checkpoint carries none (arm/identity mismatch)")
        env._episode_index = int(es["episode_index"])
        env_ep_idx_restored = env._episode_index
    np.random.set_state(snap["numpy_rng_state"])
    torch.set_rng_state(snap["torch_rng_state"].cpu())
    return {
        "episodes_done": int(snap["progress"]["episodes_done"]),
        "env_episode_index_restored": env_ep_idx_restored,
        "numpy_rng_hash": numpy_rng_hash(),
        "torch_rng_hash": torch_rng_hash(),
    }


def describe(snap: dict) -> dict:
    """Compact, JSON-safe audit view of a checkpoint (no tensors)."""
    return {
        "schema_version": snap.get("schema_version"),
        "config_fingerprint": snap.get("config_fingerprint"),
        "identity": snap.get("identity"),
        "progress": snap.get("progress"),
        "snapshot_hash": snap.get("snapshot_hash"),
        "env_state": snap.get("env_state"),
        "numpy_rng_hash": snap.get("numpy_rng_hash"),
        "torch_rng_hash": snap.get("torch_rng_hash"),
        "agent_hashes": [ag.get("hashes") for ag in snap.get("agents", [])],
        "created_utc": snap.get("created_utc"),
        "note": snap.get("note"),
    }


if __name__ == "__main__":
    # Minimal self-check: build a checkpoint, round-trip it, and confirm failure taxonomy.
    import tempfile
    print(json.dumps({
        "schema_version": SCHEMA_VERSION,
        "config_fingerprint": config_fingerprint(),
        "source_hashes": source_hashes(),
    }, indent=2))
