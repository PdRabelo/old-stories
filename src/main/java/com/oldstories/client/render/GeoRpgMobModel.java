package com.oldstories.client.render;

import java.util.HashMap;
import java.util.Map;

import com.oldstories.OldStories;
import com.oldstories.entity.GeoRpgMob;
import com.oldstories.entity.TexturedHumanoid;

import net.minecraft.resources.ResourceLocation;
import software.bernie.geckolib.model.GeoModel;

/**
 * Arquivos do modelo a partir do id sincronizado pela entidade. Para "oldstories:corrupted_wolf":
 * geo/entity/corrupted_wolf.geo.json e animations/entity/corrupted_wolf.animation.json.
 * A textura é a do campo "texture" do JSON do mob.
 */
public class GeoRpgMobModel extends GeoModel<GeoRpgMob> {
    private static final ResourceLocation MISSING = ResourceLocation.fromNamespaceAndPath(OldStories.MODID, "missing");
    private static final ResourceLocation FALLBACK_TEXTURE = ResourceLocation.parse(TexturedHumanoid.DEFAULT_TEXTURE);

    private final Map<String, ResourceLocation> models = new HashMap<>();
    private final Map<String, ResourceLocation> animations = new HashMap<>();
    private final Map<String, ResourceLocation> textures = new HashMap<>();

    private static ResourceLocation id(String value) {
        ResourceLocation parsed = ResourceLocation.tryParse(value);
        return parsed == null || value.isEmpty() ? MISSING : parsed;
    }

    @Override
    public ResourceLocation getModelResource(GeoRpgMob mob) {
        return models.computeIfAbsent(mob.getModelId(),
                value -> id(value).withPath(path -> "geo/entity/" + path + ".geo.json"));
    }

    @Override
    public ResourceLocation getAnimationResource(GeoRpgMob mob) {
        return animations.computeIfAbsent(mob.getModelId(),
                value -> id(value).withPath(path -> "animations/entity/" + path + ".animation.json"));
    }

    @Override
    public ResourceLocation getTextureResource(GeoRpgMob mob) {
        return textures.computeIfAbsent(mob.getTexture(), value -> {
            ResourceLocation parsed = ResourceLocation.tryParse(value);
            return parsed == null ? FALLBACK_TEXTURE : parsed;
        });
    }
}
