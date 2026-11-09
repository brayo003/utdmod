package com.utdmod.interpretation;

import com.utdmod.tension.AspectType;
import com.utdmod.tension.ModalState;
import org.junit.jupiter.api.Test;
import static org.junit.jupiter.api.Assertions.*;

/**
 * Tests for modal interpretation engine.
 */
public class ModalInterpretationEngineTest {

    @Test
    public void D1_modalSemanticsReflectsAspectIntensities() {
        ModalState modal = new ModalState();
        modal.setIntensity(AspectType.EXTRACTIVE, 0.8);
        modal.setIntensity(AspectType.COMBATIVE, 0.1);
        ModalSemantics ms = ModalInterpretationEngine.compute(modal);

        assertTrue(ms.extractiveIntensity > 0.5, "EXTRACTIVE dominance > 0.5");
        assertTrue(ms.combativeIntensity < 0.5, "COMBATIVE < 0.5");
        assertEquals(AspectType.EXTRACTIVE, ms.dominantAspect, "Dominant is EXTRACTIVE");
    }

    @Test
    public void D2_bothAspectsPreservedNoErasure() {
        ModalState modal = new ModalState();
        modal.setIntensity(AspectType.EXTRACTIVE, 0.5);
        modal.setIntensity(AspectType.COMBATIVE, 0.5);
        ModalSemantics ms = ModalInterpretationEngine.compute(modal);

        assertTrue(ms.extractiveIntensity > 0.0, "EXTRACTIVE preserved");
        assertTrue(ms.combativeIntensity > 0.0, "COMBATIVE preserved");
        // No single dominant aspect erases the secondary
    }

    @Test
    public void D3_neutralModalStateProducesNeutralModalSemantics() {
        ModalState modal = new ModalState();  // all zeros
        ModalSemantics ms = ModalInterpretationEngine.compute(modal);

        assertEquals(0.0, ms.extractiveIntensity, 1e-12, "EXTRACTIVE zero");
        assertEquals(0.0, ms.combativeIntensity, 1e-12, "COMBATIVE zero");
        assertNull(ms.dominantAspect, "No dominant aspect");
    }

    @Test
    public void D4_nullModalStateProducesNull() {
        ModalSemantics ms = ModalInterpretationEngine.compute(null);
        assertNull(ms, "Null modal state produces null semantics");
    }
}
