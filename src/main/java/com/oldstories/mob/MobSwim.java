package com.oldstories.mob;

import java.util.List;
import java.util.Optional;

import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import com.oldstories.mob.fx.Burst;
import com.oldstories.mob.fx.SoundSpec;

/**
 * Nado ("swim" no JSON, no nível de cima, ao lado de "movement"): o mob vive DENTRO d'água. É um voo preso na
 * água: velocidade direta como no voo novo (ver {@link MobDefinition.Flight}), sem gravidade enquanto está
 * submerso, navegação de água, respira submerso e nunca sai da água por conta própria.
 * <ul>
 * <li>cruise_speed (blocos/s), accel (blocos/s²), turn_rate (graus/tick): como no voo; os modificadores de
 * "movement" (stroll, chase, return_home) multiplicam o cruzeiro.</li>
 * <li>surface_gap: quanto o topo do corpo fica abaixo da superfície (blocos) quando ele nada; min_depth: fundo
 * mínimo da água para o passeio e o spawn escolherem um ponto.</li>
 * <li>school_radius: o cardume. Cada um passeia perto do primeiro (o de menor id) do mesmo mob, a até tantos
 * blocos. O spawn da zona junta os peixes de uma mesma leva num lugar só.</li>
 * <li>give_up_ticks: o alvo saiu da água; o mob fica olhando por tanto tempo e depois larga o alvo. Só pega
 * alvo que está na água (com os pés dentro).</li>
 * <li>leap: o salto para fora d'água (passeando e, às vezes, por cima do alvo); ver {@link Leap}.</li>
 * <li>stranded: fora d'água; ver {@link Stranded}.</li>
 * <li>combat: a luta em órbita com investidas e fichas de ataque, a mesma do voo
 * ({@link MobDefinition.Flight.Combat}), com os pontos presos dentro d'água.</li>
 * </ul>
 */
public record MobSwim(float cruiseSpeed, float accel, float turnRate, float surfaceGap, float minDepth,
                      float schoolRadius, int giveUpTicks, Optional<Leap> leap, Stranded stranded,
                      MobDefinition.Flight.Combat combat) {

    public static final Codec<MobSwim> CODEC = RecordCodecBuilder.create(instance -> instance.group(
            Codec.floatRange(0.1F, 40F).optionalFieldOf("cruise_speed", 3F).forGetter(MobSwim::cruiseSpeed),
            Codec.floatRange(1F, 400F).optionalFieldOf("accel", 30F).forGetter(MobSwim::accel),
            Codec.floatRange(1F, 180F).optionalFieldOf("turn_rate", 20F).forGetter(MobSwim::turnRate),
            Codec.floatRange(0F, 4F).optionalFieldOf("surface_gap", 0.15F).forGetter(MobSwim::surfaceGap),
            Codec.floatRange(0.3F, 16F).optionalFieldOf("min_depth", 1F).forGetter(MobSwim::minDepth),
            Codec.floatRange(0F, 32F).optionalFieldOf("school_radius", 4F).forGetter(MobSwim::schoolRadius),
            Codec.intRange(0, 1200).optionalFieldOf("give_up_ticks", 80).forGetter(MobSwim::giveUpTicks),
            Leap.CODEC.optionalFieldOf("leap").forGetter(MobSwim::leap),
            Stranded.CODEC.optionalFieldOf("stranded", Stranded.DEFAULT).forGetter(MobSwim::stranded),
            MobDefinition.Flight.Combat.CODEC.optionalFieldOf("combat", MobDefinition.Flight.Combat.DEFAULT)
                    .forGetter(MobSwim::combat)
    ).apply(instance, MobSwim::new));

    /**
     * O salto para fora d'água. Passeando, cada mob salta em média "per_minute" vezes por minuto; em luta, a cada
     * volta da órbita há "combat_chance" de saltar POR CIMA do alvo para o outro lado (sem dano: distrai). O salto
     * sobe "height" blocos acima da superfície e cai "distance" blocos à frente, só onde a superfície está a até
     * "max_depth" acima, o ar em cima está livre e o ponto de queda é água. Toca "anim" por "anim_ticks" ticks;
     * "splash_sound" e "splash_particles" saem ao furar a superfície, na saída e na volta.
     */
    public record Leap(float perMinute, float combatChance, float height, float distance, float maxDepth,
                       String anim, int animTicks, Optional<SoundSpec> splashSound, List<Burst> splashParticles) {
        public static final Codec<Leap> CODEC = RecordCodecBuilder.create(instance -> instance.group(
                Codec.floatRange(0F, 60F).optionalFieldOf("per_minute", 2F).forGetter(Leap::perMinute),
                Codec.floatRange(0F, 1F).optionalFieldOf("combat_chance", 0.15F).forGetter(Leap::combatChance),
                Codec.floatRange(0.2F, 8F).optionalFieldOf("height", 1.2F).forGetter(Leap::height),
                Codec.floatRange(0.5F, 12F).optionalFieldOf("distance", 2.5F).forGetter(Leap::distance),
                Codec.floatRange(0.2F, 8F).optionalFieldOf("max_depth", 1.5F).forGetter(Leap::maxDepth),
                Codec.STRING.optionalFieldOf("anim", "leap").forGetter(Leap::anim),
                Codec.intRange(1, 200).optionalFieldOf("anim_ticks", 24).forGetter(Leap::animTicks),
                SoundSpec.CODEC.optionalFieldOf("splash_sound").forGetter(Leap::splashSound),
                Burst.CODEC.listOf().optionalFieldOf("splash_particles", List.of()).forGetter(Leap::splashParticles)
        ).apply(instance, Leap::new));
    }

    /**
     * Fora d'água (jogado na margem): o cliente toca "anim" em loop (o peixe se debatendo, deitado), e a cada
     * "hop_ticks" ticks no chão ele pula em direção à água mais próxima a até "search" blocos ("hop_speed" para a
     * frente, "hop_up" para cima). Depois de "air_ticks" ticks sem água, perde 1 de vida por segundo.
     */
    public record Stranded(String anim, int hopTicks, float hopSpeed, float hopUp, int search, int airTicks) {
        public static final Stranded DEFAULT = new Stranded("flop", 14, 0.18F, 0.38F, 4, 300);
        public static final Codec<Stranded> CODEC = RecordCodecBuilder.create(instance -> instance.group(
                Codec.STRING.optionalFieldOf("anim", DEFAULT.anim()).forGetter(Stranded::anim),
                Codec.intRange(1, 200).optionalFieldOf("hop_ticks", DEFAULT.hopTicks()).forGetter(Stranded::hopTicks),
                Codec.floatRange(0F, 2F).optionalFieldOf("hop_speed", DEFAULT.hopSpeed()).forGetter(Stranded::hopSpeed),
                Codec.floatRange(0F, 2F).optionalFieldOf("hop_up", DEFAULT.hopUp()).forGetter(Stranded::hopUp),
                Codec.intRange(0, 16).optionalFieldOf("search", DEFAULT.search()).forGetter(Stranded::search),
                Codec.intRange(0, 12000).optionalFieldOf("air_ticks", DEFAULT.airTicks()).forGetter(Stranded::airTicks)
        ).apply(instance, Stranded::new));
    }

    /**
     * O voo equivalente, para as partes que o nado reaproveita (investida mirada em 3D, freio depois do golpe, luta
     * em órbita): sem pairo (a altura vem da água), com o cruzeiro e a luta do nado.
     */
    public MobDefinition.Flight asFlight() {
        return new MobDefinition.Flight(0F, 1F, 0.06F, 0F, 0.3F, cruiseSpeed, accel, turnRate, combat);
    }
}
