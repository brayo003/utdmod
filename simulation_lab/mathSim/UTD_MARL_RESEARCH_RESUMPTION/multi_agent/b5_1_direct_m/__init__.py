"""
multi_agent/b5_1_direct_m
=========================
B5.1 — **Direct-M Information Channel and Receiver-Learning Correction Experiment**
(governing document: `check.txt`, CODEX TASK: B5.1).

This package is **purely additive**.  It never edits the frozen harness, the accelerated
substrate, the numerics, the threading/Numba configuration, the frozen B5 checkpoints, or
the B5 campaign records.  Everything it needs is imported read-only.

Stage boundary (check.txt §11)
-----------------------------
* Stage I (authorized): read-only audit, design, additive implementation, unit tests,
  fidelity tests, the §5 positive-control probe, preflight, statistical-plan preparation,
  protected-file hash verification, and a complete implementation report.
* Stage II (NOT authorized here): full receiver training, the confirmatory campaign,
  consuming the registered budget, changing thresholds after outcomes, B6.

Modules
-------
* `b51_common`       — paths, registered constants, seeds, atomic IO, hashing, protected
                       hash manifest, registered-config dump.
* `b51_obs_adapter`  — Direct-M observation channel + additive `B51DirectMEnv` subclass
                       (M-observation-only spatial scramble) + env factory.
* `b51_sender`       — scripted-sender configuration (target policy, roles, action maps).
* `b51_train`        — receiver training driver (Arms A and B; saturation guard).
* `b51_eval`         — evaluation driver (A_with / A_without / no_sender / B_private /
                       C_scramble + secondary coupling-shuffle).
* `b51_stats`        — confirmatory statistics (exact sign-flip enumeration + Holm).
* `b51_probe`        — §5 positive-control probe.
* `b51_fidelity`     — Gate 0 fidelity verification (subclass-vs-base bit identity).
* `b51_preflight`    — Stage I preflight runner (probe + fidelity + hashes + manifest).
"""

__all__ = [
    "b51_common", "b51_obs_adapter", "b51_sender", "b51_train",
    "b51_eval", "b51_stats", "b51_probe", "b51_fidelity", "b51_preflight",
]
