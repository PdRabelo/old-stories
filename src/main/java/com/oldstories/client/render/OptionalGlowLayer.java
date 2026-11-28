package com.oldstories.client.render;

import java.util.HashMap;
import java.util.Map;

import org.jetbrains.annotations.Nullable;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.VertexConsumer;
import com.oldstories.entity.GeoRpgMob;

import net.minecraft.client.Minecraft;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.resources.ResourceLocation;
import software.bernie.geckolib.cache.object.BakedGeoModel;
import software.bernie.geckolib.cache.texture.AutoGlowingTexture;
import software.bernie.geckolib.renderer.GeoRenderer;
import software.bernie.geckolib.renderer.layer.AutoGlowingGeoLayer;

/**
 * Partes emissivas (olhos, feridas) de mobs GeckoLib. Só desenha quando existe a máscara
 * "&lt;textura&gt;_glowmask.png" ao lado da textura do mob; mobs sem máscara ficam como estão.
 * A máscara é gerada pela forja de arte (art/forge) com as cores acesas da paleta.
 */
public class OptionalGlowLayer extends AutoGlowingGeoLayer<GeoRpgMob> {
    private final Map<ResourceLocation, Boolean> hasMask = new HashMap<>();

    public OptionalGlowLayer(GeoRenderer<GeoRpgMob> renderer) {
        super(renderer);
    }

    private boolean hasMask(GeoRpgMob mob) {
        ResourceLocation texture = getTextureResource(mob);
        return hasMask.computeIfAbsent(texture, tex -> Minecraft.getInstance().getResourceManager()
                .getResource(AutoGlowingTexture.getEmissiveResource(tex)).isPresent());
    }

    @Override
    public void render(PoseStack poseStack, GeoRpgMob animatable, BakedGeoModel bakedModel,
                       @Nullable RenderType renderType, MultiBufferSource bufferSource,
                       @Nullable VertexConsumer buffer, float partialTick, int packedLight, int packedOverlay) {
        // Mais pedra que carne (estátua, ou o começo do despertar): os olhos ainda estão apagados.
        if (hasMask(animatable) && animatable.getStoneFactor() < 0.5F) {
            // Esta passada usa culling: frente e verso do card aparecem cada um do seu lado, sem disputa.
            GeoRpgMobRenderer geo = getRenderer() instanceof GeoRpgMobRenderer r ? r : null;
            if (geo != null) geo.drawBothCardFaces = true;
            try {
                super.render(poseStack, animatable, bakedModel, renderType, bufferSource, buffer, partialTick,
                        packedLight, packedOverlay);
            } finally {
                if (geo != null) geo.drawBothCardFaces = false;
            }
        }
    }
}
