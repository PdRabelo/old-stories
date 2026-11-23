package com.oldstories.client.render;

import java.util.HashMap;
import java.util.Map;

import com.oldstories.entity.RpgMob;

import net.minecraft.client.model.HumanoidModel;
import net.minecraft.client.model.geom.ModelLayers;
import net.minecraft.client.renderer.entity.EntityRendererProvider;
import net.minecraft.client.renderer.entity.HumanoidMobRenderer;
import net.minecraft.resources.ResourceLocation;

/**
 * Renderiza todos os mobs do mod com um modelo humanoide e a textura definida no JSON.
 * Provisório: modelos próprios (GeckoLib) quando houver arte.
 * O tamanho vem do atributo de escala, que o Minecraft já aplica no modelo e na hitbox.
 */
public class RpgMobRenderer extends HumanoidMobRenderer<RpgMob, HumanoidModel<RpgMob>> {
    private static final ResourceLocation FALLBACK = ResourceLocation.parse(RpgMob.DEFAULT_TEXTURE);
    private final Map<String, ResourceLocation> textureCache = new HashMap<>();

    public RpgMobRenderer(EntityRendererProvider.Context context) {
        super(context, new HumanoidModel<>(context.bakeLayer(ModelLayers.ZOMBIE)), 0.5F);
    }

    @Override
    public ResourceLocation getTextureLocation(RpgMob mob) {
        return textureCache.computeIfAbsent(mob.getTexture(), texture -> {
            ResourceLocation parsed = ResourceLocation.tryParse(texture);
            return parsed == null ? FALLBACK : parsed;
        });
    }
}
