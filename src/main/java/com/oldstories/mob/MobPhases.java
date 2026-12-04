package com.oldstories.mob;

import java.util.List;
import java.util.Optional;

import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import com.oldstories.mob.fx.Burst;
import com.oldstories.mob.fx.SoundSpec;

import net.minecraft.resources.ResourceLocation;

/**
 * Segunda fase de um mob ("phases" dentro de "model"). Quando a vida cai a "health_fraction", o ataque em curso é
 * cancelado e o mob toca "transition_anim" por "transition_ticks", sem levar dano. Em "burst_tick" vem o estouro:
 * "burst_sounds", "burst_particles", o efeito V2 "burst_fx", o empurrão em quem está a "push_radius" blocos e a
 * troca para a textura "texture". Depois disso:
 * <ul>
 * <li>os ataques de "locked_attacks" (nomes de "anim") passam a valer;</li>
 * <li>os de "retired_attacks" deixam de sair (trocados por versões mais fortes);</li>
 * <li>"opener" é o primeiro golpe da fase nova;</li>
 * <li>o intervalo entre golpes é multiplicado por "cooldown_mul".</li>
 * </ul>
 * No cliente, um segundo controlador de animação ("phase") toca "phase1", "phase_break" e depois "phase2" (nomes
 * fixos no arquivo de animações) por cima das animações do corpo. Quem volta ao poleiro com a vida cheia volta à
 * fase 1.
 */
public record MobPhases(float healthFraction, String transitionAnim, int transitionTicks,
                        Optional<ResourceLocation> texture, List<String> lockedAttacks, Optional<String> opener,
                        float cooldownMul, List<SoundSpec> startSounds, int burstTick, List<SoundSpec> burstSounds,
                        List<Burst> burstParticles, Optional<ResourceLocation> burstFx, float pushRadius,
                        float pushStrength, List<String> retiredAttacks) {

    /** Os campos soltos no objeto (o {@code BossKit.Phase} lê os mesmos campos e acrescenta os dele). */
    public static final com.mojang.serialization.MapCodec<MobPhases> MAP_CODEC = RecordCodecBuilder.mapCodec(instance -> instance.group(
            Codec.floatRange(0.01F, 0.99F).optionalFieldOf("health_fraction", 0.5F)
                    .forGetter(MobPhases::healthFraction),
            Codec.STRING.optionalFieldOf("transition_anim", "break").forGetter(MobPhases::transitionAnim),
            Codec.intRange(1, 400).optionalFieldOf("transition_ticks", 60).forGetter(MobPhases::transitionTicks),
            ResourceLocation.CODEC.optionalFieldOf("texture").forGetter(MobPhases::texture),
            Codec.STRING.listOf().optionalFieldOf("locked_attacks", List.of()).forGetter(MobPhases::lockedAttacks),
            Codec.STRING.optionalFieldOf("opener").forGetter(MobPhases::opener),
            Codec.floatRange(0.1F, 3F).optionalFieldOf("cooldown_mul", 1F).forGetter(MobPhases::cooldownMul),
            SoundSpec.CODEC.listOf().optionalFieldOf("start_sounds", List.of()).forGetter(MobPhases::startSounds),
            Codec.intRange(0, 400).optionalFieldOf("burst_tick", 20).forGetter(MobPhases::burstTick),
            SoundSpec.CODEC.listOf().optionalFieldOf("burst_sounds", List.of()).forGetter(MobPhases::burstSounds),
            Burst.CODEC.listOf().optionalFieldOf("burst_particles", List.of()).forGetter(MobPhases::burstParticles),
            ResourceLocation.CODEC.optionalFieldOf("burst_fx").forGetter(MobPhases::burstFx),
            Codec.floatRange(0F, 32F).optionalFieldOf("push_radius", 0F).forGetter(MobPhases::pushRadius),
            Codec.floatRange(0F, 5F).optionalFieldOf("push_strength", 1F).forGetter(MobPhases::pushStrength),
            Codec.STRING.listOf().optionalFieldOf("retired_attacks", List.of()).forGetter(MobPhases::retiredAttacks)
    ).apply(instance, MobPhases::new));

    public static final Codec<MobPhases> CODEC = MAP_CODEC.codec();
}
