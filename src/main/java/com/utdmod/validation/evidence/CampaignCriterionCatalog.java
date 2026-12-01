package com.utdmod.validation.evidence;

import java.util.ArrayList;
import java.util.List;

/**
 * Structural evidence requirements for the UTD live campaign, derived from
 * {@code demo/slim/live_campaign} v2 plus amendments A–L.
 *
 * <p>The catalog only describes what a future run must deposit for each criterion. It does not
 * assert that any criterion has passed. Historical prose evidence (Stage 1/2/3 reports) is
 * deliberately <em>not</em> retro-fitted into this layout: the evaluator would report
 * {@code NOT_RUN} or {@code UNVERIFIED} for those directories, which is the honest result.
 *
 * <p>Bundle convention: {@code analysis/AWE_LIVE_VALIDATION/CAMPAIGN_EVIDENCE/<criterion>/}
 * containing at least {@code metadata.json}, {@code records.jsonl} and {@code completion.json}.
 * Criteria that compare against a control or a time series additionally deposit
 * {@code baseline.json}, {@code post_run.json} and {@code control.json}.
 */
public final class CampaignCriterionCatalog {

    private CampaignCriterionCatalog() {}

    public static List<CriterionSpec> all() {
        List<CriterionSpec> specs = new ArrayList<>();

        // Stage 1 — runtime smoke tests.
        specs.add(live("S1-A"));
        specs.add(live("S1-B").toBuilder().uniqueField("companion").build());
        specs.add(live("S1-C"));
        specs.add(live("S1-D").toBuilder()
            .requiredRecordField("mspt_median")
            .requiredRecordField("mspt_peak")
            .build());

        // Stage 2 — autonomous substrate and ecology.
        specs.add(live("S2-A").toBuilder()
            .requiredArtifact("world_a.json")
            .requiredArtifact("world_b.json")
            .uniqueField("world")
            .build());
        specs.add(controlled("S2-B"));
        specs.add(controlled("S2-C"));
        specs.add(controlled("S2-D"));
        specs.add(controlled("S2-E"));

        // Stage 3 — physical world effects (S3-A..S3-G).
        specs.add(controlled("S3-A"));
        specs.add(controlled("S3-B"));
        specs.add(controlled("S3-B-final-gate"));
        specs.add(controlled("S3-C"));
        specs.add(controlled("S3-D"));
        specs.add(controlled("S3-E"));
        specs.add(controlled("S3-F"));
        specs.add(controlled("S3-G"));

        // Amendment C — individual actuator coverage not covered by S3-A..S3-G.
        specs.add(controlled("S3-H")); // village
        specs.add(live("S3-I").toBuilder()      // particle_visual (client rendering/dispatch)
            .requiredArtifact("client_render_evidence.json")
            .build());
        specs.add(controlled("S3-J")); // settlement_structure
        specs.add(controlled("S3-K")); // mob_behavior

        // Amendment D — ancient ecological surface treatment.
        specs.add(controlled("S3-L"));

        // Stage 4 — lifecycle and structural integrity (S4-A..S4-G).
        specs.add(persistence("S4-A"));
        specs.add(persistence("S4-B"));
        specs.add(persistence("S4-C"));
        specs.add(persistence("S4-D"));
        specs.add(persistence("S4-E"));
        specs.add(persistence("S4-F"));
        specs.add(persistence("S4-G"));

        // Stage 5 — companion and mob integration (S5-A..S5-H).
        specs.add(controlled("S5-A"));
        specs.add(controlled("S5-B"));
        specs.add(controlled("S5-C"));
        specs.add(live("S5-D").toBuilder().uniqueField("configuration").build());
        specs.add(controlled("S5-E"));
        specs.add(controlled("S5-F"));
        specs.add(controlled("S5-G"));
        specs.add(controlled("S5-H"));

        // Amendment F — complete public API coverage.
        specs.add(live("S5-I").toBuilder().uniqueField("method").build());   // state provider
        specs.add(live("S5-J").toBuilder().uniqueField("event_type").build()); // event provider
        specs.add(live("S5-K").toBuilder().uniqueField("rejection_reason").build()); // actuation provider

        // Amendment G — complete mob-conditioning band coverage.
        specs.add(live("S5-L").toBuilder().uniqueField("band").build());

        // Stage 6 — sustained runtime and demonstration (S6-A..S6-C).
        specs.add(live("S6-A"));
        specs.add(live("S6-B"));
        specs.add(live("S6-C"));

        // Amendment H — live scheduler and workload measurements.
        specs.add(live("S6-D")
            .toBuilder()
            .requiredRecordField("loaded_chunks")
            .requiredRecordField("ticking_chunks")
            .requiredRecordField("loaded_regions")
            .requiredRecordField("active_regions")
            .requiredRecordField("substrate_candidates")
            .requiredRecordField("integration_work_units")
            .requiredRecordField("publication_work_units")
            .requiredRecordField("interpretation_work_units")
            .requiredRecordField("integration_committed_epoch")
            .requiredRecordField("interpretation_committed_epoch")
            .requiredRecordField("interpretation_staleness")
            .requiredRecordField("superseded_jobs")
            .requiredRecordField("completed_jobs")
            .requiredRecordField("integration_backlog")
            .requiredRecordField("interpretation_backlog")
            .requiredRecordField("mspt_median")
            .requiredRecordField("tick_budget_diagnostics")
            .build());

        return List.copyOf(specs);
    }

    public static CriterionSpec byId(String id) {
        return all().stream().filter(spec -> spec.id.equals(id)).findFirst()
            .orElseThrow(() -> new IllegalArgumentException("unknown criterion: " + id));
    }

    /** A self-contained live observation: identity, provenance, records and a completion marker. */
    private static CriterionSpec live(String id) {
        return CriterionSpec.builder(id)
            .requiredArtifact("metadata.json")
            .requiredArtifact("records.jsonl")
            .requiredArtifact("completion.json")
            .recordFile("records.jsonl")
            .requiredRecordField("run_id")
            .requiredRecordField("tick")
            .monotonicTickField("tick")
            .requiresProvenance(true)
            .requireCompletionMarker(true)
            .build();
    }

    /** A live observation compared against an explicit control. */
    private static CriterionSpec controlled(String id) {
        return live(id).toBuilder()
            .requiresBaseline(true)
            .requiresPostRun(true)
            .requiresControl(true)
            .baselineArtifact("baseline.json")
            .postRunArtifact("post_run.json")
            .controlArtifact("control.json")
            .build();
    }

    /** A lifecycle/persistence criterion: before/after samples of the same state. */
    private static CriterionSpec persistence(String id) {
        return live(id).toBuilder()
            .requiresBaseline(true)
            .requiresPostRun(true)
            .baselineArtifact("baseline.json")
            .postRunArtifact("post_run.json")
            .build();
    }
}
