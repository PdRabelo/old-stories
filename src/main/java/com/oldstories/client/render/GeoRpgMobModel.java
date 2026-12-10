package com.oldstories.client.render;

import java.util.HashMap;
import java.util.Map;
import java.util.WeakHashMap;

import com.oldstories.OldStories;
import com.oldstories.entity.GeoRpgMob;
import com.oldstories.entity.TexturedHumanoid;

import net.minecraft.resources.ResourceLocation;
import software.bernie.geckolib.animation.AnimationState;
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

    /** Balanço de cada mob (correntes, hastes, inclinação), que segue o movimento real dele. */
    private final Map<GeoRpgMob, DanglePhysics> dangle = new WeakHashMap<>();
    /** O giro mostrado da sombra presa no Eco (graus), que persegue o do servidor sem saltar. */
    private final Map<GeoRpgMob, float[]> echoShown = new WeakHashMap<>();
    /** O osso da sombra presa no modelo do campeão (R4: gira para onde o Eco mira). */
    private static final String ECHO_BONE = "shade_root";
    /** Quanto do caminho até a mira o giro anda por segundo (suavização). */
    private static final float ECHO_FOLLOW = 14F;

    private static ResourceLocation id(String value) {
        ResourceLocation parsed = ResourceLocation.tryParse(value);
        return parsed == null || value.isEmpty() ? MISSING : parsed;
    }

    /** Depois das animações: a física escreve nos ossos que nenhuma animação toca. */
    @Override
    public void setCustomAnimations(GeoRpgMob mob, long instanceId, AnimationState<GeoRpgMob> state) {
        super.setCustomAnimations(mob, instanceId, state);
        if (!mob.getDangleSource().isEmpty()) {
            dangle.computeIfAbsent(mob, key -> new DanglePhysics()).apply(mob, state.getPartialTick(),
                    name -> getAnimationProcessor().getBone(name));
        }
        echo(mob, state.getPartialTick());
    }

    /**
     * O Eco da fase 2 (R4): a sombra presa nas costas dele gira (em volta do eixo vertical do pivô dela) para onde o
     * impacto dela vai cair. O yaw do Minecraft cresce para a direita (horário visto de cima); o rotY do osso, para a
     * esquerda: daí o sinal trocado.
     */
    private void echo(GeoRpgMob mob, float partialTick) {
        float wanted = mob.getEchoYaw();
        float[] shown = echoShown.computeIfAbsent(mob, key -> new float[] {0F, Float.NaN});
        float time = mob.tickCount + partialTick;
        float dt = Float.isNaN(shown[1]) ? 0F : net.minecraft.util.Mth.clamp((time - shown[1]) / 20F, 0F, 0.1F);
        shown[1] = time;
        shown[0] += (wanted - shown[0]) * Math.min(1F, dt * ECHO_FOLLOW);
        if (Math.abs(shown[0]) < 0.05F) {
            return;
        }
        var bone = getAnimationProcessor().getBone(ECHO_BONE);
        if (bone != null) {
            bone.setRotY(bone.getRotY() - shown[0] * net.minecraft.util.Mth.DEG_TO_RAD);
        }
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
