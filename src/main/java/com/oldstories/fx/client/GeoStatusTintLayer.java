package com.oldstories.fx.client;

import org.jetbrains.annotations.Nullable;
import org.joml.Matrix4f;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.VertexConsumer;
import com.oldstories.client.render.GeoRpgMobRenderer;
import com.oldstories.effect.StatusVisuals;
import com.oldstories.entity.GeoRpgMob;
import com.oldstories.registry.ModAttachments;

import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.resources.ResourceLocation;
import software.bernie.geckolib.cache.object.BakedGeoModel;
import software.bernie.geckolib.renderer.layer.GeoRenderLayer;

/**
 * A {@link StatusTintLayer} dos mobs GeckoLib (o renderizador deles não é um {@code LivingEntityRenderer} e o
 * {@code AddLayers} não os alcança): o modelo de novo, multiplicado pela cor do status. A altura de cada vértice sai da
 * pose guardada no começo do desenho (origem nos pés), já com a animação e a escala do mob.
 */
public final class GeoStatusTintLayer extends GeoRenderLayer<GeoRpgMob> {
    private final GeoRpgMobRenderer geo;

    public GeoStatusTintLayer(GeoRpgMobRenderer renderer) {
        super(renderer);
        this.geo = renderer;
    }

    @Override
    public void render(PoseStack poseStack, GeoRpgMob mob, BakedGeoModel bakedModel, @Nullable RenderType renderType,
                       MultiBufferSource bufferSource, @Nullable VertexConsumer buffer, float partialTick,
                       int packedLight, int packedOverlay) {
        if (mob.isInvisible()) {
            return;
        }
        StatusVisuals visuals = mob.getExistingData(ModAttachments.STATUS_VISUALS).orElse(null);
        if (visuals == null || visuals.isEmpty()) {
            return;
        }
        long now = mob.level().getGameTime() - StatusTintLayer.GRACE_TICKS;
        for (StatusVisuals.Entry entry : visuals.entries()) {
            StatusFxDefinitions.StatusFx def = StatusFxDefinitions.get(entry.id());
            if (def == null || def.tint() == null || !visuals.has(entry.id(), now)) {
                continue;
            }
            ResourceLocation texture = getTextureResource(mob);
            ResourceLocation dirt = def.tint().dirt() > 0 ? DirtTextures.get(texture, def.tint()) : null;
            RenderType type = RenderType.entityTranslucent(dirt != null ? dirt : texture);
            VertexConsumer tinted = new StatusTintLayer.Tinted(bufferSource.getBuffer(type),
                    new Matrix4f(geo.feetPose()).invert(), 0F, 1F, mob.getBbHeight(), def.tint(),
                    dirt != null);
            getRenderer().reRender(bakedModel, poseStack, bufferSource, mob, type, tinted, partialTick, packedLight,
                    packedOverlay, -1);
        }
    }
}
