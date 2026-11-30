package com.oldstories.mob.fx;

import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;

/**
 * Um som com hora marcada numa linha do tempo, em ticks:
 * {@code { "tick": 50, "sound": { "sound": "minecraft:entity.warden.roar", "volume": 4, "pitch": 1.1 } }}.
 * É o que faz o grito sair quando a boca abre, e não no começo da animação.
 */
public record TimedSound(int tick, SoundSpec sound) {

    public static final Codec<TimedSound> CODEC = RecordCodecBuilder.create(instance -> instance.group(
            Codec.intRange(0, 400).fieldOf("tick").forGetter(TimedSound::tick),
            SoundSpec.CODEC.fieldOf("sound").forGetter(TimedSound::sound)
    ).apply(instance, TimedSound::new));
}
