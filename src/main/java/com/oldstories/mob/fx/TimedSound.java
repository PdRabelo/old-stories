package com.oldstories.mob.fx;

import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;

/**
 * Um som com hora marcada numa linha do tempo, em ticks. Aceita as duas formas:
 * {@code { "tick": 50, "sound": { "sound": "minecraft:entity.warden.roar", "volume": 4, "pitch": 1.1 } }} (aninhada) e
 * {@code { "tick": 50, "sound": "minecraft:entity.warden.roar", "volume": 4 }} (solta, a mesma dos sons marcados do kit
 * de chefe). Ter só uma das duas fez o despertar do Campeão Caído perder os sons em silêncio (2026-12-05).
 * É o que faz o grito sair quando a boca abre, e não no começo da animação.
 */
public record TimedSound(int tick, SoundSpec sound) {

    public static final Codec<TimedSound> NESTED_CODEC = RecordCodecBuilder.create(instance -> instance.group(
            Codec.intRange(0, 400).fieldOf("tick").forGetter(TimedSound::tick),
            SoundSpec.CODEC.fieldOf("sound").forGetter(TimedSound::sound)
    ).apply(instance, TimedSound::new));

    public static final Codec<TimedSound> FLAT_CODEC = RecordCodecBuilder.create(instance -> instance.group(
            Codec.intRange(0, 400).fieldOf("tick").forGetter(TimedSound::tick),
            SoundSpec.MAP_CODEC.forGetter(TimedSound::sound)
    ).apply(instance, TimedSound::new));

    public static final Codec<TimedSound> CODEC = Codec.withAlternative(NESTED_CODEC, FLAT_CODEC);
}
