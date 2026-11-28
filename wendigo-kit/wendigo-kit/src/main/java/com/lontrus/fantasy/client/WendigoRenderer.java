package com.lontrus.fantasy.client;

import com.lontrus.fantasy.LontrusFantasy;
import com.lontrus.fantasy.client.model.WendigoModel;
import com.lontrus.fantasy.client.model.WendigoRenderState;
import com.lontrus.fantasy.entity.WendigoEntity;
import com.mojang.blaze3d.vertex.PoseStack;

import net.minecraft.client.renderer.entity.EntityRendererProvider;
import net.minecraft.client.renderer.entity.MobRenderer;
import net.minecraft.client.renderer.entity.layers.EyesLayer;
import net.minecraft.client.renderer.rendertype.RenderType;
import net.minecraft.client.renderer.rendertype.RenderTypes;
import net.minecraft.resources.Identifier;

public class WendigoRenderer extends MobRenderer<WendigoEntity, WendigoRenderState, WendigoModel> {
    private static final Identifier TEXTURE = LontrusFantasy.id("textures/entity/wendigo/wendigo.png");
    private static final Identifier GLOW_TEXTURE = LontrusFantasy.id("textures/entity/wendigo/wendigo_glow.png");
    private static final RenderType GLOW = RenderTypes.eyes(GLOW_TEXTURE);

    public WendigoRenderer(EntityRendererProvider.Context context) {
        super(context, new WendigoModel(context.bakeLayer(WendigoModel.LAYER)), 0.9F);
        // Pinpoint eyes burn in the dark (full-bright).
        addLayer(new EyesLayer<>(this) {
            @Override
            public RenderType renderType() {
                return GLOW;
            }
        });
    }

    /** The mesh is built at 2 units per pixel for a denser texture; this brings it back to world size. */
    @Override
    protected void scale(WendigoRenderState state, PoseStack poseStack) {
        float s = 1.0F / WendigoModel.MESH_SCALE;
        poseStack.scale(s, s, s);
    }

    @Override
    public WendigoRenderState createRenderState() {
        return new WendigoRenderState();
    }

    @Override
    public void extractRenderState(WendigoEntity entity, WendigoRenderState state, float partialTicks) {
        super.extractRenderState(entity, state, partialTicks);
        state.runAmount = entity.getRunAmount(partialTicks);
        state.idleOffset = (entity.getId() * 37) % 120;
        state.biteAnimationState.copyFrom(entity.biteAnimationState);
        state.swipeRightAnimationState.copyFrom(entity.swipeRightAnimationState);
        state.swipeLeftAnimationState.copyFrom(entity.swipeLeftAnimationState);
        state.screamAnimationState.copyFrom(entity.screamAnimationState);
    }

    @Override
    public Identifier getTextureLocation(WendigoRenderState state) {
        return TEXTURE;
    }
}
