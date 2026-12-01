package com.utdmod.tension;

import com.utdmod.research.AspectContributionTable;
import com.utdmod.research.PerturbationType;
import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.*;

/**
 * C-remediation tests: verify active/inactive aspect channel status.
 *
 * <p>C1/C2: THERMAL and HYDROLOGICAL must produce zero contribution for every
 * perturbation type — they are inactive/reserved channels with no event sources.
 *
 * <p>C3: Active channels (EXTRACTIVE, COMBATIVE, ARCANE, BIOLOGICAL) must produce
 * nonzero contributions for their wired event types and must be distinguishable
 * in the contribution vector.
 */
class AspectChannelStatusTest {

  /**
   * C2: THERMAL must be zero for every perturbation type.
   * Regression: if someone wires a thermal event source, this test will fail
   * and force a conscious decision to mark THERMAL as active.
   */
  @Test
  void thermalIsInactiveForAllPerturbationTypes() {
    for (PerturbationType type : PerturbationType.values()) {
      double[] vec = AspectContributionTable.forPerturbationType(type);
      assertEquals(0.0, vec[AspectType.THERMAL.index], 1e-15,
          "THERMAL must be zero for " + type + " — it is an inactive/reserved channel");
    }
  }

  /**
   * C2: HYDROLOGICAL must be zero for every perturbation type.
   * Regression: if someone wires a hydrological event source, this test will fail.
   */
  @Test
  void hydrologicalIsInactiveForAllPerturbationTypes() {
    for (PerturbationType type : PerturbationType.values()) {
      double[] vec = AspectContributionTable.forPerturbationType(type);
      assertEquals(0.0, vec[AspectType.HYDROLOGICAL.index], 1e-15,
          "HYDROLOGICAL must be zero for " + type + " — it is an inactive/reserved channel");
    }
  }

  /**
   * C3: EXTRACTIVE is active — MINING produces a nonzero EXTRACTIVE contribution.
   * The EXTRACTIVE channel feeds into ModalState → ModalInterpretationEngine →
   * ecological stress and ore-type extractive bias.
   */
  @Test
  void extractiveIsActiveForMining() {
    double[] vec = AspectContributionTable.forPerturbationType(PerturbationType.MINING);
    assertTrue(vec[AspectType.EXTRACTIVE.index] > 0.0,
        "MINING must produce a positive EXTRACTIVE contribution — channel is active");
  }

  /**
   * C3: COMBATIVE is active — COMBAT produces a nonzero COMBATIVE contribution.
   * The COMBATIVE channel feeds into ModalState → ModalInterpretationEngine →
   * entropic dominance signature.
   */
  @Test
  void combativeIsActiveForCombat() {
    double[] vec = AspectContributionTable.forPerturbationType(PerturbationType.COMBAT);
    assertTrue(vec[AspectType.COMBATIVE.index] > 0.0,
        "COMBAT must produce a positive COMBATIVE contribution — channel is active");
  }

  /**
   * C3: ARCANE is active — ENCHANT and RITUAL produce nonzero ARCANE contributions.
   */
  @Test
  void arcaneIsActiveForEnchantAndRitual() {
    double[] enchant = AspectContributionTable.forPerturbationType(PerturbationType.ENCHANT);
    assertTrue(enchant[AspectType.ARCANE.index] > 0.0,
        "ENCHANT must produce a positive ARCANE contribution — channel is active");

    double[] ritual = AspectContributionTable.forPerturbationType(PerturbationType.RITUAL);
    assertTrue(ritual[AspectType.ARCANE.index] > 0.0,
        "RITUAL must produce a positive ARCANE contribution — channel is active");
  }

  /**
   * C3: BIOLOGICAL is active — FORESTRY and SLEEP produce nonzero BIOLOGICAL contributions.
   */
  @Test
  void biologicalIsActiveForForestryAndSleep() {
    double[] forestry = AspectContributionTable.forPerturbationType(PerturbationType.FORESTRY);
    assertTrue(forestry[AspectType.BIOLOGICAL.index] > 0.0,
        "FORESTRY must produce a positive BIOLOGICAL contribution — channel is active");

    double[] sleep = AspectContributionTable.forPerturbationType(PerturbationType.SLEEP);
    assertTrue(sleep[AspectType.BIOLOGICAL.index] > 0.0,
        "SLEEP must produce a positive BIOLOGICAL contribution — channel is active");
  }

  /**
   * C3: Active channels are distinguishable in the contribution vector.
   * MINING and COMBAT must not produce the same vector — they map to different
   * aspect channels.  If all channels collapsed into a shared scalar, the vectors
   * would be indistinguishable.
   */
  @Test
  void activeChannelsAreDistinguishable() {
    double[] mining = AspectContributionTable.forPerturbationType(PerturbationType.MINING);
    double[] combat = AspectContributionTable.forPerturbationType(PerturbationType.COMBAT);
    double[] enchant = AspectContributionTable.forPerturbationType(PerturbationType.ENCHANT);

    // Mining → EXTRACTIVE, Combat → COMBATIVE, Enchant → ARCANE
    assertTrue(mining[AspectType.EXTRACTIVE.index] > 0.0);
    assertEquals(0.0, mining[AspectType.COMBATIVE.index], 1e-15);
    assertEquals(0.0, mining[AspectType.ARCANE.index], 1e-15);

    assertTrue(combat[AspectType.COMBATIVE.index] > 0.0);
    assertEquals(0.0, combat[AspectType.EXTRACTIVE.index], 1e-15);
    assertEquals(0.0, combat[AspectType.ARCANE.index], 1e-15);

    assertTrue(enchant[AspectType.ARCANE.index] > 0.0);
    assertEquals(0.0, enchant[AspectType.EXTRACTIVE.index], 1e-15);
    assertEquals(0.0, enchant[AspectType.COMBATIVE.index], 1e-15);
  }

  /**
   * C2: MOVEMENT perturbation type produces an all-zero contribution vector.
   * There is no MOVEMENT aspect channel — movement does not feed any aspect.
   * This is by design, not an omission.
   */
  @Test
  void movementProducesZeroAspectContribution() {
    double[] vec = AspectContributionTable.forPerturbationType(PerturbationType.MOVEMENT);
    for (AspectType aspect : AspectType.values()) {
      assertEquals(0.0, vec[aspect.index], 1e-15,
          "MOVEMENT must not contribute to " + aspect + " — no movement aspect channel exists");
    }
  }
}
