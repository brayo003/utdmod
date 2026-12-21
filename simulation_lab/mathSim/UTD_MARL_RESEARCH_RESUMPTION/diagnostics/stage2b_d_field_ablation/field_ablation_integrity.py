"""
field_ablation_integrity.py (V2)
================================

Integrity / validation utilities for the Stage 2b-D per-field observation-ablation V2 design.

V2 changes (see FIELD_ABLATION_DESIGN_AUDIT.md):
* Protected source hashes are computed from **explicit repository paths** (not ``sys.modules``),
  eliminating the previous null hashes for the Gate-2 runner/campaign modules.
* Checkpoint and unit validation use the explicit V2 manifest in
  ``FIELD_ABLATION_DESIGN_V2.json``; never null when the file exists.
* Observation / substrate / reward probes are run across every policy seed (when invoked by the
  V2 pre-flight), not only seed 0.
* A dataset validator checks every unit for condition semantics, field masking, substrate
  invariance, reward invariance, checkpoint identity, evaluation geometries, coverage and
  duplicates.  A failed invariant prevents a dataset from being accepted.

Nothing here trains, modifies checkpoints, or writes into legacy artifact directories.
"""
from __future__ import annotations

import hashlib
import json
import os
import sys

import numpy as np

_HERE = os.path.dirname(os.path.abspath(__file__))
_DIAG = os.path.dirname(_HERE)
for _p in (_HERE, _DIAG):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import field_ablation_config_v2 as CFG  # noqa: E402
import field_ablation_lib as L         # noqa: E402

# Backwards-compatible expected anchors (kept as a literal dict as before).
PROTECTED = {
    name: (os.path.basename(rel["relpath"]), rel["sha256"])
    for name, rel in CFG.PROTECTED_SOURCE_ANCHORS.items()
}


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def protected_source_hashes():
    """Hash every protected source by explicit path (never via sys.modules)."""
    out = {}
    for name, rec in CFG.PROTECTED_SOURCE_ANCHORS.items():
        rel = rec["relpath"]
        expected = rec["sha256"]
        path = os.path.join(CFG.ROOT, rel)
        if not os.path.exists(path):
            out[name] = {"path": path, "relpath": rel, "sha256": None,
                         "expected": expected, "match": False,
                         "reason": "missing"}
            continue
        h = sha256_file(path)
        out[name] = {"path": path, "relpath": rel, "sha256": h, "expected": expected,
                     "match": bool(h == expected)}
    return out


def field_ablation_source_hashes():
    """Hash the V2 implementation/config files themselves (change detection)."""
    out = {}
    for rel in CFG.FIELD_ABLATION_SOURCE_FILES:
        path = os.path.join(CFG.ROOT, rel)
        if not os.path.exists(path):
            out[rel] = {"path": path, "sha256": None, "exists": False}
        else:
            out[rel] = {"path": path, "sha256": sha256_file(path), "exists": True}
    out["design_config"] = {
        "path": CFG.DESIGN_PATH,
        "sha256": CFG.DESIGN_SHA256,
        "exists": True,
    }
    return out


def _load_ckpt_meta(path):
    """Return (exists, file_sha256, snapshot_hash, config_fingerprint, arm, seed,
    actor_hash, env_state, episodes_done) from a checkpoint, or diagnostic error fields."""
    info = {"path": path, "exists": os.path.exists(path)}
    if not info["exists"]:
        info.update({"file_sha256": None, "error": "missing_checkpoint"})
        return info
    info["file_sha256"] = sha256_file(path)
    try:
        import torch
        ckpt = torch.load(path, map_location="cpu", weights_only=False)
        ident = ckpt.get("identity", {})
        info.update({
            "snapshot_hash": ckpt.get("snapshot_hash"),
            "config_fingerprint": ckpt.get("config_fingerprint"),
            "arm": ident.get("arm"),
            "seed": ident.get("seed"),
            "actor_hash": ckpt.get("agents", [{}])[0].get("hashes", {}).get("actor"),
            "env_state": ckpt.get("env_state"),
            "episodes_done": ckpt.get("progress", {}).get("episodes_done"),
        })
    except Exception as exc:  # pragma: no cover
        info["error"] = f"checkpoint_load_failed: {exc!r}"
    return info


def checkpoint_hashes(seeds=(0, 1, 2, 3, 4, 5)):
    """Legacy-compatible B/C checkpoint hashes for the given seeds (no file modification)."""
    out = {}
    for seed in seeds:
        for arm in ("B", "C"):
            p = L.b_ckpt_path(seed) if arm == "B" else L.c_ckpt_path(seed)
            out[f"arm{arm}_seed{seed}"] = {
                "path": p,
                "sha256": (sha256_file(p) if os.path.exists(p) else None),
                "exists": os.path.exists(p),
            }
    return out


def checkpoint_manifest_v2(seeds=None, load_actor_hash=True):
    """Build the V2 checkpoint manifest with expected vs actual hashes.

    Existing files always get a non-null actual SHA-256.  Fresh seeds whose checkpoints are not
    trained yet are reported explicitly as ``PENDING_TRAINING`` (not silently invented).
    """
    seeds = list(seeds or CFG.SEEDS)
    out = {}
    for s in seeds:
        s = int(s)
        rec = CFG.checkpoint_record(s)
        path = CFG.checkpoint_path(s)
        entry = {
            "seed": s,
            "path": path,
            "relpath": rec.get("relpath"),
            "expected_sha256": rec.get("sha256"),
            "status_expected": rec.get("status"),
        }
        if os.path.exists(path):
            entry["exists"] = True
            entry["file_sha256"] = sha256_file(path)
            entry["expected_match"] = (rec.get("sha256") is None
                                       or entry["file_sha256"] == rec.get("sha256"))
            if load_actor_hash:
                meta = _load_ckpt_meta(path)
                entry.update({
                    "snapshot_hash": meta.get("snapshot_hash"),
                    "config_fingerprint": meta.get("config_fingerprint"),
                    "arm": meta.get("arm"),
                    "checkpoint_seed": meta.get("seed"),
                    "actor_hash": meta.get("actor_hash"),
                    "episodes_done": meta.get("episodes_done"),
                    "env_state": meta.get("env_state"),
                    "load_error": meta.get("error"),
                })
        else:
            entry["exists"] = False
            entry["file_sha256"] = None
            entry["expected_match"] = None
            entry["status_actual"] = "PENDING_TRAINING"
        out[str(s)] = entry
    return out


def verify_legacy_arm_c_anchor():
    """Verify all six legacy arm-C checkpoints store episode_index == 501 at 500 episodes."""
    out = {"expected_episode_index": CFG.SHAM_START_EPISODE_INDEX, "per_seed": {}}
    ok = True
    for s in CFG.CHECKPOINT_MANIFEST["legacy_arm_c"].keys():
        rec = CFG.CHECKPOINT_MANIFEST["legacy_arm_c"][str(s)]
        p = os.path.join(CFG.ROOT, rec["relpath"])
        entry = {"path": p, "expected_file_sha256": rec["sha256"]}
        if not os.path.exists(p):
            entry.update({"exists": False, "ok": False})
            ok = False
            out["per_seed"][str(s)] = entry
            continue
        meta = _load_ckpt_meta(p)
        idx = (meta.get("env_state") or {}).get("episode_index")
        entry.update({
            "exists": True,
            "file_sha256": meta.get("file_sha256"),
            "file_hash_match": meta.get("file_sha256") == rec["sha256"],
            "episode_index": idx,
            "episodes_done": meta.get("episodes_done"),
            "matches_expected": bool(idx == CFG.SHAM_START_EPISODE_INDEX),
        })
        entry["ok"] = bool(entry["file_hash_match"] and entry["matches_expected"])
        ok = ok and entry["ok"]
        out["per_seed"][str(s)] = entry
    out["all_ok"] = bool(ok)
    return out


# ------------------------------------------------------------------ adapter assertions
def _vec(obs_list):
    return np.asarray(obs_list, dtype=np.float64)


def adapter_assertions(snap, seed=0):
    """Run observation / substrate / reward assertions across every condition for one seed."""
    probes = {}
    reward_probes = {}
    for cond in CFG.CONDITIONS:
        env = L.make_condition_env(cond, seed)
        probes[cond] = L._probe_obs(env, cond, seed, snap)
        reward_probes[cond] = L.forced_action_reward_probe(env, cond, seed, snap)

    base = _vec(probes["BASE"]["obs_agent1"])
    obs_checks = {}
    all_obs_ok = True
    for cond in CFG.CONDITIONS:
        v = _vec(probes[cond]["obs_agent1"])
        exp = CFG.expected_zero_indices(cond)
        rec = {"expected_zero_indices": (list(exp) if exp is not None else "SHAM"),
               "len_ok": bool(len(v) == len(base) == 32)}
        if cond == "SPATIAL_SHAM":
            res_pos_ok = bool(np.array_equal(
                v[list(CFG.ABS_RESOURCE_IDX) + list(CFG.ABS_POS_IDX)],
                base[list(CFG.ABS_RESOURCE_IDX) + list(CFG.ABS_POS_IDX)]))
            env = L.make_condition_env(cond, seed)
            truth = env.field_maps(permuted=False)
            sham = env.field_maps(permuted=True)
            margins_ok = bool(all(np.array_equal(np.sort(truth[k].ravel()),
                                                 np.sort(sham[k].ravel()))
                                  for k in range(5)))
            rec.update({"res_pos_identical_to_base": res_pos_ok,
                        "sham_marginals_exact": margins_ok})
            rec["pass"] = bool(rec["len_ok"] and res_pos_ok and margins_ok)
        else:
            exp_set = set(exp)
            zeroed_ok = bool(all(abs(v[i]) == 0.0 for i in exp_set))
            others = [i for i in range(32) if i not in exp_set]
            others_ok = bool(np.array_equal(v[others], base[others]))
            rec.update({"intended_indices_zeroed": zeroed_ok,
                        "all_other_indices_identical_to_base": others_ok,
                        "base_is_identity": (cond == "BASE"),
                        "pass": bool(rec["len_ok"] and zeroed_ok and others_ok)})
        obs_checks[cond] = rec
        all_obs_ok = all_obs_ok and rec["pass"]

    ghashes = {c: probes[c]["grid_state_hash"] for c in CFG.CONDITIONS}
    rhashes = {c: probes[c]["resource_hash"] for c in CFG.CONDITIONS}
    cells = {c: probes[c]["agent_cell_fields"] for c in CFG.CONDITIONS}
    grid_ok = len(set(ghashes.values())) == 1
    res_ok = len(set(rhashes.values())) == 1
    cell_ok = all(cells[c] == cells["BASE"] for c in CFG.CONDITIONS)
    substrate_ok = bool(grid_ok and res_ok and cell_ok)

    rw_hashes = {c: reward_probes[c]["state_hash_after"] for c in CFG.CONDITIONS}
    rw_rhash = {c: reward_probes[c]["resource_hash_after"] for c in CFG.CONDITIONS}
    rw_comp = {c: reward_probes[c]["reward_components"] for c in CFG.CONDITIONS}
    reward_ok = bool(len(set(rw_hashes.values())) == 1
                     and len(set(rw_rhash.values())) == 1
                     and all(rw_comp[c] == rw_comp["BASE"] for c in CFG.CONDITIONS))

    return {
        "observation_intervention": {"per_condition": obs_checks, "all_pass": bool(all_obs_ok)},
        "substrate_invariance": {
            "grid_state_hash": ghashes, "resource_hash": rhashes,
            "grid_hash_identical_all_conditions": bool(grid_ok),
            "resource_hash_identical_all_conditions": bool(res_ok),
            "agent_cell_fields_identical_all_conditions": bool(cell_ok),
            "all_pass": substrate_ok,
        },
        "reward_integrity": {
            "forced_action_state_hash_after": rw_hashes,
            "forced_action_resource_hash_after": rw_rhash,
            "forced_action_reward_components": rw_comp,
            "state_hash_identical_all_conditions": bool(len(set(rw_hashes.values())) == 1),
            "resource_hash_identical_all_conditions": bool(len(set(rw_rhash.values())) == 1),
            "reward_components_identical_all_conditions": bool(
                all(rw_comp[c] == rw_comp["BASE"] for c in CFG.CONDITIONS)),
            "all_pass": reward_ok,
        },
        "all_pass": bool(all_obs_ok and substrate_ok and reward_ok),
        "probe_seed": int(seed),
    }


def multi_seed_adapter_assertions(snap, seeds=None):
    """Run full 8-condition probes for every registered V2 policy seed."""
    seeds = list(seeds or CFG.SEEDS)
    per_seed = {}
    all_ok = True
    for s in seeds:
        res = adapter_assertions(snap, seed=int(s))
        per_seed[str(int(s))] = res
        all_ok = all_ok and bool(res["all_pass"])
    return {"seeds": [int(s) for s in seeds], "per_seed": per_seed, "all_pass": bool(all_ok)}


# ------------------------------------------------------------------ dataset validation
REQUIRED_UNIT_FIELDS = (
    "condition", "seed", "arm_policy", "checkpoint_actor_hash",
    "snapshot_hash", "config_fingerprint", "zeroed_block_fields",
    "zeroed_absolute_indices", "probe", "reward_probe",
    "E_prim", "E_gen",
)


def _num(x):
    return isinstance(x, (int, float)) and np.isfinite(float(x))


def _validate_unit_structure(rec, cond, seed, expected_prim, expected_gen,
                             manifest, allow_legacy_missing_sha):
    """Validate one unit's identity, metadata, geometry and probes. Returns list[str] errors."""
    errs = []
    for k in REQUIRED_UNIT_FIELDS:
        if k not in rec:
            errs.append(f"missing_field:{k}")
    if rec.get("condition") != cond:
        errs.append(f"condition_mismatch:{rec.get('condition')}!={cond}")
    try:
        if int(rec.get("seed", -1)) != int(seed):
            errs.append(f"seed_mismatch:{rec.get('seed')}!={seed}")
    except Exception:
        errs.append("seed_mismatch:unparseable")
    if rec.get("arm_policy") != "B":
        errs.append(f"arm_policy_mismatch:{rec.get('arm_policy')}")
    if rec.get("snapshot_hash") != CFG.SNAPSHOT_HASH:
        errs.append(f"snapshot_hash_mismatch:{rec.get('snapshot_hash')}")
    if rec.get("config_fingerprint") != CFG.CONFIG_FINGERPRINT:
        errs.append(f"config_fingerprint_mismatch:{rec.get('config_fingerprint')}")
    if rec.get("zeroed_block_fields") != list(CFG.expected_zero_fields(cond)):
        errs.append("zeroed_block_fields_mismatch")
    exp_abs = CFG.expected_zero_indices(cond)
    if cond == "SPATIAL_SHAM":
        if rec.get("zeroed_absolute_indices") != "ALL_5_FIELDS_VIA_SHAM":
            errs.append("zeroed_absolute_indices_mismatch")
    else:
        if rec.get("zeroed_absolute_indices") != list(exp_abs or ()):
            errs.append("zeroed_absolute_indices_mismatch")

    # checkpoint identity / file hash
    actor_hash = rec.get("checkpoint_actor_hash")
    if not actor_hash:
        errs.append("missing_checkpoint_actor_hash")
    if manifest is not None:
        me = manifest.get(str(int(seed)))
        if me is None:
            errs.append("checkpoint_manifest_missing_seed")
        else:
            exp_actor = me.get("actor_hash")
            if exp_actor is not None and actor_hash and actor_hash != exp_actor:
                errs.append("checkpoint_actor_hash_mismatch")
            exp_file = me.get("file_sha256") or me.get("sha256")
            got_file = rec.get("checkpoint_file_sha256")
            if got_file is None:
                if not allow_legacy_missing_sha:
                    errs.append("missing_checkpoint_file_sha256")
            elif exp_file is not None and got_file != exp_file:
                errs.append("checkpoint_file_sha256_mismatch")
            if me.get("exists") is False:
                errs.append("checkpoint_missing")

    # evaluation geometry + outcome
    ep = rec.get("E_prim")
    eg = rec.get("E_gen")
    if not isinstance(ep, dict) or not isinstance(eg, dict):
        errs.append("missing_evaluation_sets")
    else:
        if expected_prim is not None:
            try:
                if ep.get("geometries") != expected_prim:
                    errs.append("E_prim_geometry_mismatch")
            except Exception:
                errs.append("E_prim_geometry_mismatch")
        if expected_gen is not None:
            try:
                if eg.get("geometries") != expected_gen:
                    errs.append("E_gen_geometry_mismatch")
            except Exception:
                errs.append("E_gen_geometry_mismatch")
        rec_mean = (ep.get("sampled") or {}).get("recovery_mean")
        if not _num(rec_mean):
            errs.append("missing_E_prim_sampled_recovery_mean")
        for mode in ("sampled", "greedy"):
            if not isinstance((ep.get(mode) or {}).get("recovery_mean"), (int, float)):
                errs.append(f"missing_E_prim_{mode}_summary")
            if not isinstance((eg.get(mode) or {}).get("recovery_mean"), (int, float)):
                errs.append(f"missing_E_gen_{mode}_summary")

    # probe structure
    probe = rec.get("probe")
    if not isinstance(probe, dict):
        errs.append("missing_probe")
    else:
        obs = probe.get("obs_agent1")
        try:
            arr = np.asarray(obs, dtype=np.float64)
            if arr.shape != (32,):
                errs.append("probe_obs_shape_invalid")
            if not np.all(np.isfinite(arr)):
                errs.append("probe_obs_nonfinite")
        except Exception:
            errs.append("probe_obs_unparseable")
        if not probe.get("grid_state_hash"):
            errs.append("missing_probe_grid_state_hash")
        if not probe.get("resource_hash"):
            errs.append("missing_probe_resource_hash")
    rp = rec.get("reward_probe")
    if not isinstance(rp, dict):
        errs.append("missing_reward_probe")
    else:
        for k in ("state_hash_after", "resource_hash_after", "reward_components"):
            if rp.get(k) is None:
                errs.append(f"missing_reward_probe_{k}")
    return errs


def validate_dataset_units(units, seeds=None, conditions=None,
                           expected_prim=None, expected_gen=None,
                           checkpoint_manifest=None,
                           allow_legacy_missing_sha=True):
    """Validate a list of unit records as a dataset.

    Returns a dict with:
      ``ok`` (no integrity errors), ``integrity_errors``, ``missing_units``,
      ``duplicate_units``, ``per_unit_errors``, ``checks`` (per invariant).
    Missing units are reported separately from integrity failures (design §5: missing =>
    INCONCLUSIVE; failed invariant => INTEGRITY_FAILURE).
    """
    seeds = [int(s) for s in (seeds if seeds is not None else CFG.SEEDS)]
    conditions = list(conditions if conditions is not None else CFG.CONDITIONS)
    if not isinstance(units, list):
        units = list(units.values()) if isinstance(units, dict) else list(units)

    duplicate_units = []
    seen = {}
    ordered = []
    for rec in units:
        key = (rec.get("condition"), int(rec.get("seed", -1)) if str(rec.get("seed", "")).lstrip("-").isdigit() else rec.get("seed"))
        if key in seen:
            duplicate_units.append(f"{key[0]}_seed{key[1]}")
            continue
        seen[key] = rec
        ordered.append(rec)

    missing = []
    index = {}
    for s in seeds:
        for c in conditions:
            if (c, s) not in seen:
                missing.append(f"{c}_seed{s}")
            else:
                index[(c, s)] = seen[(c, s)]
    for key in seen:
        if key[0] not in conditions or key[1] not in seeds:
            duplicate_units.append(f"unexpected:{key[0]}_seed{key[1]}")

    per_unit_errors = {}
    for (c, s), rec in index.items():
        errs = _validate_unit_structure(
            rec, c, s, expected_prim, expected_gen, checkpoint_manifest,
            allow_legacy_missing_sha=allow_legacy_missing_sha)
        if errs:
            per_unit_errors[f"{c}_seed{s}"] = errs

    cross_errors = []
    # Cross-condition checks per seed
    for s in seeds:
        present = {c: index[(c, s)] for c in conditions if (c, s) in index}
        if "BASE" not in present:
            continue
        base = present["BASE"]
        bprobe = base.get("probe") or {}
        try:
            bobs = np.asarray(bprobe.get("obs_agent1"), dtype=np.float64)
        except Exception:
            bobs = None
        bgrid = bprobe.get("grid_state_hash")
        bres = bprobe.get("resource_hash")
        brp = base.get("reward_probe") or {}
        for c, rec in present.items():
            if c == "BASE":
                continue
            probe = rec.get("probe") or {}
            try:
                obs = np.asarray(probe.get("obs_agent1"), dtype=np.float64)
            except Exception:
                obs = None
            if obs is None or bobs is None or obs.shape != (32,) or bobs.shape != (32,):
                cross_errors.append(f"{c}_seed{s}:probe_obs_uncomparable")
            elif c == "SPATIAL_SHAM":
                keep = list(CFG.ABS_RESOURCE_IDX) + list(CFG.ABS_POS_IDX)
                if not np.array_equal(obs[keep], bobs[keep]):
                    cross_errors.append(f"{c}_seed{s}:sham_res_pos_changed")
            else:
                exp = set(CFG.expected_zero_indices(c) or ())
                if any(abs(obs[i]) != 0.0 for i in exp):
                    cross_errors.append(f"{c}_seed{s}:intended_indices_not_zero")
                others = [i for i in range(32) if i not in exp]
                if not np.array_equal(obs[others], bobs[others]):
                    cross_errors.append(f"{c}_seed{s}:other_indices_changed")
            if probe.get("grid_state_hash") != bgrid:
                cross_errors.append(f"{c}_seed{s}:substrate_grid_changed")
            if probe.get("resource_hash") != bres:
                cross_errors.append(f"{c}_seed{s}:substrate_resource_changed")
            acf_b = bprobe.get("agent_cell_fields")
            acf_c = probe.get("agent_cell_fields")
            if acf_b is not None and acf_c is not None and acf_b != acf_c:
                cross_errors.append(f"{c}_seed{s}:agent_cell_fields_changed")
            rp = rec.get("reward_probe") or {}
            for k in ("state_hash_after", "resource_hash_after", "reward_components"):
                if rp.get(k) != brp.get(k):
                    cross_errors.append(f"{c}_seed{s}:reward_relevant_{k}_changed")

    integrity_errors = ([f"duplicate_unit:{x}" for x in duplicate_units]
                        + cross_errors
                        + [f"{u}:{e}" for u, errs in per_unit_errors.items() for e in errs])
    return {
        "ok": len(integrity_errors) == 0,
        "integrity_errors": integrity_errors,
        "missing_units": missing,
        "duplicate_units": duplicate_units,
        "per_unit_errors": per_unit_errors,
        "checks": {
            "checkpoint_identity": not any(
                "checkpoint" in e for errs in per_unit_errors.values() for e in errs),
            "observation_masking": not any(
                ("intended_indices_not_zero" in e or "other_indices_changed" in e
                 or "sham_res_pos_changed" in e or "zeroed_" in e) for e in integrity_errors),
            "substrate_invariance": not any(
                ("substrate_" in e or "agent_cell_fields_changed" in e) for e in integrity_errors),
            "reward_integrity": not any("reward_relevant_" in e for e in integrity_errors),
            "geometry_match": not any(
                ("geometry_mismatch" in e) for e in integrity_errors),
            "metadata_fingerprints": not any(
                ("snapshot_hash_mismatch" in e or "config_fingerprint_mismatch" in e)
                for e in integrity_errors),
            "coverage_complete": len(missing) == 0 and len(duplicate_units) == 0,
        },
    }


def load_unit_files(paths):
    """Load unit JSON files from explicit paths (read-only)."""
    out = []
    for p in paths:
        with open(p) as f:
            out.append(json.load(f))
    return out


def _default_eval_geometries():
    import stage2b_d_gate2_common as G2
    prim, gen = G2.eval_sets()
    return ([[list(c), list(o)] for (c, o) in prim],
            [[list(c), list(o)] for (c, o) in gen])


def check_legacy_units_v2():
    """Automated compatibility check for the nine existing historical units (read-only)."""
    expected_prim, expected_gen = _default_eval_geometries()
    manifest = {}
    for s in CFG.LEGACY_SEEDS:
        meta = _load_ckpt_meta(CFG.checkpoint_path(s))
        manifest[str(s)] = {
            "exists": meta.get("exists"),
            "file_sha256": meta.get("file_sha256"),
            "actor_hash": meta.get("actor_hash"),
            "expected_sha256": CFG.CHECKPOINT_MANIFEST["legacy_arm_b"][str(s)]["sha256"],
            "checkpoint_actor_snapshot": meta.get("snapshot_hash"),
            "config_fingerprint": meta.get("config_fingerprint"),
        }
    units = []
    per_unit = {}
    for key, rec in CFG.LEGACY_UNIT_MANIFEST.items():
        cond, seed_s = key.rsplit("_seed", 1)
        seed = int(seed_s)
        path = os.path.join(_HERE, rec["path"])
        entry = {"path": path, "condition": cond, "seed": seed, "reusable": False,
                 "reasons": []}
        if not os.path.exists(path):
            entry["reasons"].append("missing_file")
            per_unit[key] = entry
            continue
        fsha = sha256_file(path)
        entry["file_sha256"] = fsha
        exp_sha = CFG.LEGACY_UNIT_SHA256.get(key)
        entry["expected_file_sha256"] = exp_sha
        if exp_sha is not None and fsha != exp_sha:
            entry["reasons"].append("file_sha256_mismatch")
        try:
            with open(path) as f:
                unit = json.load(f)
        except Exception as exc:
            entry["reasons"].append(f"unparseable:{exc!r}")
            per_unit[key] = entry
            continue
        units.append(unit)
        errs = _validate_unit_structure(unit, cond, seed, expected_prim, expected_gen,
                                        manifest, allow_legacy_missing_sha=True)
        entry["structure_errors"] = errs
        entry["reasons"].extend(errs)
        # legacy extra checks: actor snapshot/config match
        cm = manifest.get(str(seed), {})
        if cm.get("checkpoint_actor_snapshot") != CFG.SNAPSHOT_HASH:
            entry["reasons"].append("checkpoint_snapshot_mismatch")
        if cm.get("config_fingerprint") != CFG.CONFIG_FINGERPRINT:
            entry["reasons"].append("checkpoint_config_fingerprint_mismatch")
        entry["reusable"] = len(entry["reasons"]) == 0
        per_unit[key] = entry

    # cross-check BASE vs A_ZERO probes for seeds that have both legacy units
    cross = {}
    by_key = {(c, s): rec for rec in units
              for c, s in [(rec.get("condition"), int(rec.get("seed", -1)))]}
    for s in CFG.LEGACY_SEEDS:
        pair = {}
        for c in ("BASE", "A_ZERO"):
            if (c, s) in by_key:
                pair[c] = by_key[(c, s)]
        if len(pair) == 2:
            ok, details = _cross_check_pair(pair["BASE"], pair["A_ZERO"], "A_ZERO", s)
            cross[str(s)] = {"ok": ok, "details": details}
            if not ok:
                for c in ("BASE", "A_ZERO"):
                    key = f"{c}_seed{s}"
                    per_unit[key]["reasons"].extend(details)
                    per_unit[key]["reusable"] = False
        else:
            cross[str(s)] = {"ok": None, "details": ["single_condition_only"]}

    return {
        "all_reusable": all(v["reusable"] for v in per_unit.values()),
        "n_units": len(per_unit),
        "n_reusable": sum(1 for v in per_unit.values() if v["reusable"]),
        "per_unit": per_unit,
        "cross_checks": cross,
        "expected_eval_geometries": {"E_prim": expected_prim, "E_gen": expected_gen},
        "checkpoint_manifest_used": manifest,
    }


def _cross_check_pair(base, other, other_cond, seed):
    details = []
    bprobe = base.get("probe") or {}
    oprobe = other.get("probe") or {}
    try:
        bobs = np.asarray(bprobe.get("obs_agent1"), dtype=np.float64)
        oobs = np.asarray(oprobe.get("obs_agent1"), dtype=np.float64)
        exp = set(CFG.expected_zero_indices(other_cond) or ())
        if any(abs(oobs[i]) != 0.0 for i in exp):
            details.append(f"legacy_A_zero_seed{seed}:intended_indices_not_zero")
        others = [i for i in range(32) if i not in exp]
        if not np.array_equal(oobs[others], bobs[others]):
            details.append(f"legacy_A_zero_seed{seed}:other_indices_changed")
    except Exception:
        details.append(f"legacy_A_zero_seed{seed}:obs_uncomparable")
    if bprobe.get("grid_state_hash") != oprobe.get("grid_state_hash"):
        details.append(f"legacy_A_zero_seed{seed}:substrate_grid_changed")
    if bprobe.get("resource_hash") != oprobe.get("resource_hash"):
        details.append(f"legacy_A_zero_seed{seed}:substrate_resource_changed")
    brp = base.get("reward_probe") or {}
    orp = other.get("reward_probe") or {}
    for k in ("state_hash_after", "resource_hash_after", "reward_components"):
        if brp.get(k) != orp.get(k):
            details.append(f"legacy_A_zero_seed{seed}:reward_relevant_{k}_changed")
    return (len(details) == 0), details


def main(argv=None):
    import argparse
    ap = argparse.ArgumentParser(description="Per-field ablation V2 integrity pre-flight")
    ap.add_argument("--out", default=CFG.V2_PREFLIGHT_PATH)
    ap.add_argument("--seeds", default=",".join(str(s) for s in CFG.SEEDS))
    args = ap.parse_args(argv)

    import stage2b_b_ppo as B
    B.activate("accelerated")
    B.limit_threads(1)
    snap, snap_h = B.build_snapshot()
    seeds = [int(x) for x in args.seeds.split(",") if x.strip() != ""]
    res = {
        "snapshot_hash": snap_h,
        "snapshot_hash_matches_design": snap_h == CFG.SNAPSHOT_HASH,
        "design_config": CFG.DESIGN_PATH,
        "design_config_sha256": CFG.DESIGN_SHA256,
        "protected_sources": protected_source_hashes(),
        "field_ablation_sources": field_ablation_source_hashes(),
        "checkpoints": checkpoint_manifest_v2(seeds),
        "sham_anchor": verify_legacy_arm_c_anchor(),
        "adapter_assertions": multi_seed_adapter_assertions(snap, seeds=seeds),
    }
    res["all_existing_sources_match"] = bool(
        all(v.get("match") for v in res["protected_sources"].values()))
    res["adapter_assertions_all_pass"] = bool(res["adapter_assertions"]["all_pass"])
    res["sham_anchor_all_ok"] = bool(res["sham_anchor"]["all_ok"])
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    _write_json_atomic(args.out, res)
    print(json.dumps({
        "snapshot_hash": snap_h,
        "protected_sources_all_match": res["all_existing_sources_match"],
        "adapter_assertions_all_pass": res["adapter_assertions_all_pass"],
        "sham_anchor_all_ok": res["sham_anchor_all_ok"],
        "n_seeds_probed": len(seeds),
        "out": args.out,
    }, indent=2))
    return 0 if res["all_existing_sources_match"] and res["adapter_assertions_all_pass"] and res["sham_anchor_all_ok"] else 1


def _write_json_atomic(path, obj):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        json.dump(obj, f, indent=2)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)


if __name__ == "__main__":
    sys.exit(main())
