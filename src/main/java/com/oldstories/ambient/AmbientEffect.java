package com.oldstories.ambient;

import java.util.List;

import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import com.oldstories.data.DataDefinitions;
import com.oldstories.fx.FxNet;

import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.ResourceKey;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.level.biome.Biome;
import net.minecraft.world.phys.Vec3;

/**
 * Efeito de ambiente de um bioma: uma rajada de vento, um borrifo de mar, cinza no ar.
 *
 * Arquivo em `data/oldstories/oldstories/ambient/&lt;id&gt;.json`:
 *
 * <pre>
 * {
 *   "name": "Vento do campo",
 *   "biomes": ["oldstories:campo", "oldstories:floresta"],
 *   "fx": "oldstories:wind_field",
 *   "interval_ticks": 70,
 *   "chance": 0.7,
 *   "distance": 7.0,
 *   "spread": 4.0,
 *   "sky_only": true,
 *   "push": 0.0
 * }
 * </pre>
 *
 * O efeito nasce **a barlavento** do jogador, a `distance` blocos, e anda na direção do vento: é
 * o próprio script de FX que leva as partículas até ele. `push` (blocos por tick) dá um empurrão
 * de leve no jogador quando a rajada passa; zero deixa o vento só visual.
 */
public record AmbientEffect(String name, List<ResourceLocation> biomes, ResourceLocation fx,
                            int intervalTicks, float chance, float distance, float spread,
                            boolean skyOnly, float push) {

    public static final Codec<AmbientEffect> CODEC = RecordCodecBuilder.create(instance -> instance.group(
            Codec.STRING.optionalFieldOf("name", "").forGetter(AmbientEffect::name),
            ResourceLocation.CODEC.listOf().fieldOf("biomes").forGetter(AmbientEffect::biomes),
            ResourceLocation.CODEC.fieldOf("fx").forGetter(AmbientEffect::fx),
            Codec.intRange(5, 12_000).optionalFieldOf("interval_ticks", 80).forGetter(AmbientEffect::intervalTicks),
            Codec.floatRange(0F, 1F).optionalFieldOf("chance", 1F).forGetter(AmbientEffect::chance),
            Codec.floatRange(0F, 32F).optionalFieldOf("distance", 7F).forGetter(AmbientEffect::distance),
            Codec.floatRange(0F, 32F).optionalFieldOf("spread", 4F).forGetter(AmbientEffect::spread),
            Codec.BOOL.optionalFieldOf("sky_only", true).forGetter(AmbientEffect::skyOnly),
            Codec.floatRange(0F, 0.5F).optionalFieldOf("push", 0F).forGetter(AmbientEffect::push)
    ).apply(instance, AmbientEffect::new));

    public static final DataDefinitions<AmbientEffect> DEFINITIONS =
            new DataDefinitions<>("oldstories/ambient", CODEC, "ambiente");

    /**
     * A direção do vento do mundo inteiro: uma só, igual para todos os jogadores, girando devagar.
     *
     * Não é aleatória por jogador de propósito — vento que muda de direção a cada rajada não
     * parece vento. A volta completa leva algumas horas de jogo, com uma oscilação por cima para
     * não ficar uma rotação certinha.
     */
    public static Vec3 windDirection(ServerLevel level) {
        double t = level.getGameTime();
        double angle = t / 9000.0 * Math.PI * 2 + Math.sin(t / 2400.0) * 0.6;
        return new Vec3(Math.cos(angle), 0, Math.sin(angle));
    }

    public boolean appliesTo(ServerLevel level, BlockPos pos) {
        if (skyOnly && !level.canSeeSky(pos)) {
            return false;
        }
        var holder = level.getBiome(pos);
        for (ResourceLocation id : biomes) {
            if (holder.is(ResourceKey.create(Registries.BIOME, id))) {
                return true;
            }
        }
        return false;
    }

    /** Solta uma rajada a barlavento do jogador e, se for o caso, empurra ele de leve. */
    public void playNear(ServerLevel level, ServerPlayer player, Vec3 wind) {
        double sideways = (level.getRandom().nextDouble() - 0.5) * spread;
        Vec3 side = new Vec3(-wind.z, 0, wind.x);
        Vec3 origin = player.position().subtract(wind.scale(distance)).add(side.scale(sideways));
        FxNet.play(level, fx, origin, wind);
        if (push > 0) {
            player.push(wind.x * push, 0, wind.z * push);
            player.hurtMarked = true;
        }
    }
}
