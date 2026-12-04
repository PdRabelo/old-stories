package com.oldstories.mob.fx;

import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;

import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.level.Level;

/**
 * Um som declarado no JSON: {@code { "sound": "minecraft:entity.ravager.roar", "volume": 1.1,
 * "pitch": 0.6, "pitch_jitter": 0.1 }}. O pitch_jitter sorteia uma variação em volta do pitch,
 * para o mesmo golpe não soar idêntico toda vez.
 */
public record SoundSpec(SoundEvent sound, float volume, float pitch, float pitchJitter) {

    /** Os campos soltos (para listas com "tick" ao lado, ex.: os sons marcados de um golpe de chefe). */
    public static final com.mojang.serialization.MapCodec<SoundSpec> MAP_CODEC = RecordCodecBuilder.mapCodec(instance -> instance.group(
            BuiltInRegistries.SOUND_EVENT.byNameCodec().fieldOf("sound").forGetter(SoundSpec::sound),
            Codec.FLOAT.optionalFieldOf("volume", 1F).forGetter(SoundSpec::volume),
            Codec.FLOAT.optionalFieldOf("pitch", 1F).forGetter(SoundSpec::pitch),
            Codec.FLOAT.optionalFieldOf("pitch_jitter", 0F).forGetter(SoundSpec::pitchJitter)
    ).apply(instance, SoundSpec::new));

    public static final Codec<SoundSpec> CODEC = MAP_CODEC.codec();

    public void play(Level level, Entity source) {
        float finalPitch = pitch;
        if (pitchJitter > 0) {
            finalPitch += (source.getRandom().nextFloat() * 2 - 1) * pitchJitter;
        }
        level.playSound(null, source.getX(), source.getY(), source.getZ(), sound, SoundSource.HOSTILE,
                volume, Math.max(0.1F, finalPitch));
    }
}
