"""
multi_agent/b5_1_direct_m/b51_obs_adapter.py
============================================
B5.1 observation adapter + additive environment subclass.

WHAT THIS MODULE DOES
---------------------
1. Documents and exposes the **Direct-M observation channel**: in `obs_mode="full"` the
   receiver already observes the raw substrate memory M at its own cell and its four
   von-Neumann neighbours, inside the *actual* 32-D observation tensor (`ma_env._block_on`,
   `b[1]`).  No new observation encoding is introduced and OBS_DIM stays 32.

2. Provides `B51DirectMEnv`, an **additive subclass** of `ma_env.MATwoAgentEnv` that adds an
   optional **M-observation-only spatial scramble** (Arm C).  The scramble perturbs ONLY the M
   value reported inside the observation blocks; it never touches the substrate integration,
   the resource dynamics, or the coupling.  It reuses the SAME permutation construction as the
   existing W2 `coupling_input="shuffle"` (`phase8_stage3_env.Stage3Env.coupling_M_field`):
   a fixed layout drawn once from `coupling_shuffle_seed`, applied to the current M field.  The
   M value **multiset is preserved**; the spatial structure is destroyed.

3. Provides the factory `make_b51_env(...)` mirroring `ma_env.make_ma_env` but constructing the
   subclass, plus helpers to read the M channel out of an observation vector.

WHY THE SCRAMBLE IS APPLIED TO THE OBSERVATION PATHWAY (Arm C justification)
----------------------------------------------------------------------------
B5's registered Arm C (`coupling_input="shuffle"`) permutes the M delivered to the **W2
coupling** (the M -> resource pathway).  In B5 the receiver was `resource_only`, so that was
the only M pathway available.  In B5.1 the receiver observes M **directly**; therefore the
scientifically relevant "M-only spatial scramble" for the direct channel is a permutation of
the **observation** M channel.  Both use the identical permutation mechanism; only the
insertion point differs.  The coupling-only variant (B5's exact Arm C) is retained as a
registered secondary comparison (`b51_eval`), so the two are always reported side by side and
never conflated (§4 Arm C; §9 rule 5).

READ-ONLY w.r.t. every frozen source.
"""

from __future__ import annotations

import os
import sys
from typing import Optional, Sequence

import numpy as np

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

from b51_common import (  # noqa: E402
    _RES_SCRIPTS, _ACC, _CAL, _CAL_ML, _DIAG, _MA,
    GRID, N_AGENTS, STEPS, W2, M_OBS_INDICES, OBS_DIM, N_ACTIONS,
    ARM_A_OBS_MODE, ARM_B_OBS_MODE, scramble_seed_for,
)

import ma_env as ME  # noqa: E402


# ============================================================================
# M-channel helpers (documentation + extraction)
# ============================================================================
def obs_M_channel(obs: np.ndarray) -> np.ndarray:
    """Return the five M values (self, N, S, W, E) from a 32-D observation vector."""
    o = np.asarray(obs, dtype=np.float64).ravel()
    assert o.size == OBS_DIM, f"expected {OBS_DIM}-D obs, got {o.size}"
    return o[list(M_OBS_INDICES)]


def obs_layout() -> dict:
    """Machine-readable description of the observation tensor (for the audit/report)."""
    return {
        "obs_dim": OBS_DIM,
        "blocks": ["self", "neighbour_N", "neighbour_S", "neighbour_W", "neighbour_E"],
        "block_width": 6,
        "per_block_fields": ["activation", "memory(M)", "fieldDepth", "baseline",
                             "structuralResistance", "resource_normalised"],
        "M_indices_per_block": 1,          # b[1] within each 6-vector
        "M_global_indices": list(M_OBS_INDICES),
        "position_indices": [30, 31],
        "sender_state_present": False,     # no sender coords/action/reward/state ever encoded
    }


# ============================================================================
# additive environment subclass (M-observation scramble only)
# ============================================================================
class B51DirectMEnv(ME.MATwoAgentEnv):
    """Two-agent env with an optional M-**observation**-only spatial scramble.

    * `scramble_m_obs=False` -> byte-identical observation/dynamics to `MATwoAgentEnv`
      (the substrate integration is inherited unchanged; `_block_on` defers to the base).
    * `scramble_m_obs=True`  -> the M value reported inside every observation block is taken
      from a fixed grid-wide permutation of the current M field (multiset preserved, spatial
      structure destroyed).  The substrate, resource field, and coupling are untouched.

    This is pure observation post-processing; it cannot change the physics.
    """

    def __init__(self, *args, scramble_m_obs: bool = False, scramble_seed: int = 1, **kwargs):
        self.scramble_m_obs = bool(scramble_m_obs)
        self.scramble_seed = int(scramble_seed)
        self._scr_perm_idx: Optional[np.ndarray] = None
        self._scr_cache: Optional[np.ndarray] = None
        self._scr_cache_t = -1
        super().__init__(*args, **kwargs)

    def reset(self):
        self._scr_cache = None
        self._scr_cache_t = -1
        return super().reset()

    # ---------------------------------------------------------------- scramble
    def _scrambled_M_field(self) -> np.ndarray:
        """M field with a fixed spatial permutation applied (cached once per env step)."""
        if self._scr_cache_t == self.t and self._scr_cache is not None:
            return self._scr_cache
        real = self.real_M_field()
        if self._scr_perm_idx is None:
            rng = np.random.RandomState(self.scramble_seed)
            self._scr_perm_idx = rng.permutation(real.size)
        self._scr_cache = real.flatten()[self._scr_perm_idx].reshape(real.shape)
        self._scr_cache_t = self.t
        return self._scr_cache

    def _block_on(self, grid, x: int, y: int) -> np.ndarray:
        b = super()._block_on(grid, x, y)
        if self.scramble_m_obs and self.obs_mode == "full" and \
                0 <= x < self.w and 0 <= y < self.h:
            b[1] = np.float32(self._scrambled_M_field()[y, x])
        return b


# ============================================================================
# factory (mirrors ma_env.make_ma_env but constructs the subclass)
# ============================================================================
def make_b51_env(kind: str, seed: int = 0, *,
                 obs_mode: str = ARM_A_OBS_MODE,
                 scramble_m_obs: bool = False,
                 grid_size=GRID, n_agents: int = N_AGENTS, max_steps: int = STEPS,
                 suppress_agents: Optional[Sequence[int]] = None,
                 shadow_sender: bool = False,
                 coupling: bool = True, w2: Optional[dict] = None) -> B51DirectMEnv:
    """Construct a B5.1 environment.

    ``kind`` selects the registered substrate configuration (reusing `ma_env.ARM_SPECS`):
      * "A"  shared substrate, coupling real  (main treatment / Arm A & B architectures)
      * "B"  private substrates                (B_private control)
      * "C"  shared substrate, coupling shuffle (B5's exact coupling-only M scramble — secondary)

    Arm C of B5.1 (M-**observation** scramble) is expressed by ``kind="A"`` with
    ``scramble_m_obs=True``; that is the primary spatial-attribution control for the direct
    channel.  Pass ``obs_mode="resource_only"`` for the Arm-B (resource-only) receiver.
    """
    assert kind in ME.ARM_SPECS, f"unknown kind {kind!r}"
    assert obs_mode in ("full", "m_ablation", "resource_only"), obs_mode
    w2 = dict(W2 if w2 is None else w2)
    spec = ME.ARM_SPECS[kind]
    suppress = spec["suppress_agents"] if suppress_agents is None else tuple(suppress_agents)
    return B51DirectMEnv(
        grid_size=grid_size, n_agents=n_agents, max_steps=max_steps,
        impulse_magnitude=0.12, resource_regen_rate=0.02, harvest_yield=0.1,
        obs_mode=obs_mode, seed=seed,
        substrate_mode=spec["substrate_mode"],
        suppress_agents=suppress,
        shadow_sender=shadow_sender,
        memory_coupling=("succession_fertility" if coupling else "off"),
        coupling_kappa_cap=w2["kappa_cap"], coupling_kappa_regen=w2["kappa_regen"],
        coupling_M_ref=w2["M_ref"],
        coupling_input=spec["coupling_input"],
        scramble_m_obs=scramble_m_obs,
        scramble_seed=scramble_seed_for(seed),
    )


# ============================================================================
# selectors for the three registered arms
# ============================================================================
def arm_spec(arm: str, train_seed: int) -> dict:
    """Return the env+obs configuration for a registered B5.1 arm.

    * Arm A (direct-M):      full obs, no scramble            (substrate kind "A")
    * Arm B (resource-only): resource_only obs, no scramble   (substrate kind "A")
    * Arm C (scramble):      full obs, M-observation scramble (substrate kind "A")
    """
    if arm == "A":
        return {"obs_mode": ARM_A_OBS_MODE, "scramble_m_obs": False, "kind": "A"}
    if arm == "B":
        return {"obs_mode": ARM_B_OBS_MODE, "scramble_m_obs": False, "kind": "A"}
    if arm == "C":
        return {"obs_mode": ARM_A_OBS_MODE, "scramble_m_obs": True, "kind": "A"}
    raise ValueError(f"unknown B5.1 arm {arm!r}")


def build_env_for_arm(arm: str, seed: int, train_seed: int) -> B51DirectMEnv:
    spec = arm_spec(arm, train_seed)
    return make_b51_env(spec["kind"], seed=seed, obs_mode=spec["obs_mode"],
                        scramble_m_obs=spec["scramble_m_obs"])
