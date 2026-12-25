package com.oldstories.combat.melee;

import java.util.List;
import java.util.Optional;

import com.mojang.serialization.Codec;
import com.mojang.serialization.MapCodec;
import com.mojang.serialization.codecs.RecordCodecBuilder;

import net.minecraft.resources.ResourceLocation;

/**
 * O gesto de uma skill com a arma na mão que não golpeia ninguém (docs/CLASSE_GUERREIRO.md, Brado): a animação durante a
 * conjuração e a recuperação. É o evento {@code gesture}, no tick 0 da fase {@code active}; o preparo ({@code phases.cast})
 * começa sozinho. Quem conta é o {@link GestureServer}.
 *
 * <pre>
 * {"type": "gesture", "anim": "oldstories:cry_chest", "windup": 20, "freeze": 4, "recover": 9,
 *  "beats": [4, 12], "beat_fx": "oldstories:war_cry_beat_chest", "break_push": 0.7}
 * </pre>
 *
 * @param windup    o preparo com que a animação foi escrita (o de verdade, da conjuração, estica ou encurta essa parte)
 * @param freeze    ticks parado depois do fim do preparo
 * @param recover   ticks do fim do preparo até ficar livre
 * @param beats     os ticks da animação em que toca o {@code beat_fx}, nos pés e virado para a frente
 * @param prepFx    presos ao corpo quando o preparo começa ({@link BoneFx})
 * @param breakPush empurrão (blocos por tick) que corta o preparo; atordoar corta sempre
 */
public record GestureSpec(ResourceLocation anim, int windup, int freeze, int recover, List<Integer> beats,
                          Optional<ResourceLocation> beatFx, float breakPush, List<BoneFx> prepFx) {
    public static final MapCodec<GestureSpec> MAP_CODEC = RecordCodecBuilder.mapCodec(i -> i.group(
            ResourceLocation.CODEC.fieldOf("anim").forGetter(GestureSpec::anim),
            Codec.intRange(1, 200).fieldOf("windup").forGetter(GestureSpec::windup),
            Codec.intRange(0, 100).optionalFieldOf("freeze", 0).forGetter(GestureSpec::freeze),
            Codec.intRange(1, 200).optionalFieldOf("recover", 12).forGetter(GestureSpec::recover),
            Codec.intRange(0, 200).listOf().optionalFieldOf("beats", List.of()).forGetter(GestureSpec::beats),
            ResourceLocation.CODEC.optionalFieldOf("beat_fx").forGetter(GestureSpec::beatFx),
            Codec.floatRange(0F, 10F).optionalFieldOf("break_push", 0.7F).forGetter(GestureSpec::breakPush),
            BoneFx.CODEC.listOf().optionalFieldOf("prep_fx", List.of()).forGetter(GestureSpec::prepFx)
    ).apply(i, GestureSpec::new));

    /** O tick de verdade de uma batida, com a conjuração durando {@code cast}. */
    int beatAt(int beat, int cast) {
        return Math.round(beat * cast / (float) windup);
    }
}
