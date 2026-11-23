package com.oldstories.magic;

import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import com.oldstories.OldStories;
import com.oldstories.data.DataDefinitions;

import net.minecraft.resources.ResourceLocation;

/**
 * Números do combo lamaçal (terra num alvo molhado), em data/oldstories/oldstories/combo/mud.json:
 *   { "radius": 2.5, "duration_ticks": 120, "slowness_level": 4 }
 */
public record MudCombo(float radius, int durationTicks, int slownessLevel) {

    public static final Codec<MudCombo> CODEC = RecordCodecBuilder.create(instance -> instance.group(
            Codec.floatRange(0.5F, 10F).fieldOf("radius").forGetter(MudCombo::radius),
            Codec.intRange(1, 1200).fieldOf("duration_ticks").forGetter(MudCombo::durationTicks),
            Codec.intRange(1, 10).fieldOf("slowness_level").forGetter(MudCombo::slownessLevel)
    ).apply(instance, MudCombo::new));

    public static final DataDefinitions<MudCombo> CONFIG = new DataDefinitions<>("oldstories/combo", CODEC, "combo");

    private static final ResourceLocation ID = ResourceLocation.fromNamespaceAndPath(OldStories.MODID, "mud");

    /** Configuração atual, ou null se o arquivo não existir (combo desligado). */
    public static MudCombo get() {
        return CONFIG.get(ID);
    }
}
