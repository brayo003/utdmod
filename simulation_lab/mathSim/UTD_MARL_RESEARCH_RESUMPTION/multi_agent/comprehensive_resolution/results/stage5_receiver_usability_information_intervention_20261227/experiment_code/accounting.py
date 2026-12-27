"""Explicit per-step event accounting for receiver target-harvest metrics.

All predicates are evaluated independently from raw per-step arrays or event
records.  No metric is inferred from another; in particular discovery,
occupancy, target usability, HARVEST selection, harvest-at-target reward and
harvest-away reward are kept distinct.
"""
from __future__ import annotations

from typing import Any, Dict, Iterable, List, Sequence

import numpy as np

HARVEST = 0
MOVE_ACTIONS = (2, 3, 4, 5)


def is_usable(A: float, M: float) -> bool:
    return bool(float(A) < 0.01 and float(M) > 0.1)


def account_trace(
    *,
    target: Sequence[int],
    pre_positions: np.ndarray,
    post_positions: np.ndarray,
    actions: np.ndarray,
    pre_target_usable: np.ndarray,
    post_target_usable: np.ndarray,
    pre_target_A: np.ndarray,
    pre_target_M: np.ndarray,
    post_target_A: np.ndarray,
    post_target_M: np.ndarray,
    harvest_original: np.ndarray,
    harvest_credited: np.ndarray,
    reward_objective: np.ndarray | None = None,
    reward_original: np.ndarray | None = None,
    recovery_reward: np.ndarray | None = None,
    survival_reward: np.ndarray | None = None,
    degradation_reward: np.ndarray | None = None,
    shaping_reward: np.ndarray | None = None,
) -> Dict[str, Any]:
    """Compute event counts/rewards from an explicit per-step trace."""
    target = np.asarray(target, dtype=int)
    pre_pos = np.asarray(pre_positions, dtype=int)
    post_pos = np.asarray(post_positions, dtype=int)
    act = np.asarray(actions, dtype=int)
    n = len(act)
    pre_tu = np.asarray(pre_target_usable, dtype=bool)
    post_tu = np.asarray(post_target_usable, dtype=bool)
    pre_A = np.asarray(pre_target_A, dtype=float)
    pre_M = np.asarray(pre_target_M, dtype=float)
    post_A = np.asarray(post_target_A, dtype=float)
    post_M = np.asarray(post_target_M, dtype=float)
    h_orig = np.asarray(harvest_original, dtype=float)
    h_cred = np.asarray(harvest_credited, dtype=float)

    at_target_pre = (pre_pos[:, 0] == target[0]) & (pre_pos[:, 1] == target[1])
    at_target_post = (post_pos[:, 0] == target[0]) & (post_pos[:, 1] == target[1])
    harvest_selected = (act == HARVEST)

    usable_pre = pre_tu
    usable_post = post_tu
    # Recompute predicates from A/M to catch inconsistent inputs.
    recomputed_pre_tu = (pre_A < 0.01) & (pre_M > 0.1)
    recomputed_post_tu = (post_A < 0.01) & (post_M > 0.1)

    occupancy_pre = at_target_pre
    occupancy_post = at_target_post
    usable_occ_pre = at_target_pre & usable_pre
    unusable_occ_pre = at_target_pre & (~usable_pre)
    usable_occ_post = at_target_post & usable_post
    unusable_occ_post = at_target_post & (~usable_post)

    discovery_post = usable_occ_post
    discovery_pre = usable_occ_pre

    hat_pre = harvest_selected & at_target_pre
    hat_post = harvest_selected & at_target_post
    hat_usable_pre = harvest_selected & at_target_pre & usable_pre
    hat_unusable_pre = harvest_selected & at_target_pre & (~usable_pre)
    hat_usable_post = harvest_selected & at_target_post & usable_post
    hat_unusable_post = harvest_selected & at_target_post & (~usable_post)
    harvest_away_pre = harvest_selected & (~at_target_pre)
    harvest_away_post = harvest_selected & (~at_target_post)

    out: Dict[str, Any] = {
        "steps": int(n),
        "predicate_consistency": {
            "pre_usable_flag_matches_A_M": bool(np.array_equal(usable_pre, recomputed_pre_tu)),
            "post_usable_flag_matches_A_M": bool(np.array_equal(usable_post, recomputed_post_tu)),
        },
        "counts": {
            "harvest_selected_steps": int(harvest_selected.sum()),
            "harvest_selected_rate_all_steps": float(harvest_selected.mean()) if n else None,
            "occupancy_pre_steps": int(occupancy_pre.sum()),
            "occupancy_post_steps": int(occupancy_post.sum()),
            "usable_target_occupancy_pre_steps": int(usable_occ_pre.sum()),
            "unusable_target_occupancy_pre_steps": int(unusable_occ_pre.sum()),
            "usable_target_occupancy_post_steps": int(usable_occ_post.sum()),
            "unusable_target_occupancy_post_steps": int(unusable_occ_post.sum()),
            "target_usable_pre_steps": int(usable_pre.sum()),
            "target_usable_post_steps": int(usable_post.sum()),
            "discovery_post_steps": int(discovery_post.sum()),
            "discovery_pre_steps": int(discovery_pre.sum()),
            "discovered_post_episode": bool(discovery_post.any()),
            "discovered_pre_episode": bool(discovery_pre.any()),
            "harvest_at_target_pre_steps": int(hat_pre.sum()),
            "harvest_at_target_post_steps": int(hat_post.sum()),
            "harvest_at_usable_target_pre_steps": int(hat_usable_pre.sum()),
            "harvest_at_unusable_target_pre_steps": int(hat_unusable_pre.sum()),
            "harvest_at_usable_target_post_steps": int(hat_usable_post.sum()),
            "harvest_at_unusable_target_post_steps": int(hat_unusable_post.sum()),
            "harvest_away_pre_steps": int(harvest_away_pre.sum()),
            "harvest_away_post_steps": int(harvest_away_post.sum()),
            "moves_attempted_steps": int(np.isin(act, MOVE_ACTIONS).sum()),
        },
        "harvest_action_rates": {
            "at_usable_target_pre_harvest_rate": (
                float(hat_usable_pre.sum() / usable_occ_pre.sum())
                if usable_occ_pre.sum() > 0 else None),
            "at_usable_target_pre_harvest_denominator_steps": int(usable_occ_pre.sum()),
            "at_unusable_target_pre_harvest_rate": (
                float(hat_unusable_pre.sum() / unusable_occ_pre.sum())
                if unusable_occ_pre.sum() > 0 else None),
            "at_unusable_target_pre_harvest_denominator_steps": int(unusable_occ_pre.sum()),
            "at_target_pre_harvest_rate": (
                float(hat_pre.sum() / occupancy_pre.sum())
                if occupancy_pre.sum() > 0 else None),
            "at_target_pre_harvest_denominator_steps": int(occupancy_pre.sum()),
            "at_usable_target_post_harvest_rate": (
                float(hat_usable_post.sum() / usable_occ_post.sum())
                if usable_occ_post.sum() > 0 else None),
            "at_usable_target_post_harvest_denominator_steps": int(usable_occ_post.sum()),
        },
        "rewards": {
            "harvest_at_target_credited_reward": float(h_cred[hat_post].sum()),
            "harvest_at_target_original_reward": float(h_orig[hat_post].sum()),
            "harvest_at_usable_target_pre_credited_reward": float(h_cred[hat_usable_pre].sum()),
            "harvest_at_usable_target_pre_original_reward": float(h_orig[hat_usable_pre].sum()),
            "harvest_at_unusable_target_pre_credited_reward": float(h_cred[hat_unusable_pre].sum()),
            "harvest_at_unusable_target_pre_original_reward": float(h_orig[hat_unusable_pre].sum()),
            "harvest_at_usable_target_post_credited_reward": float(h_cred[hat_usable_post].sum()),
            "harvest_at_unusable_target_post_credited_reward": float(h_cred[hat_unusable_post].sum()),
            "reward_from_harvesting_elsewhere_credited": float(h_cred[harvest_away_post].sum()),
            "reward_from_harvesting_elsewhere_original": float(h_orig[harvest_away_post].sum()),
            "total_harvest_original": float(h_orig.sum()),
            "total_harvest_credited": float(h_cred.sum()),
        },
    }
    if reward_objective is not None:
        out["rewards"]["reward_objective_total"] = float(np.asarray(reward_objective, dtype=float).sum())
    if reward_original is not None:
        out["rewards"]["reward_original_total"] = float(np.asarray(reward_original, dtype=float).sum())
    if recovery_reward is not None:
        out["rewards"]["recovery_reward_total"] = float(np.asarray(recovery_reward, dtype=float).sum())
    if survival_reward is not None:
        out["rewards"]["survival_reward_total"] = float(np.asarray(survival_reward, dtype=float).sum())
    if degradation_reward is not None:
        out["rewards"]["degradation_reward_total"] = float(np.asarray(degradation_reward, dtype=float).sum())
    if shaping_reward is not None:
        out["rewards"]["shaping_reward_total"] = float(np.asarray(shaping_reward, dtype=float).sum())
    return out


def account_event_records(records: Iterable[Dict[str, Any]], target: Sequence[int]) -> Dict[str, Any]:
    """Account from an explicit list of per-step event dictionaries."""
    rows: List[Dict[str, Any]] = list(records)
    target = tuple(int(x) for x in target)
    n = len(rows)
    pre_pos = np.array([r["pre_pos_r"] for r in rows], dtype=int) if n else np.zeros((0, 2), dtype=int)
    post_pos = np.array([r["post_pos_r"] for r in rows], dtype=int) if n else np.zeros((0, 2), dtype=int)
    actions = np.array([r["receiver_action"] for r in rows], dtype=int) if n else np.zeros(0, dtype=int)
    pre_tu = np.array([
        r.get("pre_target_usable", is_usable(r["target_pre"][0], r["target_pre"][1]))
        for r in rows
    ], dtype=bool) if n else np.zeros(0, dtype=bool)
    post_tu = np.array([
        r.get("target_usable_post", r.get("target_usable", is_usable(r["target_post"][0], r["target_post"][1])))
        for r in rows
    ], dtype=bool) if n else np.zeros(0, dtype=bool)
    pre_A = np.array([r["target_pre"][0] for r in rows], dtype=float) if n else np.zeros(0)
    pre_M = np.array([r["target_pre"][1] for r in rows], dtype=float) if n else np.zeros(0)
    post_A = np.array([r["target_post"][0] for r in rows], dtype=float) if n else np.zeros(0)
    post_M = np.array([r["target_post"][1] for r in rows], dtype=float) if n else np.zeros(0)
    h_orig = np.array([float(r.get("harvest_original", 0.0)) for r in rows], dtype=float) if n else np.zeros(0)
    h_cred = np.array([float(r.get("harvest_credited", 0.0)) for r in rows], dtype=float) if n else np.zeros(0)
    return account_trace(
        target=target, pre_positions=pre_pos, post_positions=post_pos,
        actions=actions, pre_target_usable=pre_tu, post_target_usable=post_tu,
        pre_target_A=pre_A, pre_target_M=pre_M,
        post_target_A=post_A, post_target_M=post_M,
        harvest_original=h_orig, harvest_credited=h_cred,
    )
