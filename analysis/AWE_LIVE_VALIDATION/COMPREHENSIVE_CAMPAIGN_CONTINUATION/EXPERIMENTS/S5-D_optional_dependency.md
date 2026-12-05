# S5-D — Optional dependency matrix (reduced subset)

**Verdict: PASS (reduced subset — C1, C5, C6, C7, C8).**
Companions are declared **optional** by UTD (`fabric.mod.json` `suggests`), and the live server boots
and ticks with any/all of them removed. C2/C3/C4 (UTD + a *single* companion present) were excluded by
owner decision (reduced subset) and are **NOT EXERCISED**.

World: `world_run1_s3b` · Build: `utdmod-1.4.0-road-ecology` · Companions: Jade 13.3.1, JustQuests
0.5.3, scriptor 1.2.1-1.20.4, architectury 11.1.17
Governing spec: `demo/slim/live_campaign` §9 S5-D (lines 1344–1357)
RAW: [s5d_dependency_matrix.txt](file:///home/lenovo/Git/new_world/analysis/AWE_LIVE_VALIDATION/COMPREHENSIVE_CAMPAIGN_CONTINUATION/RAW/S5/s5d_dependency_matrix.txt)

## Method

The dedicated server was stopped, JARs were toggled in `runtime/server/mods/`, and the server was
restarted once per configuration (never hot-swapped). Each run was server-only (**no physical client**,
per spec). Per run we recorded: the `Loading N mods` block, the `[UTDMod]` init lines, the companion
integration-registration line for the held-out mod, `Done (…s)!`, and two `utdserver regions` reads
4 s apart to prove the ecology tick is advancing. Afterwards the full mod set was restored and the
baseline server + client were relaunched.

`fabric.mod.json` declares only `minecraft`, `fabricloader`, `fabric-api` as `depends`, and
`justquests` / `scriptor` / `jade` as `suggests` — so a UTD-only boot is contractually required.

## Results

| Config | Description | Loading | Crash | Done (s) | Ecology tick (identity=1 age Δ) | Verdict |
|---|---|---|---|---|---|---|
| C5 | UTD + all companions (baseline) | 48 | no | 15.618 | ACTIVE | **PASS** |
| C1 | UTD alone (utdmod + fabric-api) | 43 | no | 21.918 | `51651→51656` | **PASS** |
| C6 | UTD + all **except Jade** | 47 | no | 17.535 | `51697→51702` | **PASS** |
| C7 | UTD + all **except JustQuests** | 46 | no | 20.346 | `51938→51942` | **PASS** |
| C8 | UTD + all **except Scriptor** | 47 | no | 17.243 | `52143→52148` | **PASS** |

Integration-line gating (proof the code does not eagerly reference a missing companion):

| Config | JustQuests line | Scriptor line | Jade line |
|---|---|---|---|
| C5 | present | present | present |
| C1 | — absent | — absent | — absent |
| C6 | present | present | **absent** |
| C7 | **absent** | present | present |
| C8 | present | **absent** | present |

In every case the registration line for the held-out companion is absent and no crash occurs.
C6 also directly satisfies the S5-C acceptance criterion *"server starts cleanly without Jade"* with
**live** evidence (previously unit/derived only).

## Criterion verdicts

| Acceptance criterion (spec §9 S5-D) | Evidence | Verdict |
|---|---|---|
| Record startup log per config | 5 server logs captured (latest.log + s5d_c1/c6/c7/c8) | **PASS** |
| Verify no crash | every config reached `Done (…s)!`; only benign errors (offline yggdrasil timeout, nohup console-input EOF, pre-existing `No data fixer` for `tension_wraith`/`tension_serpent`) | **PASS** |
| Verify UTD ecology tick active | two `utdserver regions` reads 4 s apart advance in all 5 configs | **PASS** |
| Runs on a dedicated server without a physical client | all configs are server-only; no client attached | **PASS** |
| Config 2/3/4 (single companion present) | excluded by owner reduced-subset decision | **NOT EXERCISED** |

## Limitations

- **L1 (scope).** Only the reduced subset (C1/C5/C6/C7/C8) was executed; C2/C3/C4 are not exercised.
- **L2 (region reload observation).** After a restart, only region identities {1,2} were restored from
  NBT; identities 11 and 12 present in the pre-stop live list did not reload. This is a
  region-persistence reload observation (independent of optional dependencies) and is logged to the
  occurrence census; it does not affect any S5-D criterion.
- **L3 (mod-count arithmetic).** C7 reports 46, not 47, because JustQuests contributes an extra
  jar-in-jar entry; this is expected and not a fault.

## Verdict

**S5-D = PASS (reduced subset).** UTD loads and its ecology tick runs in every executed configuration;
each held-out companion's integration is cleanly absent with no crash, confirming the `suggests`
contract holds live. The only unexercised configs are C2/C3/C4, deferred by owner decision.
