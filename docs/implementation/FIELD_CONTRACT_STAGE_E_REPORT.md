# Field Contract Stage E — Full Validation + Gameplay Checklist

**Date:** 2026-10-28  
**Status:** Unit/integration/offline validation complete. **Real Minecraft survival sessions not run in this checkout.**  
**Machine-readable gates:** `docs/implementation/field_contract_stage_e_gates.json`

## What this stage is

Stage E does not invent new field equations. It records whether Stages A–D satisfy the handoff acceptance list, adds controlled synthetic survival scenarios, wires the local MineRL Treechop archive into the **semantic** replay path with explicit uncertainty, and leaves a manual gameplay checklist for live calibration.

## Validation run

```bash
./gradlew test \
  --tests 'com.utdmod.tension.*' \
  --tests 'com.utdmod.research.*' \
  --tests 'com.utdmod.interpretation.*' \
  --tests 'com.utdmod.replay.*' \
  --console=plain
```

**Result:** BUILD SUCCESSFUL (recorded after Stage E additions).

### New / extended coverage

| Artifact | Role |
|----------|------|
| `ScenarioCatalog` one/sustained/sparse/long mining | Controlled synthetic survival traces |
| `StageEAcceptanceGateTest` | Recovery timescales, sparse vs sustained A, long-run bounds, 10k-step smoke |
| `tools/minerl_treechop_to_semantic.py` | Zip → uncertainty-tagged JSONL + summary stats |
| `replay/minerl_treechop_reward_confirmed.jsonl` | Classpath fixture (one demo, reward-confirmed only) |
| `MineRLSemanticBridgeTest` | Replay reward-confirmed forestry proxies; refuse coefficient claims |

### Gate matrix (handoff §8)

| # | Gate | Status |
|---|------|--------|
| 1 | Single-event impulse | Pass |
| 2 | Sustained Memory qualification | Pass |
| 3 | Interrupted Memory timer | Pass |
| 4 | Recovery A ≺ M ≺ D persistence | Pass |
| 5 | Sparse events build Depth | Pass |
| 6 | Corridor / abs flow | Pass |
| 7 | Burst vs plateau S | Pass |
| 8 | Resistance attenuation | Pass |
| 9 | Aspect distinction | Pass |
| 10 | Save/reload | Pass |
| 11 | Old-world migration | Pass |
| 12 | Transport balance law | Pass |
| 13 | Bounds / finite | Pass |
| 14 | Multiplayer event-density scaling | **Not validated** (live) |
| 15 | Performance | Soft pass (single-chunk smoke only) |

## MineRL Treechop (already on disk)

Archive: `data/minerl_minimal/MineRLTreechop-v0.zip` (MD5 verified earlier by operator).  
Schema available in demos: movement flags, `action$attack`, `action$camera`, `reward` — **no** block-break confirmations, chunk field state, or UTD aspects.

### Valid mapping

1. Extract sequences from `rendered.npz`.
2. Translate **only** `reward > 0` into `FORESTRY_LOG_ACQUIRED` semantic events at production forestry magnitude `0.0085`.
3. Tag `certainty=reward_confirmed`, `calibrate_coefficients=false`.
4. Replay through `OfflineFieldReplay`.
5. Use summary attack rates as **activity-density characterization only**.
6. Calibrate coefficients from **UTD live semantic telemetry**, not from attack key holds.

### Invalid inference (explicitly forbidden)

> A player pressed the mining/attack key 500 times, therefore Depth should increase by X.

Attack-without-reward steps dominate Treechop demos (~70% attack rate vs sparse rewards). Those holds are not block removals.

```bash
python3 tools/minerl_treechop_to_semantic.py \
  --zip data/minerl_minimal/MineRLTreechop-v0.zip \
  --out-dir data/minerl_minimal/derived \
  --max-demos 5
```

## Gameplay checklist (manual — first survival pass)

Do **not** mark these as validated until a real session writes experiment/semantic JSONL and the traces are inspected.

1. **Prep:** Fabric 1.20.4 client+server with this mod; set `semantic_telemetry_enabled=true` for the session; note mod + config versions.
2. **One mining action:** break one stone; confirm brief A blip, M≈0, ΔD negligible; HUD/telemetry match.
3. **Sustained mining:** mine continuously ~30–60s in one chunk; M forms only after qualification; A drops when you stop.
4. **Sparse mining:** same block count spread over minutes; lower peak A; Depth still creeps.
5. **Long-running mine / quarry:** 10+ minutes; Depth accumulates without runaway NaNs; save/reload preserves D/S/aspects.
6. **Corridor:** dig/travel a long tunnel; confirm absolute-flow / neighbor Depth terms only where transport wiring predicts (compare to offline corridor fixtures).
7. **Combat:** kill several hostiles in one hotspot; combative/entropic signature distinct from extractive.
8. **Burst vs plateau:** equal total mining in a sharp burst vs steady rate; S damage differs as in unit tests.
9. **Recovery:** leave the area idle; A fast, M medium, D slow — compare wall-clock to intended timescales; **adjust coefficients only from this evidence**.
10. **Multiplayer (optional):** two players same hotspot vs spread regions; treat event density / spatial distribution as the independent variables.

## Not validated here

- Live Minecraft / multiplayer sessions
- Loaded-world tick profiling (region membership, unload policy under load)
- Coefficient calibration against intended wall-clock timescales
- VPT / BASALT downloads (not required; Treechop sample is sufficient for the mapping exercise)
- Actuator cosmetic tuning for “impressive” demos

## Remaining calibration risks

- Java Euler step vs V9 seconds still dimensionally mismatched; Stage E does not retune rates.
- Forestry magnitude for MineRL rewards is a **proxy**, not proof of log block breaks.
- Neutral S=0.5 continues to attenuate all new-chunk injections (~30% at ρ=0.60).

## Next gate

Controlled survival-session telemetry → compare trajectories to checklist timescales → adjust coefficients with evidence. Prefer UTD opt-in semantic recorder over further public-dataset downloads.
