package com.utdmod.integration.jade;

import net.minecraft.text.Text;
import net.minecraft.util.Identifier;

import snownee.jade.api.BlockAccessor;
import snownee.jade.api.IBlockComponentProvider;
import snownee.jade.api.ITooltip;
import snownee.jade.api.config.IPluginConfig;

/**
 * Jade client component provider that renders the UTD tooltip section for block targets (G-03 /
 * S5-C).
 *
 * <p>Kept in its own class so the client-only Jade types it touches are never resolved on a
 * dedicated server: {@link UTDJadePlugin#registerClient} is only invoked by Jade on a physical
 * client. The provider reads only the server-synchronized {@code NbtCompound} — it never queries
 * UTD state directly, so the displayed values are always server-authoritative.
 *
 * <p>Registered for {@code Block.class} so it works for both block-entity and plain blocks.
 * However, the server data provider ({@link UTDBlockServerDataProvider}) is only registered for
 * {@code BlockEntity.class}, so plain blocks without a block entity will not receive UTD server
 * data through Jade's server→client sync path. This is a Jade API limitation, not a UTD design
 * choice. The entity tooltip ({@link UTDClientTooltip}) remains the uniformly available path.
 *
 * <p>Presentation is delegated to the companion-free {@link JadeTooltipModel}; this class only wraps
 * the produced lines in {@link Text}.
 */
public final class UTDBlockClientTooltip implements IBlockComponentProvider {

    public static final UTDBlockClientTooltip INSTANCE = new UTDBlockClientTooltip();

    private UTDBlockClientTooltip() {}

    @Override
    public void appendTooltip(ITooltip tooltip, BlockAccessor accessor, IPluginConfig config) {
        JadeSnapshotView view = JadeSnapshotCodec.read(accessor.getServerData());
        if (view == null) {
            return; // no UTD payload was synchronized: render nothing rather than a fabricated zero
        }
        for (String line : JadeTooltipModel.lines(view)) {
            tooltip.add(Text.literal(line));
        }
    }

    @Override
    public Identifier getUid() {
        return UTDBlockServerDataProvider.UID;
    }
}