# PREFLIGHT AUDIT — Isolated Self-Conditioning & Sender-Attribution Experiment

**Phase:** 0 (Forensic Pre-flight). **Kind:** read-only. **Date:** 2026-12-13.
**Governing input:** `check.txt` (prompt 2: "UTD-MARL: Isolated Self-Conditioning and Sender-Attribution Experiment", Phases 0–7). Line 822 mandate: *"Do not try to prove that UTD coordination works. Determine whether it works under controlled, reproducible conditions."*

Nothing was executed except read-only inspection and SHA-256 hashing. No production file was
modified. Every claim below was checked against **source**, not against prior reports.

---

## 1. Repository state (recorded)

| Field | Value |
|---|---|
| Branch | `defect-correction-baseline` |
| HEAD commit | `e85124f4f4a00077bba9a9f4eee0b6326952835c` |
| Working tree | clean at preflight (`git status --porcelain` empty) |

**Note — HEAD has advanced since earlier audits.** `STAGE3_FEASIBILITY_AUDIT.json` records HEAD
`8dc40b65…` (the B6 archival commit). The current HEAD is `e85124f4…`. The frozen production
sources inspected below are unchanged in the ways that matter (their hashes are recorded in §2);
the exact commit is recorded because the spec requires it (execution rule 10).

**Path note — deliverable directory.** The spec names `simulation_lab/mathSim/multi_agent/`.
In this checkout the production `multi_agent/` package lives under
`simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/multi_agent/`. The isolated module is
therefore created at
`simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/multi_agent/self_conditioning_experiment/`,
**sibling to** the production package, so it is isolated but can import production read-only.

---

## 2. Source manifest (SHA-256, recorded before any work)

| File | SHA-256 |
|---|---|
| `multi_agent/ma_env.py` | `334dfd09f45f052600d1b54790a72ea192971dada57af8c75346dc090098ead5` |
| `scripts/faithful_marl_env.py` | `e06d3878b7e03d0b5233545b6737306eeeaf28163b52da76d3e9be1e70377377` |
| `scripts/phase8_stage3_env.py` | `6bb4f5f1a2dcb733d789cd4f4e31e8f86f163b9747859a87d597a99fd6dbaca7` |
| `scripts/java_faithful_substrate.py` | `52bacdac6565ed5cb7e790915d20de50c4b8188365f56d109cd4505f87c3a9a5` |
| `multi_agent/b5_1_direct_m/b51_common.py` | `129f9bcf79f758389f29f4e783ca6be8eb3ba2b7c76b63a6c125e64233ba1216` |
| `multi_agent/b5_1_direct_m/b51_obs_adapter.py` | `14dbdfdf037230e612df4e9d2091f3cda8fc6e2a71e653d355a0c734eed37234` |
| `multi_agent/ma_sender.py` | `cc5971c6ce03d16f9bd8238fb9b4283e83f627e51fc26cbbba509b63e33da667` |
| `multi_agent/b6_trace_transfer_v1/b6_common.py` | `8791e7788e4c914bf2085a34d70fbf8fbcdc1b961a84101ba65daf2cb9bea512` |
| `multi_agent/pre_b6_oracle_v2/oracle_v2_common.py` | `fcca9df4c63ed62dcacea02675e906cf4e8c09f50b6f62393ffe94f8fc434f18` |
| `accelerated_backend/accelerated_substrate.py` | `3a6033ecc2ab4813dc9ffccaef22011a7e351f2dd6fc0c6e16e96a1c6e4aad13` |

These hashes are re-verified at the end of the experiment; any drift is a fatal error.

---

## 3. Deposition pathway (traced end-to-end)

Production two-agent env chain: `FaithfulMARLEnv` → `Stage3Env` → `MATwoAgentEnv` → `B51DirectMEnv`.
All five field dynamics go through `java_faithful_substrate.Grid.integrate` (bit-identical port).

On action `HARVEST` (index 0) for agent `i` at its post-movement cell `(x,y)`
(`ma_env.py:213-221`):

1. `yv = min(harvest_yield=0.1, resource[y,x])`
2. `resource[y,x] -= yv` ; `yields[i] = yv`
3. **if `i` not suppressed:** `ext[i][(x,y)] += impulse_magnitude (=0.12)` and `imp[i][(x,y)] += 1.0`
4. Shared substrate: `E = Σ_{i not suppressed} ext[i]`, `B = Σ imp[i]`; one `grid.integrate(E, B)`.
   Private substrate: each agent's own grid integrates only its own `ext[i]`.

**The deposited impulse is `impulse_magnitude`, a constant. It does not read `yv`.** A zero-yield
harvest (`resource[y,x] == 0`, so `yv == 0`) deposits the **full** impulse. Confirmed identically in
`faithful_marl_env.py:117` and `phase8_stage3_env.py:141`.

---

## 4. Recovery-reward pathway (traced)

`ma_env.py:272-291` (identical structure at `faithful_marl_env.py:142-150`):

```
r_survival = reward_survival                 # 0.01, unconditional, every step
r_harvest  = reward_resource * yields[i]     # 1.0 * yield, only if action == HARVEST
r_degrade  = reward_degradation * max(0, st.fieldDepth - pre_D[i])   # -0.5 * ΔD+
eligible   = (st.activation < 0.01) and (st.memory > 0.1)
r_recovery = reward_recovery * st.memory if eligible else 0.0        # 0.3 * M
```

`st` is the field state at the agent's **own** cell after integration. **The recovery term carries
no attribution to which agent (or the environment) created that `M`.** The observer cannot be told
apart from the contribuor.

---

## 5. How sender and receiver contributions can be distinguished

| Level | Distinguishable? | Mechanism |
|---|---|---|
| Pre-integration (per-step) | **YES** | `ext[i]`, `imp[i]` are per-agent dicts (`ma_env.py:210-211`); `suppress_agents=(0,)` drops agent 0's only. |
| Post-integration (shared grid) | **NO** | one nonlinear, diffusive `integrate` merges both inputs; exact contribution attribution is impossible (spec §1.2 anticipates this). |
| Observation | **NO** | no sender-identity bit; both agents' `M` are identical substrate. |
| Reward | **NO** | `r_recovery` is creator-agnostic. |

Therefore the **matched-counterfactual** method (`R(present) − R(suppressed)`) is the only sound
estimator of sender-attributable recovery; exact bookkeeping attribution is not available. This is
declared a known limitation, per spec §1.2.

---

## 6. Existing suppression & matched-replay mechanisms (reuse candidates)

1. **`suppress_agents=(0,)`** (`ma_env.py:101, 219, 243-244`): withholds agent 0's impulse only,
   while preserving its **movement, occupancy, collision behaviour, resource depletion, and timing**.
   This is **exactly** the Phase 3 "ARM B — SENDER SUPPRESSED" requirement. **Adopt.**
2. **`shadow_sender`** (`ma_env.py:298-317`; `_integrate_shadow`, `sender_residual_m`): maintains a
   sender-only counterfactual field → an alternative attribution route. Available if needed.
3. **`RestSender`** (`b6_common.py:113-123`): true no-footprint control that removes resource
   depletion too. **Not** what Phase 3 Arm B wants (it must preserve depletion); noted to avoid
   conflation.
4. **`DwellThenRestSender`** (`oracle_v2_common.py:156-180`): reusable fixed sender schedule.
5. **`ScriptedSender`** (`ma_sender.py:67-96`): axis-first navigate-then-HARVEST; reusable.
6. **Receivers `R0LocalHarvest` / `R1RestOnTrace` / `R2Hybrid` / `R3EconomicBound`** and
   **`RestAfter`** (`oracle_v2_common.py`, `b6_gate_e_corrected.py`): deterministic fixed-policy
   receivers, required because Phase 3 forbids training and mandates a *fixed* receiver sequence.
7. **`init_ic0`** (`oracle_v2_common.py:114-124`) and 8 frozen `CONFIGURATIONS`
   (`ORACLE_V2_EXPERIMENT_SPEC.json`, canonical SHA `4d0a0e34…`): reusable IC and geometry set.

All can be reused **without changing their semantics** (confirmed by reading each).

---

## 7. Claim verification (spec §Phase 0 list) — checked against source

| # | Claim | Verdict | Evidence |
|---|---|---|---|
| 1 | HARVEST deposits an impulse independently of resource yield | **TRUE** | `ma_env.py:216-221` (no `yv` term) |
| 2 | Recovery reward is `0.3 * M` | **TRUE** | `ma_env.py:279-280`; `reward_recovery=0.3` (`faithful_marl_env.py:49`) |
| 3 | Harvest reward is computed from resource yield | **TRUE** | `ma_env.py:277`; `reward_resource=1.0`, `harvest_yield=0.1` |
| 4 | Production observation interface does not expose `transport` | **TRUE** | `OBS_FIELDS` = (A,M,D,B,S) (`ma_env.py:80`); `transport` exists only in substrate `State` |
| 5 | The receiver can create its own substrate traces | **TRUE** | agent 1's HARVEST follows the same deposition path |
| 6 | Existing sender suppression preserves non-substrate effects | **TRUE** | `suppress_agents` gates only the `ext`/`imp` write (`ma_env.py:219`); movement/occupancy/depletion/timing untouched |

**No claim was false.** No correction to the spec is required. Two clarifications are recorded:

- The **no-footprint** control used by B6 (`RestSender`) differs from the **capture-preserving**
  suppression (`suppress_agents=(0,)`) that this experiment's ARM B requires. Phase 3 uses the latter.
- `check.txt` §2 (lines 33–49) correctly narrows two over-claims made in an earlier review: the
  arm-B figure (~116.87) shows a *no-sender return exists*, **not** that it is the global single-agent
  optimum; and A/B (incentive), C (statistics), D (interface) are **related but independent** defects,
  not literally one. Phase 3–4 are designed to measure, not assume, each.

---

## 8. Production configuration frozen for the experiment (unchanged)

| Parameter | Value | Source |
|---|---|---|
| Grid | 32 × 32 | `b51_common.py:46` |
| Agents / horizon | 2 / 800 steps | `b51_common.py:47-48` |
| `impulse_magnitude` | 0.12 | `b51_obs_adapter.py:161` |
| `harvest_yield` | 0.1 | `b51_obs_adapter.py:161` |
| `initial_resource` / regen | 100.0 / 0.02 | `faithful_marl_env.py:50` |
| W2 coupling | κ_cap=0.5, κ_regen=1.0, M_ref=0.05 | `b51_common.py:54` |
| Reward | survival 0.01 / resource 1.0 / degrade −0.5 / recovery 0.3 | `faithful_marl_env.py:48-49` |
| Solver dt | 0.25 s (`INTEGRATION_DT_SECONDS`) | `java_faithful_substrate.py` |

---

## 9. What Phase 1 must add (and must NOT touch)

**Add (inside the isolated directory):** a configurable env subclass with two **independent** switches
— deposition `{BASELINE, YIELD_DEPENDENT}` and recovery `{EXISTING, SELF_EXCLUDED}` — yielding the
four conditions `BASELINE / YD / SE / YD_SE`, plus deterministic tests and the sender-attribution runner.

**Do NOT touch:** UTD equations/coefficients, production reward definitions, observation dimension or
radius (no `transport`, no sender identity), frozen sources, existing results, or the accelerated
backend. The receiver observation vector must be byte-identical across all four conditions.

---

## 10. Preflight verdict

**GO for Phase 1.** All six claims verified true; no assumptions contradicted by source; the required
reuse mechanisms exist and are semantics-stable. The experiment is implementable as an additive,
isolated module. Node: path of deliverable dir differs from the spec string (recorded §1); source
hashes recorded for end-of-run drift check.
