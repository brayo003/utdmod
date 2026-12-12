"""
multi_agent/b5_1_direct_m/b51_sender.py
=======================================
B5.1 sender configuration (§4; §12 "Sender configuration").

B5.1 keeps the sender **scripted** (check.txt §1, §4): the experiment isolates the
receiver's *learning* and the *environmental information transfer*, not learned sender
behaviour (that is B6).  This module just fixes and documents the sender configuration
that Arms A, B and C share, so the sender is provably identical across arms.

Sender configuration (frozen, identical across all arms)
--------------------------------------------------------
* Controller      : `ma_sender.ScriptedSender(target)` — deterministic axis-first
                    navigate-then-HARVEST (HARVEST deposits `impulse_magnitude=0.12` ext
                    + extent 1.0 at the current cell, building a localised M trace).
* Role            : agent 0 = sender, agent 1 = receiver (no role swap in the registered
                    design; both directions are handled by the campaign's role-swap flag).
* Training target : randomized per episode over the opportunity lattice (9 cells), drawn
                    deterministically from a dedicated stream (`B51_TARGET_BASE`).
* Eval target     : the fixed opportunity centre `(16,16)` (frozen B5 anchor), plus the
                    randomized lattice for held-out generality.
* Receiver action : native six-action head (HARVEST reachable); no action map.

The sender never receives receiver coordinates/actions/reward/state.  The only channel
between agents is the shared substrate (check.txt §4).
"""

from __future__ import annotations

import os
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

from b51_common import (  # noqa: E402
    CENTER, OPPORTUNITY, B51_TARGET_BASE, draw_target,
)
import ma_sender as MS  # noqa: E402

# Role assignment (frozen): agent 0 sends, agent 1 receives.
SENDER_ROLE = 0
RECEIVER_ROLE = 1

# Sender never needs an action map (it emits raw env actions) and never sees an obs.
SENDER_USES_OBS = False
SENDER_ACTION_MAP = None

# Scripted-sender identity (for provenance in checkpoints/metadata).
SENDER_IDENTITY = "ma_scripted_sender_v1"


def make_sender(target):
    """Construct the frozen scripted sender for a deposit target."""
    return MS.ScriptedSender(tuple(target))


def training_target(seed: int, ep: int):
    """Registered randomized training deposit target (deterministic, dedicated stream)."""
    return draw_target(seed, ep)


def eval_target(seed: int, ep: int, *, randomized: bool = False):
    """Evaluation deposit target.

    Default = the frozen opportunity centre `(16,16)` (B5 anchor) for comparability.
    `randomized=True` draws from the opportunity lattice (held-out generality check).
    """
    if randomized:
        return draw_target(seed, ep)
    return CENTER


def sender_config() -> dict:
    """Machine-readable sender configuration (for the config manifest / report)."""
    return {
        "identity": SENDER_IDENTITY,
        "controller": "ma_sender.ScriptedSender (navigate-then-HARVEST)",
        "sender_role": SENDER_ROLE,
        "receiver_role": RECEIVER_ROLE,
        "sender_uses_obs": SENDER_USES_OBS,
        "sender_action_map": SENDER_ACTION_MAP,
        "impulse_magnitude": 0.12,
        "extent_increment": 1.0,
        "training_target": "randomized over opportunity lattice (B51_TARGET_BASE=%d)" % B51_TARGET_BASE,
        "eval_target_default": list(CENTER),
        "opportunity_lattice": [list(c) for c in OPPORTUNITY],
        "channel": "shared substrate only (no coords/actions/reward/state/messages/trajectories)",
    }
