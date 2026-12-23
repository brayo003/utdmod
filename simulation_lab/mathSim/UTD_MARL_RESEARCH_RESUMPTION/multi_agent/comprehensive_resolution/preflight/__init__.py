"""Preflight package for Stage 3 implementation, fidelity and clearance checks.

No module in this package executes Stage 3 Protocol A/B configurations or trains
policies.  All unit tests use synthetic fixtures or deterministic mocked
transitions.  The only production-environment runs permitted here are short
fidelity checks and the sender-only scalar persistence preflight.
"""
