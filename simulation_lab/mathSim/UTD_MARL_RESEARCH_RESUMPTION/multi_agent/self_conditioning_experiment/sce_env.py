"""
sce_env.py
==========
Isolated experimental environment for the Self-Conditioning & Sender-Attribution
experiment (spec: check.txt, PHASE 1).

ADDITIVE and READ-ONLY w.r.t. every frozen production source.  `SCEnv` is a subclass of
the production `b51_obs_adapter.B51DirectMEnv` (itself `ma_env.MATwoAgentEnv` ->
`phase8_stage3_env.Stage3Env` -> `faithful_marl_env.FaithfulMARLEnv`).  All substrate
evolution still goes through the frozen `java_faithful_substrate` / accelerated `AccelGrid`
`integrate`.  Nothing in production is edited.

Two INDEPENDENT switches (spec 1.1, 1.2)
----------------------------------------
deposition_mode ∈ {"baseline", "yield_dependent"}
    baseline         : production behaviour — HARVEST deposits `impulse_magnitude`
                       unconditionally (independent of yield).
    yield_dependent  : the deposited impulse is made proportional to the ACTUAL harvested
                       resource yield:
                           deposited_impulse = impulse_magnitude * (yield / harvest_yield)
                       A zero-yield harvest deposits NOTHING (no impulse, no extent block),
                       so it can create no trace.  The extent ledger (block count, which
                       feeds the bounded monotone `extentE` accumulator) is recorded as 1.0
                       for any POSITIVE-yield deposit; only the impulse magnitude is scaled
                       (spec 1.1 speaks only of the deposited impulse).  This is the sole
                       production impulse source on the HARVEST path, so no other legitimate
                       deposition mechanism is altered.

recovery_mode ∈ {"existing", "self_excluded"}
    existing         : production behaviour — r_recovery = reward_recovery * M when the local
                       gate is open (A < 0.01 and M > 0.1).
    self_excluded    : an agent's recovery reward excludes the part of M attributable to its
                       OWN substrate contributions.  Attribute via a MATCHED COUNTERFACTUAL
                       realised inside the environment: alongside the shared grid we maintain,
                       per agent i, a "self-suppressed" shadow grid evolved from the SAME
                       initial state with the SAME action stream but with agent i's own
                       impulses withheld.  Then
                           self_attributable_recovery(i) =
                               reward_recovery * max(0, M_shared - M_{-i})
                           r_recovery_SE(i) = r_recovery_full(i) - self_attributable_recovery(i)
                       which is algebraically `reward_recovery * min(M_shared, M_{-i})` when the
                       gate is open (clamped to [0, r_recovery_full]).

    LIMITATION (spec 1.2): the substrate is nonlinear and spatially coupled, so M_{-i} is the
    counterfactual field — NOT a decomposition of the shared field into additive per-agent
    parts.  Any single-agent "share" is only defined via this matched-difference construction.
    Exact additive attribution is impossible under the existing nonlinear evolution; we do not
    claim it.  The counterfactual preserves receiver action sequence, movement, occupancy,
    resource depletion and timing because ONE action stream drives both grids.

BASELINE equivalence
--------------------
`SCEnv` with both switches at their defaults executes the same arithmetic as
`MATwoAgentEnv.step`; the Phase-2 equivalence test requires bit-identical fields, resources,
positions, rewards and termination against the production env.
"""
from __future__ import annotations

from typing import Optional, Sequence

import numpy as np

import sce_common as S                     # noqa: F401  (installs sys.path, activates backend)
import ma_env as ME                        # noqa: E402
import b51_obs_adapter as OA               # noqa: E402
from phase8_stage3_env import g_saturating  # noqa: E402
from faithful_marl_env import (            # noqa: E402
    HARVEST, REST, MOVE_N, MOVE_S, MOVE_E, MOVE_W, MOVE_DELTA,
)

AccelGrid = ME.AccelGrid                   # same grid class production uses


class SCEnv(OA.B51DirectMEnv):
    """Production two-agent env + the two experiment switches.  Defaults == production."""

    def __init__(self, *args,
                 deposition_mode: str = "baseline",
                 recovery_mode: str = "existing",
                 **kwargs):
        assert deposition_mode in S.DEPOSITION_MODES, deposition_mode
        assert recovery_mode in S.RECOVERY_MODES, recovery_mode
        self.deposition_mode = deposition_mode
        self.recovery_mode = recovery_mode
        self._self_excl: Optional[list] = None   # per-agent self-suppressed shadow grids
        super().__init__(*args, **kwargs)

    # ------------------------------------------------------------------ lifecycle
    def reset(self):
        self._self_excl = None
        return super().reset()

    @property
    def is_baseline(self) -> bool:
        return (self.deposition_mode == "baseline" and self.recovery_mode == "existing")

    def _ensure_self_excl(self) -> None:
        """Materialise per-agent self-suppressed shadow grids from the current shared state."""
        if self._self_excl is None:
            self._self_excl = [
                AccelGrid.from_states(list(self.grid.coords), self.grid.p,
                                      {k: v.copy() for k, v in self.grid.states.items()})
                for _ in range(self.n_agents)
            ]

    def self_suppressed_M(self, i: int) -> Optional[float]:
        """M at agent i's current cell in the self-suppressed counterfactual (None if inactive)."""
        if self._self_excl is None:
            return None
        x, y = self.pos[i]
        return float(self._self_excl[i].states[(x, y)].memory)

    # ------------------------------------------------------------------ step
    def step(self, actions: Sequence[int]):
        assert self.substrate_mode == "shared", \
            "SCE switches are defined for the shared-substrate configuration only"
        w, h = self.w, self.h
        dep_yield = (self.deposition_mode == "yield_dependent")
        rec_self_excl = (self.recovery_mode == "self_excluded")

        # 1) simultaneous movement (collision -> stay put).        [identical to base]
        proposed = {}
        for i, a in enumerate(actions):
            x, y = self.pos[i]
            if a in MOVE_DELTA:
                dx, dy = MOVE_DELTA[a]
                proposed[i] = (max(0, min(w - 1, x + dx)), max(0, min(h - 1, y + dy)))
            else:
                proposed[i] = (x, y)
        counts = {}
        for p in proposed.values():
            counts[p] = counts.get(p, 0) + 1
        for i in range(self.n_agents):
            if counts[proposed[i]] == 1:
                self.pos[i] = proposed[i]

        # 2) harvest: deplete resource, accumulate per-agent impulse. [SWITCH: deposition]
        ext = [{} for _ in range(self.n_agents)]
        imp = [{} for _ in range(self.n_agents)]
        yields = [0.0] * self.n_agents
        for i, a in enumerate(actions):
            if a == HARVEST:
                x, y = self.pos[i]
                yv = min(self.harvest_yield, float(self.resource[y, x]))
                self.resource[y, x] -= yv
                yields[i] = yv
                if i not in self._suppress:            # Arm D2: withhold sender impulse
                    if dep_yield:
                        if yv > 0.0:                   # zero yield -> no deposit at all
                            frac = yv / self.harvest_yield
                            ext[i][(x, y)] = ext[i].get((x, y), 0.0) \
                                + self.impulse_magnitude * frac
                            imp[i][(x, y)] = imp[i].get((x, y), 0.0) + 1.0
                    else:
                        ext[i][(x, y)] = ext[i].get((x, y), 0.0) + self.impulse_magnitude
                        imp[i][(x, y)] = imp[i].get((x, y), 0.0) + 1.0

        # 3) capture pre-step D per agent.                          [identical to base]
        pre_D = []
        for i in range(self.n_agents):
            x, y = self.pos[i]
            pre_D.append(self.grid.states[(x, y)].fieldDepth)

        # 4) integrate shared substrate (once).                     [identical to base]
        #    Self-exclusion shadows must clone the PRE-integration shared state, so they are
        #    materialised BEFORE the shared integrate and then advanced with E_{-i} below.
        if rec_self_excl:
            self._ensure_self_excl()
        E = {}
        B = {}
        for i in range(self.n_agents):
            if i in self._suppress:
                continue
            for k, v in ext[i].items():
                E[k] = E.get(k, 0.0) + v
            for k, v in imp[i].items():
                B[k] = B.get(k, 0.0) + v
        self.grid.integrate(lambda p: E.get(p, 0.0), lambda p: B.get(p, 0.0))
        self._integrate_shadow(ext[0])

        # 4b) [SWITCH: recovery] self-suppressed shadow grids M_{-i} (agent i's own deposit removed).
        if rec_self_excl:
            for i in range(self.n_agents):
                Ei, Bi = {}, {}
                for j in range(self.n_agents):
                    if j == i or j in self._suppress:
                        continue
                    for k, v in ext[j].items():
                        Ei[k] = Ei.get(k, 0.0) + v
                    for k, v in imp[j].items():
                        Bi[k] = Bi.get(k, 0.0) + v
                gi = self._self_excl[i]
                gi.integrate(lambda p, Ei=Ei: Ei.get(p, 0.0),
                             lambda p, Bi=Bi: Bi.get(p, 0.0))

        # 5) regenerate resources, with optional W2 coupling.       [identical to base]
        if self.coupling_active:
            m_eff = self._coupling_m_eff()
            gg = g_saturating(m_eff, self.coupling_M_ref)
            cap_boost = 1.0 + self.coupling_kappa_cap * gg
            regen_boost = 1.0 + self.coupling_kappa_regen * gg
        else:
            cap_boost = np.ones((h, w))
            regen_boost = np.ones((h, w))
        for yy in range(h):
            for xx in range(w):
                a_here, d_here = self._regeneration_state(xx, yy)
                inh = 1.0 / (1.0 + a_here + d_here)
                cap = self.initial_resource * cap_boost[yy, xx]
                add = self.resource_regen_rate * inh * regen_boost[yy, xx]
                self.resource[yy, xx] = min(cap, self.resource[yy, xx] + add)

        # 6) rewards (production structure, unchanged across arms). [SWITCH: recovery]
        rewards = [0.0] * self.n_agents
        records = []
        for i, a in enumerate(actions):
            x, y = self.pos[i]
            st = self.grid.states[(x, y)]
            r_survival = self.reward_survival
            r_harvest = self.reward_resource * yields[i] if a == HARVEST else 0.0
            r_degrade = self.reward_degradation * max(0.0, st.fieldDepth - pre_D[i])
            eligible = (st.activation < 0.01 and st.memory > 0.1)
            r_full = self.reward_recovery * st.memory if eligible else 0.0
            if rec_self_excl:
                m_minus_i = float(self._self_excl[i].states[(x, y)].memory)
                self_attr = self.reward_recovery * max(0.0, float(st.memory) - m_minus_i) \
                    if eligible else 0.0
            else:
                m_minus_i = None
                self_attr = 0.0
            r_recovery = r_full - self_attr
            r = r_survival + r_harvest + r_degrade + r_recovery
            rewards[i] = r
            records.append({
                "agent": i, "action": int(a), "x": x, "y": y,
                "harvest": float(r_harvest), "degradation": float(r_degrade),
                "recovery": float(r_recovery), "survival": float(r_survival),
                "total": float(r), "yield": float(yields[i]),
                "res_here": float(self.resource[y, x]),
                "M_here": float(st.memory), "A_here": float(st.activation),
                "recovery_eligible": bool(eligible),
                "recovery_full": float(r_full),
                "self_attributable_recovery": float(self_attr),
                "M_without_self": (None if m_minus_i is None else float(m_minus_i)),
            })
        self.last_records = records

        self.t += 1
        done = self.t >= self.max_steps
        return self._obs_all(), rewards, [done] * self.n_agents, {}


# ============================================================================
# factory
# ============================================================================
def make_sce_env(condition: str, seed: int = 0, *,
                 obs_mode: str = "full",
                 scramble_m_obs: bool = False,
                 suppress_agents: Optional[Sequence[int]] = None,
                 shadow_sender: bool = False,
                 coupling: bool = True, w2: Optional[dict] = None,
                 grid_size=S.GRID, n_agents: int = S.N_AGENTS, max_steps: int = S.STEPS) -> SCEnv:
    """Construct the isolated experimental env for one of the four registered conditions.

    The substrate/spec configuration is identical to the production Arm-A env
    (`b51_obs_adapter.make_b51_env("A", ...)`); only the two SCE switches differ.  Pass
    `suppress_agents=(0,)` to suppress the sender's deposition (ARM B of Phase 3).
    """
    dep_mode, rec_mode = S.condition_switches(condition)
    w2 = dict(S.W2 if w2 is None else w2)
    spec = ME.ARM_SPECS["A"]                      # shared substrate, coupling real
    suppress = spec["suppress_agents"] if suppress_agents is None else tuple(suppress_agents)
    return SCEnv(
        grid_size=grid_size, n_agents=n_agents, max_steps=max_steps,
        impulse_magnitude=0.12, resource_regen_rate=0.02, harvest_yield=0.1,
        obs_mode=obs_mode, seed=seed,
        substrate_mode="shared",
        suppress_agents=suppress,
        shadow_sender=shadow_sender,
        memory_coupling=("succession_fertility" if coupling else "off"),
        coupling_kappa_cap=w2["kappa_cap"], coupling_kappa_regen=w2["kappa_regen"],
        coupling_M_ref=w2["M_ref"], coupling_input=spec["coupling_input"],
        scramble_m_obs=scramble_m_obs,
        scramble_seed=S.C.scramble_seed_for(seed),
        deposition_mode=dep_mode, recovery_mode=rec_mode,
    )
