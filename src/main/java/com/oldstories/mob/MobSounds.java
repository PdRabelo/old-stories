package com.oldstories.mob;

import java.util.Optional;

import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import com.oldstories.mob.fx.SoundSpec;

/**
 * Sons próprios do mob ("sounds" no JSON): parado ("ambient", em média a cada "ambient_interval_ticks"), de dor
 * ("hurt"), de morte ("death") e de passo ("step", no lugar do som do bloco pisado). O que faltar fica com o som padrão
 * de monstro.
 */
public record MobSounds(
        Optional<SoundSpec> ambient,
        int ambientIntervalTicks,
        Optional<SoundSpec> hurt,
        Optional<SoundSpec> death,
        Optional<SoundSpec> step) {

    public static final Codec<MobSounds> CODEC = RecordCodecBuilder.create(instance -> instance.group(
            SoundSpec.CODEC.optionalFieldOf("ambient").forGetter(MobSounds::ambient),
            Codec.intRange(20, 6000).optionalFieldOf("ambient_interval_ticks", 160)
                    .forGetter(MobSounds::ambientIntervalTicks),
            SoundSpec.CODEC.optionalFieldOf("hurt").forGetter(MobSounds::hurt),
            SoundSpec.CODEC.optionalFieldOf("death").forGetter(MobSounds::death),
            SoundSpec.CODEC.optionalFieldOf("step").forGetter(MobSounds::step)
    ).apply(instance, MobSounds::new));
}
