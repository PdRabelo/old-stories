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
import net.minecraft.util.FastColor;
import software.bernie.geckolib.cache.object.BakedGeoModel;
import software.bernie.geckolib.renderer.GeoRenderer;
import software.bernie.geckolib.renderer.layer.GeoRenderLayer;

/**
 * Pele de pedra de um mob com poleiro dormente: redesenha o modelo com "&lt;textura&gt;_stone.png" por cima, com
 * opacidade = {@link GeoRpgMob#getStoneFactor} (1 na estátua, cai a 0 no despertar, volta a 1 no pouso). Só
 * desenha quando a textura de pedra existe ao lado da textura do mob (a forja gera com {@code m.stone_skin}).
 */
public class StoneSkinLayer extends GeoRenderLayer<GeoRpgMob> {
    private final Map<ResourceLocation, ResourceLocation> stoneTextures = new HashMap<>();

    public StoneSkinLayer(GeoRenderer<GeoRpgMob> renderer) {
        super(renderer);
    }

    /** "x.png" → "x_stone.png", ou null se o arquivo não existe. */
    @Nullable
    private ResourceLocation stoneTexture(GeoRpgMob mob) {
        ResourceLocation base = getTextureResource(mob);
        return stoneTextures.computeIfAbsent(base, tex -> {
            String path = tex.getPath();
            String stonePath = path.endsWith(".png") ? path.substring(0, path.length() - 4) + "_stone.png" : path + "_stone";
            ResourceLocation stone = ResourceLocation.fromNamespaceAndPath(tex.getNamespace(), stonePath);
            return Minecraft.getInstance().getResourceManager().getResource(stone).isPresent() ? stone : null;
        });
    }

    @Override
    public void render(PoseStack poseStack, GeoRpgMob animatable, BakedGeoModel bakedModel,
                       @Nullable RenderType renderType, MultiBufferSource bufferSource,
                       @Nullable VertexConsumer buffer, float partialTick, int packedLight, int packedOverlay) {
        float stone = animatable.getStoneFactor();
        if (stone <= 0.01F) {
            return;
        }
        ResourceLocation texture = stoneTexture(animatable);
        if (texture == null) {
            return;
        }
        RenderType type = RenderType.entityTranslucent(texture);
        int colour = FastColor.ARGB32.color(Math.round(Math.min(1F, stone) * 255), 255, 255, 255);
        getRenderer().reRender(bakedModel, poseStack, bufferSource, animatable, type, bufferSource.getBuffer(type),
                partialTick, packedLight, packedOverlay, colour);
    }
}
