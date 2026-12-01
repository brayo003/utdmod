package com.utdmod.client.ui;

import com.utdmod.client.TensionSyncState;
import com.utdmod.client.visual.ClientRegionPresentation;
import net.fabricmc.api.EnvType;
import net.fabricmc.api.Environment;
import net.minecraft.client.MinecraftClient;
import net.fabricmc.fabric.api.client.rendering.v1.HudRenderCallback;
import net.minecraft.client.gui.DrawContext;

@Environment(EnvType.CLIENT)
public class TensionHud {

    /**
     * Player-facing layout (Phase 9.1, G-18):
     * <ul>
     *   <li>Default view: tension, a compact region status line, and storm warning. The region
     *       line appears automatically once a region has formed, so formed state is visible
     *       without a debug key.</li>
     *   <li>Detailed view (H): research counters, substrate depth/transport, modal intensities
     *       and full region metadata. Terminology is unchanged; only placement and gating
     *       changed, and no simulation value or threshold is affected.</li>
     * </ul>
     */
    public static void register() {
        HudRenderCallback.EVENT.register((context, tickDelta) -> {
            ClientRegionPresentation.renderOverlay(context, tickDelta);
            renderHud(context);
        });
    }

    /** Kept for callers that push state without going through {@link TensionSyncState} only. */
    public static void updateTension(double tension, boolean storm) {
        TensionSyncState.applySnapshot(tension, storm);
    }

    private static void renderHud(DrawContext context) {
        MinecraftClient mc = MinecraftClient.getInstance();
        if (mc.player == null) return;

        float tGlobal = (float) TensionSyncState.CLIENT_TENSION;
        float tLocal = (float) TensionSyncState.CLIENT_LOCAL_TENSION;
        float tFeel = (float) TensionSyncState.perceivedTension();
        boolean storm = TensionSyncState.CLIENT_STORM;

        int tensionColor = tFeel > 1.5f ? 0xFF5555 : tFeel > 1.0f ? 0xFFFF55 : 0x55FF55;
        context.drawText(mc.textRenderer,
            String.format("Tension %.2f  local %.2f", tGlobal, tLocal),
            10, 10, tensionColor, true);

        // Compact, player-facing region status. A region is "formed" when the server has sent a
        // non-zero chunk count for the player's current position.
        int regionChunkCount = Math.max(TensionSyncState.CLIENT_REGION_CHUNK_COUNT,
            TensionSyncState.CLIENT_RESEARCH_REGION_CHUNK_COUNT);
        if (regionChunkCount > 0) {
            int stateOrdinal = Math.max(0, Math.min(TensionSyncState.CLIENT_REGION_STATE,
                com.utdmod.core.RegionState.values().length - 1));
            String stateName = com.utdmod.core.RegionState.values()[stateOrdinal].name();
            String regionLine = com.utdmod.client.RegionHudConfig.SHOW_REGION_HUD
                ? String.format("Region %d  %s  %d chunks  age %d",
                    TensionSyncState.CLIENT_REGION_ID, stateName, regionChunkCount,
                    TensionSyncState.CLIENT_REGION_AGE)
                : "Region formed";
            context.drawText(mc.textRenderer, regionLine, 10, 22, 0xCCE6FF, true);
        } else {
            context.drawText(mc.textRenderer, "No region here", 10, 22, 0xAAAAAA, true);
        }

        if (storm) {
            context.drawText(mc.textRenderer, "Storm active", 10, 34, 0xFF5555, true);
        }

        if (!com.utdmod.client.RegionHudConfig.SHOW_DETAILED_HUD) {
            return;
        }

        int y = 50;
        String researchMode = TensionSyncState.CLIENT_RESEARCH_MODE;
        String narrative = TensionSyncState.CLIENT_RESEARCH_NARRATIVE;
        context.drawText(mc.textRenderer, "Research: " + researchMode, 10, y, 0x88CCFF, true);
        y += 12;
        context.drawText(mc.textRenderer, String.format(
            "Regions %d  largest %d  scars %d  waves %d  osc %d",
            TensionSyncState.CLIENT_RESEARCH_ACTIVE_REGIONS,
            TensionSyncState.CLIENT_RESEARCH_LARGEST_REGION_CHUNKS,
            TensionSyncState.CLIENT_RESEARCH_SCAR_COUNT,
            TensionSyncState.CLIENT_RESEARCH_WAVE_COUNT,
            TensionSyncState.CLIENT_RESEARCH_OSCILLATION_COUNT), 10, y, 0xFFFFFF, true);
        y += 12;
        context.drawText(mc.textRenderer, String.format(
            "Substrate depth %.3f  transport (%.2f, %.2f)",
            TensionSyncState.CLIENT_RESEARCH_FIELD_DEPTH_MEAN,
            TensionSyncState.CLIENT_RESEARCH_TRANSPORT_X,
            TensionSyncState.CLIENT_RESEARCH_TRANSPORT_Z), 10, y, 0xFFFFFF, true);
        y += 12;

        double extractive = TensionSyncState.CLIENT_MODAL_EXTRACTIVE;
        double combative = TensionSyncState.CLIENT_MODAL_COMBATIVE;
        if (extractive > 0.01 || combative > 0.01) {
            int extractColor = extractive > 0.6 ? 0xFFAA00
                : extractive > 0.3 ? 0xFFFF55 : 0xAAFFAA;
            int combatColor = combative > 0.6 ? 0xFF5555
                : combative > 0.3 ? 0xFF8844 : 0xFFCCAA;
            String dominant = TensionSyncState.CLIENT_MODAL_DOMINANT;
            context.drawText(mc.textRenderer, String.format(
                "Modal EXT %.2f  CMB %.2f  [%s]",
                extractive, combative, dominant.isBlank() ? "neutral" : dominant),
                10, y, extractive >= combative ? extractColor : combatColor, true);
            y += 12;
        }

        if (regionChunkCount > 0) {
            context.drawText(mc.textRenderer, String.format(
                "Region detail  maturity %.3f  avg tension %.3f",
                TensionSyncState.CLIENT_REGION_MATURITY,
                TensionSyncState.CLIENT_REGION_AVG), 10, y, 0xFFFFFF, true);
            y += 12;
        }

        if (!narrative.isBlank()) {
            context.drawText(mc.textRenderer, narrative, 10, y, 0xFFFFFF, true);
        }
    }
}
