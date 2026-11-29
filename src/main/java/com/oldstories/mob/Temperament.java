package com.oldstories.mob;

import java.util.Optional;

import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import com.oldstories.mob.fx.SoundSpec;

/**
 * Temperamento neutro ("temperament" no JSON do mob). Com este bloco o mob <b>não caça</b>: não escolhe um
 * jogador só por vê-lo. As regras:
 *
 * <ol>
 * <li><b>Aviso:</b> um jogador a menos de "warn_range" blocos, à vista: o mob para, encara e toca "warn_anim"
 * (uma animação em loop), com "warn_sound" a cada "warn_sound_ticks". Se o jogador sai do alcance por
 * "calm_ticks", ele relaxa.</li>
 * <li><b>Provocado:</b> o jogador fica "warn_seconds" no aviso, chega a "provoke_range" ou o fere: o mob
 * ataca.</li>
 * <li><b>Alcateia:</b> se há outro mob neutro da mesma família ("model.family"), calmo, a até "alert_range", o
 * provocado toca "alert_anim" por "alert_anim_ticks" sem atacar; no tick "alert_delay_ticks" os outros entram
 * na luta. Sozinho, ou com "alert_range" 0, não há uivo. Quem atende não uiva de novo.</li>
 * <li><b>Desiste:</b> alvo além de 1,5× o "follow_range", morto ou no criativo: volta a ficar calmo.</li>
 * </ol>
 *
 * Só vale para mobs com modelo próprio (GeckoLib) e comportamento corpo a corpo.
 */
public record Temperament(
        float warnRange,
        float provokeRange,
        float warnSeconds,
        int calmTicks,
        String warnAnim,
        Optional<SoundSpec> warnSound,
        int warnSoundTicks,
        float alertRange,
        String alertAnim,
        int alertAnimTicks,
        int alertDelayTicks,
        Optional<SoundSpec> alertSound) {

    public static final Codec<Temperament> CODEC = RecordCodecBuilder.create(instance -> instance.group(
            Codec.floatRange(0.5F, 32F).optionalFieldOf("warn_range", 5F).forGetter(Temperament::warnRange),
            Codec.floatRange(0F, 32F).optionalFieldOf("provoke_range", 2.5F).forGetter(Temperament::provokeRange),
            Codec.floatRange(0.05F, 60F).optionalFieldOf("warn_seconds", 3F).forGetter(Temperament::warnSeconds),
            Codec.intRange(0, 600).optionalFieldOf("calm_ticks", 30).forGetter(Temperament::calmTicks),
            Codec.STRING.optionalFieldOf("warn_anim", "growl").forGetter(Temperament::warnAnim),
            SoundSpec.CODEC.optionalFieldOf("warn_sound").forGetter(Temperament::warnSound),
            Codec.intRange(5, 600).optionalFieldOf("warn_sound_ticks", 28).forGetter(Temperament::warnSoundTicks),
            Codec.floatRange(0F, 64F).optionalFieldOf("alert_range", 0F).forGetter(Temperament::alertRange),
            Codec.STRING.optionalFieldOf("alert_anim", "howl").forGetter(Temperament::alertAnim),
            Codec.intRange(1, 200).optionalFieldOf("alert_anim_ticks", 28).forGetter(Temperament::alertAnimTicks),
            Codec.intRange(0, 200).optionalFieldOf("alert_delay_ticks", 20).forGetter(Temperament::alertDelayTicks),
            SoundSpec.CODEC.optionalFieldOf("alert_sound").forGetter(Temperament::alertSound)
    ).apply(instance, Temperament::new));

    public int warnTicks() {
        return Math.round(warnSeconds * 20);
    }
}
