package com.utdmod.integration.jade;

import net.minecraft.block.Block;
import net.minecraft.block.entity.BlockEntity;
import net.minecraft.entity.Entity;

import snownee.jade.api.IWailaClientRegistration;
import snownee.jade.api.IWailaCommonRegistration;
import snownee.jade.api.IWailaPlugin;
import snownee.jade.api.WailaPlugin;

/**
 * UTD Jade plugin, discovered through the Fabric {@code jade} entrypoint (Phase G, G-E).
 *
 * <p>Jade resolves this class itself via
 * {@code FabricLoader.getEntrypointContainers("jade", IWailaPlugin.class)} — the same mechanism it
 * uses for its own bundled addons. Because the {@code jade} entrypoint is only ever resolved by
 * Jade, UTD referencing it here adds no eager dependency: with Jade absent the class is simply never
 * loaded.
 *
 * <p>Lifecycle matches Jade's contract exactly: {@link #register} runs on both a dedicated server
 * and a client, so the server-side data provider is always installed; {@link #registerClient} runs
 * only on a physical client, which keeps the client-only component class out of the server class
 * graph (blaac §19).
 *
 * <p>G-03 / S5-C: three registration pairs cover different target types:
 * <ul>
 *   <li>Entity target: universally available, no block-entity required. Server data provider
 *       {@link UTDServerDataProvider} + client component {@link UTDClientTooltip}.</li>
 *   <li>Block-entity target: server data provider {@link UTDBlockServerDataProvider} registered
 *       for {@code BlockEntity.class} + client component {@link UTDBlockClientTooltip} registered
 *       for {@code Block.class}. Works for any block with a block entity (e.g. ritual block,
 *       chests, furnaces).</li>
 *   <li>Plain terrain block target: client component {@link UTDBlockClientTooltip} registered
 *       for {@code Block.class} receives server data only when a block entity is present at the
 *       target position (Jade's block data path requires a block entity to invoke the server
 *       provider). This Jade API limitation is documented here and not hidden.</li>
 * </ul>
 */
@WailaPlugin
public final class UTDJadePlugin implements IWailaPlugin {

    @Override
    public void register(IWailaCommonRegistration registration) {
        registration.registerEntityDataProvider(UTDServerDataProvider.INSTANCE, Entity.class);
        registration.registerBlockDataProvider(UTDBlockServerDataProvider.INSTANCE, BlockEntity.class);
        com.utdmod.UTDMod.LOGGER.info(
            "[UTD] Jade integration registered: server data providers for entity and block-entity targets");
    }

    @Override
    public void registerClient(IWailaClientRegistration registration) {
        registration.registerEntityComponent(UTDClientTooltip.INSTANCE, Entity.class);
        registration.registerBlockComponent(UTDBlockClientTooltip.INSTANCE, Block.class);
    }
}
