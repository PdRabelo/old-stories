package com.oldstories.zone;

import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import com.oldstories.OldStories;
import com.oldstories.data.DataDefinitions;

import net.minecraft.resources.ResourceLocation;

/**
 * Tipo de região e as regras padrão dele, em data/&lt;namespace&gt;/oldstories/region_type/&lt;id&gt;.json:
 *
 *   { "build": false, "mob_spawns": false }
 *
 * - "build": jogadores podem quebrar e colocar blocos (padrão false: o mundo é indestrutível).
 * - "mob_spawns": zonas de spawn podem criar mobs aqui (cidades: false).
 *
 * Fora de qualquer região valem as regras do tipo {@link #WILD}.
 * Tipos futuros (ex.: vila ameaçada) são só mais um arquivo.
 */
public record RegionType(boolean build, boolean mobSpawns) {

    public static final Codec<RegionType> CODEC = RecordCodecBuilder.create(instance -> instance.group(
            Codec.BOOL.optionalFieldOf("build", false).forGetter(RegionType::build),
            Codec.BOOL.optionalFieldOf("mob_spawns", true).forGetter(RegionType::mobSpawns)
    ).apply(instance, RegionType::new));

    public static final DataDefinitions<RegionType> TYPES =
            new DataDefinitions<>("oldstories/region_type", CODEC, "tipo de região");

    /** Tipo usado fora de qualquer região. */
    public static final ResourceLocation WILD = ResourceLocation.fromNamespaceAndPath(OldStories.MODID, "wild");

    /** Se nem o tipo "wild" existir: indestrutível e com mobs. */
    private static final RegionType FALLBACK = new RegionType(false, true);

    public static RegionType get(ResourceLocation id) {
        RegionType type = TYPES.get(id);
        if (type != null) {
            return type;
        }
        RegionType wild = TYPES.get(WILD);
        return wild != null ? wild : FALLBACK;
    }
}
