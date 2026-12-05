package com.utdmod.tension;

/**
 * Provisional multi-aspect channels for the field contract (Stage C).
 *
 * <p>Taxonomy is namespaced history classification, not gameplay outcome.
 * Legacy 2-slot precursor maps as:
 * {@link #EXTRACTIVE} → industrial / extraction;
 * {@link #COMBATIVE} → entropic / destabilizing violence.
 *
 * <p><b>Channel status (C-remediation audit, 2026-11-12):</b>
 * <ul>
 *   <li><b>EXTRACTIVE</b> — <em>active</em>. Sources: MINING, DEEP_MINING, FORESTRY, BULK_BUILD.
 *       Downstream: {@link com.utdmod.tension.ModalState} →
 *       {@link com.utdmod.interpretation.ModalInterpretationEngine} →
 *       ecological stress and extractive bias in ore-type selection.
 *   <li><b>COMBATIVE</b> — <em>active</em>. Sources: COMBAT, PORTAL.
 *       Downstream: ModalState → ModalInterpretationEngine → entropic dominance signature.
 *   <li><b>THERMAL</b> — <em>inactive / reserved</em>. No event sources wired.
 *       Contribution is zero for every {@link com.utdmod.research.PerturbationType}.
 *       No downstream effect. Reserved for future thermal event mapping; do not
 *       describe as an operational environmental subsystem.
 *   <li><b>ARCANE</b> — <em>active</em>. Sources: ENCHANT, RITUAL, PORTAL.
 *       Downstream: ModalState → ModalInterpretationEngine → arcane dominance signature.
 *   <li><b>BIOLOGICAL</b> — <em>active</em>. Sources: FORESTRY, SLEEP.
 *       Downstream: ModalState → ModalInterpretationEngine → biological dominance signature.
 *   <li><b>HYDROLOGICAL</b> — <em>inactive / reserved</em>. No event sources wired.
 *       Contribution is zero for every {@link com.utdmod.research.PerturbationType}.
 *       No downstream effect. Reserved for future hydrological event mapping; do not
 *       describe as an operational environmental subsystem.
 * </ul>
 *
 * <p><b>Movement aspect</b>: there is no MOVEMENT aspect channel. Movement perturbations
 * exist ({@link com.utdmod.research.PerturbationType#MOVEMENT}) but their contribution
 * vector is all-zero — movement does not feed into any aspect channel. This is by design,
 * not an omission.
 */
public enum AspectType {
    /** Industrial / extractive activity (mining, quarry, machinery). Legacy NBT key: {@code extractive}. <b>Active.</b> */
    EXTRACTIVE(0, 0.001, "industrial", "extractive"),
    /** Entropic / combative disturbance. Legacy NBT key: {@code combative}. <b>Active.</b> */
    COMBATIVE(1, 0.002, "entropic", "combative"),
    /** Thermal channel. <b>Inactive / reserved</b> — no event sources wired, contribution always zero. */
    THERMAL(2, 0.0015, "thermal", "thermal"),
    /** Arcane / ritual disturbance. <b>Active.</b> */
    ARCANE(3, 0.001, "arcane", "arcane"),
    /** Biological / ecological activity. <b>Active.</b> */
    BIOLOGICAL(4, 0.001, "biological", "biological"),
    /** Hydrological channel. <b>Inactive / reserved</b> — no event sources wired, contribution always zero. */
    HYDROLOGICAL(5, 0.0012, "hydrological", "hydrological");

    public final int index;
    /**
     * Default per-step decay coefficient for this aspect channel.
     *
     * <p><b>Units: dimensionless per integration step (0.25 s).</b>
     * This is Formulation A as defined in the owner-approved dimensional contract
     * (OD — Modal Decay Units, 2026-12-05). The effective half-life in game-seconds is:
     * <pre>  t₁/₂ = 0.25 · ln(2) / defaultDecayRate</pre>
     * This is NOT a per-second rate; do not compute {@code ln(2) / defaultDecayRate} and
     * interpret the result as seconds — that would give a value 4× too large.
     * See {@link com.utdmod.tension.ModalState#integrateStep} for the full equation.
     */
    public final double defaultDecayRate;
    /** Stable contract id (industrial, entropic, …). */
    public final String contractId;
    /** NBT / persistence key (includes legacy extractive/combative). */
    public final String nbtKey;

    public static final int COUNT = 6;
    public static final byte NBT_VERSION = 2;

    AspectType(int index, double defaultDecayRate, String contractId, String nbtKey) {
        this.index = index;
        this.defaultDecayRate = defaultDecayRate;
        this.contractId = contractId;
        this.nbtKey = nbtKey;
    }

    /** Resolve by contract id or legacy NBT key; unknown → null. */
    public static AspectType fromId(String id) {
        if (id == null || id.isEmpty()) {
            return null;
        }
        String key = id.trim().toLowerCase();
        for (AspectType a : values()) {
            if (a.contractId.equals(key) || a.nbtKey.equals(key) || a.name().equalsIgnoreCase(key)) {
                return a;
            }
        }
        return null;
    }
}
