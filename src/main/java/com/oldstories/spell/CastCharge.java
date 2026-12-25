package com.oldstories.spell;

import java.util.Optional;

import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;

import net.minecraft.resources.ResourceLocation;
import net.minecraft.util.Mth;

/**
 * Conjuração de segurar (campo {@code charge} de {@code phases.cast}, a Lança de Pedra): a tecla apertada enche, soltar atira.
 * O {@code ticks} da fase é o tempo até encher (a velocidade de conjuração o encurta).
 * <pre>
 * "cast": { "ticks": 20, "fx": "oldstories:x_charge",
 *           "charge": { "min_ticks": 5, "hold_ticks": 60, "power": 0.4, "range": 0.6, "scale": 0.5,
 *                       "fx_full": "oldstories:x_hold", "fx_ticks": 20 } }
 * </pre>
 * Solta antes de {@code min_ticks}, sai no mínimo. Cheia, dá para segurar por mais {@code hold_ticks}; depois sai sozinha.
 * {@code power}, {@code range} e {@code scale}: a fração do dano, do alcance do projétil e do raio dos efeitos do projétil (raio de projeto 1) no mínimo;
 * crescem por igual até 1 na carga cheia. {@code fx_full} toma o lugar do efeito da conjuração quando enche; {@code fx_ticks} é
 * o tempo para o qual esse efeito foi escrito (ele corre mais depressa se a carga enche antes; 0 = no próprio tempo). A mana sai ao
 * soltar. Quem não segura tecla (laboratório, comando de teste) solta cheia.
 */
public record CastCharge(int minTicks, int holdTicks, float power, float range, float scale, Optional<ResourceLocation> fxFull,
                         int fxTicks) {
    public static final Codec<CastCharge> CODEC = RecordCodecBuilder.create(i -> i.group(
            Codec.intRange(0, 200).optionalFieldOf("min_ticks", 5).forGetter(CastCharge::minTicks),
            Codec.intRange(0, 1200).optionalFieldOf("hold_ticks", 60).forGetter(CastCharge::holdTicks),
            Codec.floatRange(0F, 1F).optionalFieldOf("power", 1F).forGetter(CastCharge::power),
            Codec.floatRange(0F, 1F).optionalFieldOf("range", 1F).forGetter(CastCharge::range),
            Codec.floatRange(0F, 1F).optionalFieldOf("scale", 1F).forGetter(CastCharge::scale),
            ResourceLocation.CODEC.optionalFieldOf("fx_full").forGetter(CastCharge::fxFull),
            Codec.intRange(0, 200).optionalFieldOf("fx_ticks", 0).forGetter(CastCharge::fxTicks)
    ).apply(i, CastCharge::new));

    /** A carga (0 = o mínimo, 1 = cheia) com {@code held} ticks de tecla, enchendo em {@code full}. */
    public float at(int held, int full) {
        int min = Math.min(minTicks, full);
        return full <= min ? 1F : Mth.clamp((held - min) / (float) (full - min), 0F, 1F);
    }
}
