package com.utdmod.integration.jade;

import net.minecraft.text.Text;
import net.minecraft.util.Identifier;

import snownee.jade.api.EntityAccessor;
import snownee.jade.api.IEntityComponentProvider;
import snownee.jade.api.ITooltip;
import snownee.jade.api.config.IPluginConfig;

/**
 * Jade client component provider that renders the UTD tooltip section (Phase G, G-E).
 *
 * <p>Kept in its own class so the client-only Jade types it touches are never resolved on a
 * dedicated server: {@link UTDJadePlugin#registerClient} is only invoked by Jade on a physical
 * client. The provider reads only the server-synchronized {@code NbtCompound} — it never queries
 * UTD state directly, so the displayed values are always server-authoritative.
 *
 * <p>Presentation is delegated to the companion-free {@link JadeTooltipModel}; this class only wraps
 * the produced lines in {@link Text}.
 */
public final class UTDClientTooltip implements IEntityComponentProvider {

    public static final UTDClientTooltip INSTANCE = new UTDClientTooltip();

    private UTDClientTooltip() {}

    @Override
    public void appendTooltip(ITooltip tooltip, EntityAccessor accessor, IPluginConfig config) {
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
        return UTDServerDataProvider.UID;
    }
}
