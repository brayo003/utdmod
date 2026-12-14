# Policy Sensitivity Report — Phase 12B

**Question.** Did the five fixed policies actually *use* substrate information? Receiving a substrate observation is not the same as responding to it.

**Evidence.** `phase12a_execution/p12a_common.py:408‑475` (policy source), `results/stage_a_forensics.json` (`policy_read_dependencies`, `substrate_ascent_bootstrap`, `trace_follow_fixed_phase`), `results/stage_b_sensitivity.json` (`observation_action_sensitivity`).

---

## 1. Declared observation dependencies (from source)

| Policy | Reads resource | Reads substrate | Uses time | Can respond to substrate in principle |
|---|---|---|---|---|
| `harvest_in_place` | no | no | no | **No** — returns HARVEST unconditionally |
| `harvest_rest_cycle` | no | no | yes (`t % 80`) | **No** — depends only on step |
| `resource_forager` | yes | no | no | **No** — reads only the common resource field |
| `substrate_ascent` | `res[0]` only | yes (`signals`) | no | **Yes, conditionally** |
| `trace_follow_rest` | no | yes (`signals`) | yes (`t < 200`) | **Yes, but only post‑200 and never re‑harvests** |

The three substrate-blind policies explain 3 of the 5 identical-reward cells directly.

## 2. Controlled observation → action test

Task state held constant; only the substrate state changed (none / deposit at own cell / deposit at north neighbour). Actions recorded at `t = 250` for `trace_follow_rest` (post-explore phase) and `t = 0` for the others. Codes: `0=HARVEST, 1=REST, 2=MOVE_N`.

| Model | Policy | none | own | north | Responds? |
|---|---|---|---|---|---|
| A1/A2 | harvest_in_place | 0 | 0 | 0 | no |
| A1/A2 | harvest_rest_cycle | 0 | 0 | 0 | no |
| A1/A2 | resource_forager | 0 | 0 | 0 | no |
| A1/A2 | substrate_ascent | 1 | 0 | 2 | **yes** |
| A1/A2 | trace_follow_rest | 1 | 1 | 2 | **yes** |
| B | substrate_ascent | 1 | 1 | 1 | **no** (see §4) |
| B | trace_follow_rest | 1 | 1 | 1 | **no** (see §4) |
| C | substrate_ascent | 1 | 0 | 2 | **yes** |
| C | trace_follow_rest | 1 | 1 | 2 | **yes** |
| A1/A2/B/C | diagnostic (primary channel) | 0 | 0 | 2 | **yes** |

The observation *changed* for every model, but only A1/A2/C converted that change into a different action for the existing policies; the three blind policies never did.

## 3. `substrate_ascent` bootstrap deadlock (the 16.0 vs 133.32 anomaly)

`p12a_common.py:443‑448`:

```python
if model == "D": return C.HARVEST
if sig[0] > max(sig[1:]) and res[0] > 0: return C.HARVEST
return action_toward_signal(sig, sig[0])
```

At `t = 0` every substrate has all-zero signals. Then `sig[0] > max(sig[1:])` is `0 > 0` = False, and `action_toward_signal` returns REST because no neighbour strictly exceeds the centre. REST deposits nothing on A/C (and only T− on B, which is non-positive), so the signals never become positive and the agent **never harvests**.

Replay of the recorded Stage‑2 runs (`open_uniform, seed 12101`):

| Model | initial signals | t=0 action | harvest actions | reward/agent |
|---|---|---|---|---|
| A1 | [0,0,0,0,0] | REST | 0 | 8.0 |
| A2 | [0,0,0,0,0] | REST | 0 | 8.0 |
| B | [0,0,0,0,0] | REST | 0 | 8.0 |
| C | [0,0,0,0,0] | REST | 0 | 8.0 |
| D | [0,0,0,0,0] | **HARVEST** | 1600 | **88.0** |

The per‑timestep reward difference between D and each other backend is exactly **0.1** (open_uniform) for all 800 steps, and **0.02** for 799 steps in center_patch. The reported means (16.0 for A1/A2/B/C vs 133.32 for D, averaged over six blocks) are therefore a **genuine policy/bootstrap effect**, correctly measured — not an environment or reward defect. The previous explanation is confirmed, not assumed.

## 4. `trace_follow_rest`: fixed 200-step harvest phase

`p12a_common.py:449‑456`: HARVEST while `t < 200`, then move/rest and **never HARVEST again**.

| Model | harvest actions/agent | last harvest step | post‑200 harvest | post‑200 action mix | reward/agent |
|---|---|---|---|---|---|
| A1 | 200 | 199 | 0 | 1020 REST, 180 MOVE_E | 28.0 |
| A2 | 200 | 199 | 0 | 1020 REST, 180 MOVE_E | 28.0 |
| B | 200 | 199 | 0 | 2 REST, 1198 MOVE_S | 28.0 |
| C | 200 | 199 | 0 | 1200 REST | 28.0 |
| D | 200 | 199 | 0 | 1200 REST | 28.0 |

Post‑200 **trajectories differ** (A1 and B move; C and D rest), yet the reward is identical because Tier‑1 survival is constant and no further harvest occurs. This is a design limitation of the policy, not a measurement error.

## 5. B-specific finding: the collapsed signal is structurally non-positive

`models/environmental_stigmergy.py:80‑88` deposits `T−` on **every** action (including harvest) and an equal `T+` on harvest (`q_attract = q_repel = 1.0`). Both fields share identical diffusion/evaporation. Consequently `T+ ≤ T−` pointwise for all time, so the Phase‑12A B signal (`T+ − T−`, `p12a_common.py:376‑378`) is **≤ 0 everywhere**.

The delivered channels are correct: after a harvest stream, CC slot 0 (T+) and slot 1 (T−) both read 1.8653. But any policy using the net valence (substrate_ascent, trace_follow_rest) sees no positive attraction and cannot respond. The `access_fraction` metric, which counts only `sig > 1e‑6`, therefore reports 0 for B. This is an **observation-utilisation/reporting limitation**, not a wiring or reward defect. The Stage‑B diagnostic, reading the documented primary channel (T+) directly, does respond to B (none→HARVEST, north→MOVE_N).

## 6. Conclusion

| Claim | Result |
|---|---|
| Framework can detect substrate differences | yes (§2 primary signals differ; Stage B) |
| Existing policies perceive substrate differences | yes, they receive them |
| Existing policies respond to substrate differences | only substrate_ascent/trace_follow_rest, and not to B's net valence |
| Responses change trajectories | yes (substrate_ascent every step; trace_follow post‑200) |
| Trajectory changes affect common reward | only when they change harvesting; not for the tested fixed policies |

The dominant cause of the identical rewards is **policy insensitivity** (three blind policies, one deadlocked, one with a fixed harvest phase), compounded by the **Tier‑1 design** in which substrate cannot affect reward except through policy-mediated harvest differences.
