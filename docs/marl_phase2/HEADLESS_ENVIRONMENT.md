# Headless Environment (`simulation_lab/marl_phase2`)

## Purpose and boundary
`simulation_lab/marl_phase2/scripts/combat_env.py` is a deterministic, Minecraft-aligned
headless skeleton-vs-target combat environment used only for Phase 2 training and held-out
evaluation. It mirrors the Java observation/action interfaces and validation order but is a
controlled 2-D approximation, **not** a Minecraft simulator. Python does not integrate UTD
state: substrate observations are read read-only from Java-generated trace banks produced by
`Phase2SubstrateBridge` using the real `ChunkTensionData.integrateAllSubstrateStates` path and
`MinecraftObservationAdapter`. No parallel evolving Python substrate exists.

## State and mechanics
- 2-D arena `[0.4, 15.6] x [0.4, 15.6]`; one solid rectangle obstacle `(x0,x1,z0,z1) =
  (7.0, 9.5, 10.5, 13.5)` blocks both line of sight (segment/AABB Liang-Barsky test) and
  movement (axis slide).
- Spawn jitter per episode seed: skeleton `(2.6..4.2, 4.6..7.4)`, target `(11.0..13.2,
  4.6..9.6)`, orientation uniform `[0, 2*pi)`.
- Decision steps are 5 server ticks; tick starts at 1; max 90 steps. `decision` cooldown 5
  ticks after an applied action; `fire` cooldown 20 ticks after applied FIRE.
- Skeleton max health 20; target max health 18.0 (headless curriculum constant; Java uses
  `target.getMaxHealth()`—documented mismatch).
- Skeleton move speed 1.40/step. APPROACH towards target; RETREAT away; REPOSITION
  deterministic perpendicular side; EVADE away+perpendicular normalized; AIM snaps orientation
  to target; HOLD no movement.
- LOS: target alive, horizontal distance <= 24.0, segment not intersecting obstacle. Target
  valid distance 32.0. Bow always present, navigation always available in the headless
  curriculum; revival/vanilla arbitration approximated by per-step independent flags:
  vanilla owns navigation probability 0.06, vanilla using item probability 0.04 (re-sampled
  each non-terminal step).
- Target AI: while alive and distance > 1.8 moves toward skeleton at `0.35 + 0.40*exposure`
  blocks/step; melee when distance <= 2.6, damage `1.5 + 2.5*exposure`, attack cooldown
  `round(max(4, 20 - 8*exposure))` ticks.
- FIRE: one shot per applied FIRE; hit probability
  `clip(0.20 + 0.55*exposure + 0.35*max(0, alignment) - 0.005*dist, 0.03, 0.95)`;
  hit damage `0.5 + 8.0*exposure` (capped by remaining target health). RNG is per-episode
  `numpy.random.RandomState(seed)` (deterministic across processes and seeds).
- Terminal: target health <= 0 (kill), skeleton health <= 0 (death), or 90 steps (timeout).
  Terminal observation is a zero placeholder and never fed to the policy.

## Substrate trace coupling (explicit approximation)
Trace banks are generated in Java from real published substrate state. Each trace step stores
raw 30 substrate features, chunk presence, and positions. Headless `trace_exposure` maps the
published activation signal to an exogenous combat intensity:
`signal = row0_activation + 0.5 * mean(activation of present chunks)`,
`exposure = clamp((signal - 0.008) / (0.085 - 0.008), 0, 1)`.
This synthetic mapping (higher exposure -> stronger target and arrows) is an **approximation**
introduced for the Phase 2 curriculum; it is not a claim about Minecraft/UTD physics. In
intervention `D_env_decoupled_remove_obs` the environment dynamics are decoupled from the
substrate trace (`exposure = 0`) while B models still receive the trace substrate; this tests
whether B's behavior meaningfully exploits/uses substrate-dependent dynamics.

Trace banks:
| File | Traces x steps | Generator seed | Use |
|---|---|---|---|
| `substrate_traces/train_traces.json` | 64 x 96 | 20262001 | Condition B/C training only |
| `substrate_traces/eval_traces.json` | 32 x 96 | 20262002 | Development only (not held-out) |
| `substrate_traces/heldout_traces.json` | 40 x 96 | 20262003 | Held-out evaluation |
| `substrate_traces/parity_fixtures.json` | 6 fixtures | Java bridge | Python/Java substrate parity |

Substrate traces are validated for schema, finiteness, shape, and determinism by
`tests/test_substrate_parity.py` and Java `Phase2InferenceParityTest` / bridge.

## Observation conditions
- **A (combat-only)**: 18-D combat schema `utd-minecraft-skeleton-phase2-combat-obs-v1`.
- **B (full UTD-conditioned)**: 55-D full schema `utd-minecraft-skeleton-phase2-full-obs-v1`
  (combat 18 + raw substrate 30 + positions 2 + presence 5). Substrate raw features 18..47 are
  standardized using **training-trace-only** mean/std with clamp; combat/positions/presence are
  identity-scaled; the frozen artifact carries the exact offset/scale.
- **C (same architecture, substrate masked)**: 55-D schema, but substrate and presence slices
  18..54 are zeroed at observation time before inference; normalization keeps zero -> zero
  (offset/scale for those indices are 0/1), and model is trained on zeroed observations.
- **D (substrate intervention at eval)**: trained B policies evaluated under
  `D_remove_obs` (zero substrate+presence slice at inference, environment dynamics still tied
  to the true trace), `D_shuffle_obs` (substrate slice replaced by the next trace's substrate
  at the same step), and `D_env_decoupled_remove_obs` (inference sees zeroed substrate; env
  dynamics exposure=0). Fixed-state sensitivity counterfactuals compare actions on identical
  observations.
- Held-out scenarios: 80 scenarios, trace index `j % 40`, offset 0, seeds `610000 + j`,
  separate from training strikes/seeds. Same scenario set across A/B/C/D and seeds.

## Action/interface fidelity and omissions
Mirrored exactly: 7 action IDs, all preconditions, validation order, fallback-to-HOLD,
decision/fire cooldowns, blocked-reason accounting, requested vs effective counts, observation
schema IDs/dimensions, feature formulas and normalization, finite validation, deterministic
seeds. Tests: `tests/test_environment.py` (7 tests) covers dimensions/schemas, determinism,
condition boundaries, LOS obstacle, action validation order/fallback, anti-exploitation
baselines, and full-contract finite inputs.

Omitted/approximated vs Minecraft (important limitations):
- 2-D movement, one fixed obstacle, no terrain/chunks/blocks, no verticality, no gravity.
- Vanilla AI ownership/item use as i.i.d. probabilities instead of real goal arbitration.
- Deterministic/probabilistic arrow model instead of Minecraft projectile physics; no
  enchantments, armor, difficulty, knockback, or bow charge time.
- Target is a simplified melee-chasing entity, not full vanilla pathfinding/player behavior.
- Exposure-to-combat coupling is an invented synthetic mapping of published UTD activation.
- No Minecraft client/server launched; no live gameplay validation.
