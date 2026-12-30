package com.utdmod.client;

import com.utdmod.UTDMod;
import com.utdmod.client.audio.UTDAudioManager;
import com.utdmod.client.model.TensionWraithModel;
import com.utdmod.client.research.HarnessInterventionClient;
import com.utdmod.client.research.ResearchClientController;
import com.utdmod.client.ui.TensionHud;
import com.utdmod.client.visual.ClientRegionalAtmosphere;
import com.utdmod.client.visual.SubstrateOverlayRenderer;
import com.utdmod.client.visual.TensionSerpentRenderer;
import com.utdmod.network.ExperimentClientReportPacket;
import com.utdmod.network.ResearchSyncPacket;
import com.utdmod.network.SubstrateOverlayPacket;
import com.utdmod.network.TensionSyncPacket;
import com.utdmod.registry.ModEntities;
import com.utdmod.renderer.TaskDAgentRenderer;
import com.utdmod.renderer.TensionWraithRenderer;
import net.fabricmc.api.ClientModInitializer;
import net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents;
import net.fabricmc.fabric.api.client.networking.v1.ClientPlayConnectionEvents;
import net.fabricmc.fabric.api.client.rendering.v1.EntityModelLayerRegistry;
import net.fabricmc.fabric.api.client.rendering.v1.EntityRendererRegistry;
import net.minecraft.entity.mob.HostileEntity;

public class UTDModClient implements ClientModInitializer {

    @Override
    public void onInitializeClient() {
        // Client-only entity rendering. Without these registrations the
        // EntityRenderDispatcher looks up a null renderer for a tracked UTD
        // entity and throws a NullPointerException on the render thread.
        EntityModelLayerRegistry.registerModelLayer(
                TensionWraithModel.LAYER_LOCATION, TensionWraithModel::getTexturedModelData);
        EntityRendererRegistry.register(ModEntities.TENSION_WRAITH, TensionWraithRenderer::new);
        EntityRendererRegistry.register(ModEntities.TENSION_SERPENT, TensionSerpentRenderer::new);
        EntityRendererRegistry.register(ModEntities.TASKD_PRODUCER, TaskDAgentRenderer::new);
        EntityRendererRegistry.register(ModEntities.TASKD_RELAY, TaskDAgentRenderer::new);
        EntityRendererRegistry.register(ModEntities.TASKD_RECEIVER, TaskDAgentRenderer::new);
        UTDMod.LOGGER.info("[UTDMod] Registered entity renderers: tension_wraith, tension_serpent, " +
            "taskd_producer, taskd_relay, taskd_receiver (Task D agents render their role name only)");

        TensionSyncPacket.registerReceiver();
        ResearchSyncPacket.registerReceiver();
        com.utdmod.network.PresentationSyncPacket.registerReceiver();
        SubstrateOverlayPacket.registerReceiver();
        TensionHud.register();

        ResearchClientController.get().installHandlers();
        HarnessInterventionClient.get().installHandlers();

        ClientPlayConnectionEvents.JOIN.register((handler, sender, client) -> {
            ResearchClientController.get().onWorldJoin(client);
            HarnessInterventionClient.get().onWorldJoin(client);
        });
        ClientPlayConnectionEvents.DISCONNECT.register((handler, client) -> {
            ResearchClientController.get().onWorldJoin(client);
            HarnessInterventionClient.get().onWorldJoin(client);
        });

        TensionKeybind.register();
        ClientTickEvents.END_CLIENT_TICK.register(client -> {
            TensionKeybind.tick();
            TensionSyncState.tickSmoothing();
            ClientRegionalAtmosphere.tick(client);
            com.utdmod.client.visual.ClientRegionPresentation.tick(client);
            SubstrateOverlayRenderer.tick(client);
            ResearchClientController.get().tick(client);
            HarnessInterventionClient.get().tick(client);

            if (client.world != null && client.player != null && client.world.getTime() % 38 == 0L) {
                UTDAudioManager.updateAmbientSounds();
            }

            if (client.world != null && client.player != null && client.world.getTime() % 200 == 0L) {
                int hostiles = client.world.getEntitiesByClass(
                    HostileEntity.class,
                    client.player.getBoundingBox().expand(36.0),
                    e -> e.isAlive()
                ).size();
                ClientFeelingCounters.hostileNearLast = hostiles;
                if (client.getServer() != null) {
                    int audio = ClientFeelingCounters.audioTriggers;
                    ClientFeelingCounters.resetForReport();
                    ExperimentClientReportPacket.send(
                        client,
                        TensionSyncState.perceivedTension(),
                        audio,
                        ClientFeelingCounters.overlayIntensity,
                        hostiles
                    );
                }
            }
        });
    }
}
