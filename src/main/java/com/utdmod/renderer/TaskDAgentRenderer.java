package com.utdmod.renderer;

import com.utdmod.entity.TaskDAgentEntity;
import net.minecraft.client.render.entity.EntityRenderer;
import net.minecraft.client.render.entity.EntityRendererFactory;
import net.minecraft.util.Identifier;

/** Headless Task D agent renderer; visible role labels identify the three server entities. */
public final class TaskDAgentRenderer extends EntityRenderer<TaskDAgentEntity> {
    private static final Identifier TEXTURE = new Identifier("minecraft", "textures/misc/white.png");

    public TaskDAgentRenderer(EntityRendererFactory.Context context) {
        super(context);
        shadowRadius = 0.0f;
    }

    @Override
    public Identifier getTexture(TaskDAgentEntity entity) {
        return TEXTURE;
    }
}
