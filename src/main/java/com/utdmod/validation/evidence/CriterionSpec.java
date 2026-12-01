package com.utdmod.validation.evidence;

import java.util.ArrayList;
import java.util.List;

/**
 * Structural requirements for one campaign criterion's evidence bundle.
 *
 * <p>A spec describes <em>what evidence must exist and be internally consistent</em>. It never
 * encodes an expected scientific result. Values such as a recovery tick, a block type or a
 * coupling magnitude are deliberately absent: those are judged by the campaign owner from the
 * evidence, not inferred by this evaluator.
 */
public final class CriterionSpec {

    public final String id;
    public final boolean applicable;
    public final boolean requiresRunIdentity;
    public final boolean requiresProvenance;
    public final boolean requiresBaseline;
    public final boolean requiresPostRun;
    public final boolean requiresControl;
    public final boolean requireCompletionMarker;
    public final List<String> requiredArtifacts;
    public final String recordFile;
    public final int minRecords;
    public final List<String> requiredRecordFields;
    public final List<String> uniqueFields;
    public final List<String> monotonicTickFields;
    public final String baselineArtifact;
    public final String postRunArtifact;
    public final String controlArtifact;

    private CriterionSpec(Builder builder) {
        this.id = builder.id;
        this.applicable = builder.applicable;
        this.requiresRunIdentity = builder.requiresRunIdentity;
        this.requiresProvenance = builder.requiresProvenance;
        this.requiresBaseline = builder.requiresBaseline;
        this.requiresPostRun = builder.requiresPostRun;
        this.requiresControl = builder.requiresControl;
        this.requireCompletionMarker = builder.requireCompletionMarker;
        this.requiredArtifacts = List.copyOf(builder.requiredArtifacts);
        this.recordFile = builder.recordFile;
        this.minRecords = builder.minRecords;
        this.requiredRecordFields = List.copyOf(builder.requiredRecordFields);
        this.uniqueFields = List.copyOf(builder.uniqueFields);
        this.monotonicTickFields = List.copyOf(builder.monotonicTickFields);
        this.baselineArtifact = builder.baselineArtifact;
        this.postRunArtifact = builder.postRunArtifact;
        this.controlArtifact = builder.controlArtifact;
    }

    public static Builder builder(String id) {
        return new Builder(id);
    }

    /** Returns a builder pre-populated with this spec's requirements, for targeted overrides. */
    public Builder toBuilder() {
        Builder builder = new Builder(id);
        builder.applicable = applicable;
        builder.requiresRunIdentity = requiresRunIdentity;
        builder.requiresProvenance = requiresProvenance;
        builder.requiresBaseline = requiresBaseline;
        builder.requiresPostRun = requiresPostRun;
        builder.requiresControl = requiresControl;
        builder.requireCompletionMarker = requireCompletionMarker;
        builder.requiredArtifacts.addAll(requiredArtifacts);
        builder.recordFile = recordFile;
        builder.minRecords = minRecords;
        builder.requiredRecordFields.addAll(requiredRecordFields);
        builder.uniqueFields.addAll(uniqueFields);
        builder.monotonicTickFields.addAll(monotonicTickFields);
        builder.baselineArtifact = baselineArtifact;
        builder.postRunArtifact = postRunArtifact;
        builder.controlArtifact = controlArtifact;
        return builder;
    }

    /** Criterion is not part of this campaign run (e.g. an owner-suspended stage). */
    public static CriterionSpec notApplicable(String id, String reason) {
        Builder builder = builder(id).applicable(false);
        builder.notes.add(reason);
        return builder.build();
    }

    public static final class Builder {
        private final String id;
        private boolean applicable = true;
        private boolean requiresRunIdentity = true;
        private boolean requiresProvenance = false;
        private boolean requiresBaseline = false;
        private boolean requiresPostRun = false;
        private boolean requiresControl = false;
        private boolean requireCompletionMarker = false;
        private final List<String> requiredArtifacts = new ArrayList<>();
        private String recordFile;
        private int minRecords = 1;
        private final List<String> requiredRecordFields = new ArrayList<>();
        private final List<String> uniqueFields = new ArrayList<>();
        private final List<String> monotonicTickFields = new ArrayList<>();
        private String baselineArtifact;
        private String postRunArtifact;
        private String controlArtifact;
        private final List<String> notes = new ArrayList<>();

        private Builder(String id) {
            if (id == null || id.isBlank()) {
                throw new IllegalArgumentException("criterion id is required");
            }
            this.id = id;
        }

        public Builder applicable(boolean value) {
            this.applicable = value;
            return this;
        }

        public Builder requiresRunIdentity(boolean value) {
            this.requiresRunIdentity = value;
            return this;
        }

        public Builder requiresProvenance(boolean value) {
            this.requiresProvenance = value;
            return this;
        }

        public Builder requiresBaseline(boolean value) {
            this.requiresBaseline = value;
            return this;
        }

        public Builder requiresPostRun(boolean value) {
            this.requiresPostRun = value;
            return this;
        }

        public Builder requiresControl(boolean value) {
            this.requiresControl = value;
            return this;
        }

        public Builder requireCompletionMarker(boolean value) {
            this.requireCompletionMarker = value;
            return this;
        }

        public Builder requiredArtifact(String artifact) {
            this.requiredArtifacts.add(artifact);
            return this;
        }

        public Builder recordFile(String file) {
            this.recordFile = file;
            return this;
        }

        public Builder minRecords(int value) {
            this.minRecords = value;
            return this;
        }

        public Builder requiredRecordField(String field) {
            this.requiredRecordFields.add(field);
            return this;
        }

        public Builder uniqueField(String field) {
            this.uniqueFields.add(field);
            return this;
        }

        public Builder monotonicTickField(String field) {
            this.monotonicTickFields.add(field);
            return this;
        }

        public Builder baselineArtifact(String artifact) {
            this.baselineArtifact = artifact;
            return this;
        }

        public Builder postRunArtifact(String artifact) {
            this.postRunArtifact = artifact;
            return this;
        }

        public Builder controlArtifact(String artifact) {
            this.controlArtifact = artifact;
            return this;
        }

        public Builder note(String note) {
            this.notes.add(note);
            return this;
        }

        public CriterionSpec build() {
            if (recordFile != null && minRecords < 1) {
                throw new IllegalArgumentException("minRecords must be >= 1 when a record file is set");
            }
            return new CriterionSpec(this);
        }
    }
}
