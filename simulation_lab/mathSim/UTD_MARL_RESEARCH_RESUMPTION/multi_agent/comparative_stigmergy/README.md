# Phase 12A — Comparative Stigmergic Substrate Benchmark

Isolated implementation package for Phase 12A: a common interface behind which four substrate
backends (A continuous pheromone, B environmental stigmergy, C UTD adapter, D no-substrate) can
be compared under controlled task economics.

**Production is frozen and untouched.** No file outside this directory is modified. No training
campaign is run. No commit/push. This package only IMPORTS the frozen production sources.

## Layout

```
comparative_stigmergy/
  cstig_common.py              shared constants, paths, frozen-source hashing, io helpers
  interfaces/substrate_interface.py   frozen Substrate contract + ChannelSpec
  models/
    _diffusion.py              shared von-Neumann diffusion/evaporation kernel (+ stability bound)
    virtual_pheromone.py       Model A  (A1 constant primary / A2 quality secondary)
    environmental_stigmergy.py Model B  (adapted reference: Payton attraction/repulsion)
    utd_adapter.py             Model C  (frozen UTD Grid behind the interface)
    no_substrate.py            Model D  (control)
  environment/
    comparative_environment.py Tier-1 "common" + Tier-2 "utd_native"
    observation_adapter.py     capacity-controlled (32-D, masked) + native observations
    reward_adapter.py          common task reward vs UTD-native reward; 4-mechanism doc
  literature/                  bibliography.md, model_formulations.md
  tests/                       test suite + run_tests.py
  results/                     JSON manifests written by the runner
```

## Two tiers (never merged into one ranking)

- **Tier 1 `common`** — identical movement/collision/harvest/resource/regen **rules**, neutral
  (substrate-independent) regeneration, **common task reward** for A/B/C/D. Primary comparison.
- **Tier 2 `utd_native`** — production UTD regen inhibition + reward semantics (+ optional W2
  coupling). UTD only.

## Run the tests

```
cd multi_agent/comparative_stigmergy
python tests/run_tests.py            # full: 300-step UTD parity gates
python tests/run_tests.py --quick    # fast smoke (short parity)
```

Writes `results/cstig_test_results.json` (includes frozen-source SHA-256 hashes).

## Integrity

`cstig_common.verify_sources()` hashes the frozen production files this build was validated
against. Parity (`tests/test_utd_parity.py`) is checked **separately** against `FaithfulMARLEnv`,
`MATwoAgentEnv` (shared) and the W2-coupled `Stage3Env` — passing one does not imply another.

## Not done here (authorization boundaries)

- No PPO training campaign (a separate authorization is required).
- No modification of production UTD equations, reward, observations, or any frozen file.
- No Minecraft, no overwriting of prior results, no commit/push.

Characterization (Stage 1), fixed-policy comparison (Stage 2) and readiness (Stage 3) runners
are deferred until this implementation is reviewed.
