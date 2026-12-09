"""
phase5_env.py
=============

PHASE 5 — Incentive Alignment env.

Substrate dynamics are UNCHANGED (inherited verbatim from FaithfulMARLEnv -> the
zero-divergence port). Only the REWARD CHANNEL is varied.

STAGE-A FINDING that drives this design
---------------------------------------
On the frozen substrate, the ONLY production reward coupling to the substrate is the
recovery bonus  r += reward_recovery * M  guarded by  [A < 0.01 AND M > 0.1].
Stage-A measurement shows that gate is STRUCTURALLY UNREACHABLE in normal play: M peaks
near ~0.083 even when an agent conditions a single cell for 500 consecutive steps, so the
gate never opens (recovery = 0.000% of reward for every policy, incl. a scripted
"rest-on-memory" agent that collapses to pure harvesting).

Phase 5 therefore does NOT touch the substrate; it introduces a REACHABLE, well-specified
memory reward as a separate condition, and keeps the untouched production reward as the
control:

  baseline      : production reward only (dead recovery gate included).       [control]
  mem_incentive : + BETA * M_here * [the trace at this cell was produced by ANOTHER agent]
                  i.e. reward for occupying a memory trace you did NOT create. Reachable
                  (no dead gate), cross-agent, and cannot be self-farmed.
  coord         : mem_incentive PLUS a producer bonus — when agent j exploits a trace,
                  the agent i who deposited it (last_producer) is ALSO rewarded. This is
                  the counterfactual coordination term: joint outcome attributable to the
                  other agent's environmental modification (zero in an M-ablated twin).

Observation ablations (inherited): full / m_ablation / resource_only, plus "sham_M"
(M replaced by a deterministic position-decoupled pattern) to test whether a frozen policy
tracks GENUINE M or merely any M-shaped input.

last_producer tracks, per cell, the last agent to deposit an impulse (harvest) there.
"""

from __future__ import annotations

import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from faithful_marl_env import FaithfulMARLEnv, HARVEST  # noqa: E402

# Channel calibration (from Stage-A: a well-conditioned trace reaches M ~ 0.08;
# a harvest yields ~4-8 reward). BETA=80 -> an exploited trace pays ~6/step, comparable
# to one harvest, so the channel is economically meaningful but not overwhelming.
MDIR_BETA = 80.0
PRODUCER_BONUS = 40.0
M_SCALE = 20.0  # observation amplification of M for the "scaled" observability variant

REWARD_MODES = ("baseline", "mem_incentive", "coord")


class Phase5Env(FaithfulMARLEnv):
    def __init__(self, reward_mode="baseline", obs_mode="full",
                 mdir_beta=MDIR_BETA, producer_bonus=PRODUCER_BONUS, **kw):
        assert reward_mode in REWARD_MODES, reward_mode
        # Set state BEFORE super().__init__ (it calls reset(), which touches these).
        self.reward_mode = reward_mode
        self.obs_req = obs_mode
        self.mdir_beta = mdir_beta
        self.producer_bonus = producer_bonus
        self.last_producer = {}
        # Keep production reward_recovery (0.3) and its (dead) gate untouched in ALL modes,
        # so `baseline` == production MARL reward exactly.
        super().__init__(obs_mode="full" if obs_mode in ("sham_M", "scaled") else obs_mode, **kw)

    # ------------------------------------------------------------------
    def reset(self):
        self.last_producer = {}
        return super().reset()

    # ------------------------------------------------------------------
    def step(self, actions):
        # Reuse the proven base dynamics + production reward, then ADD the Phase-5 channel.
        obs, rewards, dones, info = super().step(actions)

        if self.reward_mode in ("mem_incentive", "coord"):
            # Individual channel: reward occupying a FOREIGN trace (cannot be self-farmed).
            for i, rec in enumerate(self.last_records):
                prod = self.last_producer.get((rec["x"], rec["y"]))
                if prod is not None and prod != i:
                    bonus = self.mdir_beta * rec["M_here"]
                    rewards[i] += bonus
                    rec["mem_incentive"] = bonus
                    rec["total"] += bonus

        if self.reward_mode == "coord":
            # Producer channel: credit the depositor when another agent exploits its trace.
            for rec in self.last_records:
                prod = self.last_producer.get((rec["x"], rec["y"]))
                if prod is not None and prod != rec["agent"]:
                    pb = self.producer_bonus * rec["M_here"]
                    rewards[prod] += pb
                    self.last_records[prod]["coord_credit"] = \
                        self.last_records[prod].get("coord_credit", 0.0) + pb
                    self.last_records[prod]["total"] += pb

        # Record impulse producers (harvest deposits a trace at the harvesting cell).
        for rec in self.last_records:
            if rec["action"] == HARVEST:
                self.last_producer[(rec["x"], rec["y"])] = rec["agent"]

        return obs, rewards, dones, info

    # ------------------------------------------------------------------
    def _block_mode(self, x, y):
        """Apply the requested observation transform to a raw state block.

        full / m_ablation / resource_only are already handled by the base `_block`
        (since those modes are passed through to the base env).  sham_M and scaled are
        implemented here on top of the full block.
        """
        b = self._block(x, y).copy()
        if self.obs_req == "sham_M":
            # deterministic pattern unrelated to substrate history
            b[1] = 0.5 * (0.5 + 0.5 * np.sin(1.7 * x + 2.3 * y))
        elif self.obs_req == "scaled":
            # amplify the M channel so a ~1e-3..1e-1 trace is within the network's input range
            b[1] = min(1.0, b[1] * M_SCALE)
        return b

    def _obs_single(self, i):
        x, y = self.pos[i]
        parts = [self._block_mode(x, y)]
        for dx, dy in ((0, -1), (0, 1), (-1, 0), (1, 0)):
            nx, ny = x + dx, y + dy
            if 0 <= nx < self.w and 0 <= ny < self.h:
                parts.append(self._block_mode(nx, ny))
            else:
                parts.append(np.zeros(6, dtype=np.float32))
        parts.append(np.array([x / max(1, self.w - 1), y / max(1, self.h - 1)], dtype=np.float32))
        return np.concatenate(parts).astype(np.float32)
