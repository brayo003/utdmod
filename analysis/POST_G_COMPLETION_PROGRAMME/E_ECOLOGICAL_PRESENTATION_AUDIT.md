# E — Ecological Presentation Audit (+ tests)

**Workstream:** E (Ecological presentation polish — no simulation semantics change)
**Specification:** `check.txt` workstream list ("Workstream E: Ecological presentation polish (no
simulation semantics change) + tests")
**Scope decision (owner, 2026-11-21):** *Presentation audit + tests only.* No production code change.
**Date:** 2026-11-21
**Execution mode:** Headless only. No Minecraft launch. Git read-only.

---

## 1. What "ecological presentation" means on this tree

An exhaustive search of `src/main/java/com/utdmod/client/**` for succession/ecology presentation
found **none**: the client HUD ([TensionHud.java](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/client/ui/TensionHud.java))
renders tension, region state, storm, modal aspects and region detail, but no ecological fields.
Surfacing ecology in the HUD would require a new field on the client sync path (a protocol change),
which is explicitly out of a "presentation polish" scope.

The **only** player-facing ecological presentation surface today is the **Jade tooltip's ecology
block** ([JadeTooltipModel.java](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/integration/jade/JadeTooltipModel.java#L75-L89)),
fed by the companion-free projection
([JadeSnapshotView.java](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/integration/jade/JadeSnapshotView.java))
and the wire codec
([JadeSnapshotCodec.java](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/integration/jade/JadeSnapshotCodec.java#L53-L75)).

## 2. Field-mapping audit `[SRC]`

`EcologySnapshot` exposes 28 components; the tooltip presents a deliberately compact subset. The
mapping is audited field-by-field below.

| `EcologySnapshot` field | Presented? | Tooltip line | Note |
|-------------------------|-----------|--------------|------|
| `availability` | Yes | selects `State: uninitialized` / `State: unavailable` | never rendered as zeros |
| `stage` | Yes | `Succession: <stage>` | |
| `ecologicalStability` | Yes | `Stability: %.3f` | |
| `vegetationCondition` | Yes | `Vegetation: %.3f` | |
| `degradationProgress` | Yes | `Degradation: %.3f` | |
| `recoveryProgress` | Yes | `Recovery: %.3f` | |
| `stageIndex`, `family` | No | — | redundant with `stage` in a compact tooltip |
| `regenerationPotential` | No | — | omitted (compact readout) |
| `soilMaturity` | No | — | omitted (compact readout) |
| `groundDisturbance` | No | — | omitted (compact readout) |
| `pioneer`/`grass`/`shrub`/`tree`/`nutrients`/`litter`/`habitatComplexity` | No | — | full environmental process vector; research-only detail |
| `localDisturbance`, `dominantType` | No | — | internal bookkeeping |
| `worldId`, `chunkX`, `chunkZ`, `worldTick` | No | — | tooltip is already anchored to the target |
| `environmentInitialized`, `last*Tick` | No | — | timing/diagnostic only |

Mapping is **faithful**: the presented values are copied verbatim from the ecology snapshot in
`JadeSnapshotCodec.fromEnvironment` (no transform, no default substitution), and availability is
carried independently from the substrate family so a chunk can report "substrate present, ecology
uninitialized".

## 3. Availability semantics audit `[SRC]`

| Ecology availability | Rendered | Never renders |
|----------------------|----------|---------------|
| `AVAILABLE` | the five field lines | — |
| `UNINITIALIZED` | `Ecology` + `State: uninitialized` | any succession/stability line |
| `UNAVAILABLE` (null snapshot) | `Ecology` + `State: unavailable` | any fabricated zero |

No path presents a missing ecology as `0.000`. This satisfies the "never invent a zero" presentation
rule.

## 4. Test-coverage audit `[TEST]`

Coverage lives in
[JadeIntegrationTest.java](file:///home/lenovo/Git/new_world/src/test/java/com/utdmod/integration/jade/JadeIntegrationTest.java):

| Presentation behaviour | Covered before | Test |
|------------------------|----------------|------|
| Full ecology field set rendered for `AVAILABLE` | Yes | `tooltipRendersFullAuthoritativeState` |
| Ecology `UNAVAILABLE` stated, not zeroed | Yes | `tooltipMarksNoRegionWithoutFabricatingRegionFields` |
| Substrate `UNINITIALIZED` stated, not zeroed | Yes | `tooltipStatesUninitializedSubstrateExplicitly` |
| Null view / `UNAVAILABLE` / `CHUNK_UNLOADED` | Yes | `tooltipStatesUnavailableAndUnloadedExplicitly` |
| **Ecology `UNINITIALIZED` stated, not zeroed** | **No — gap** | **`tooltipStatesUninitializedEcologyExplicitly` (added)** |
| Wire round-trip of every presented field | Yes | `codecRoundTripsEveryField` |

### 4.1 Change made

One test added (no production change), closing the single uncovered presentation branch — the ecology
`UNINITIALIZED` path in `JadeTooltipModel.appendEcology`:

```java
@Test
void tooltipStatesUninitializedEcologyExplicitly() {
    JadeSnapshotView view = JadeSnapshotCodec.fromEnvironment(
        env(Availability.AVAILABLE, 0.3, 0.2, 0.1, 0.5, 0.4, 7, "ANCIENT", 120, 0.75, 9),
        eco(SnapshotAvailability.UNINITIALIZED, "NONE", 0.0, 0.0, 0.0, 0.0));

    List<String> lines = JadeTooltipModel.lines(view);

    assertTrue(lines.contains("  Ecology"));
    assertTrue(lines.contains("    State: uninitialized"),
        "a chunk with no local ecological unit must be labelled, not printed as zero ecology");
    assertFalse(lines.stream().anyMatch(l -> l.contains("Succession")),
        "an uninitialized ecology family must not fabricate a succession stage");
    assertFalse(lines.stream().anyMatch(l -> l.contains("Stability")),
        "an uninitialized ecology family must not fabricate stability");
}
```

Result: `JadeIntegrationTest` → **14 tests, 0 failures** `[TEST]`.

## 5. Verdict

| Item | Status |
|------|--------|
| Ecology presentation surfaces inventoried | **PASS** `[SRC]` |
| Field mapping faithful to `EcologySnapshot` | **PASS** `[SRC]` |
| Availability never fabricated as zero | **PASS** `[TEST]` |
| Missing coverage closed (1 test) | **PASS** `[TEST]` |
| Simulation semantics changed | **NONE** — no production code touched |
| Live in-client rendering | **`[RUNTIME-UNVERIFIED]`** — no Minecraft launch |
