package com.oldstories.spell;

import java.util.Map;
import java.util.Optional;

import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import com.oldstories.OldStories;
import com.oldstories.data.DataDefinitions;

import net.minecraft.resources.ResourceLocation;

/**
 * Regras gerais das magias que não são de uma skill só ({@code data/oldstories/oldstories/spell_rules/default.json}).
 * <pre>
 * { "airborne": { "height": 1.0, "height_per_level": 0.5, "rise_ticks": 7, "fall_ticks": 10, "size": { "large": 0.5 } },
 *   "openings": { "heavy_ticks": 50, "spent_ticks": 8, "finish_fx": "oldstories:finisher_hit" } }
 * </pre>
 */
public record SpellRules(Airborne airborne, Openings openings) {

    /**
     * No ar: a que altura o corpo boia no nível 1 do efeito, quanto sobe por nível a mais, em quantos ticks chega lá e em
     * quantos desce no fim. {@code size}: fração da duração por porte. Os retornos decrescentes são os do atordoamento
     * ({@code melee_rules}, {@code stun_returns}).
     */
    public record Airborne(float height, float heightPerLevel, int riseTicks, int fallTicks, Map<String, Float> size) {
        public static final Airborne DEFAULT = new Airborne(1F, 0.5F, 7, 10, Map.of("large", 0.5F));
        public static final Codec<Airborne> CODEC = RecordCodecBuilder.create(i -> i.group(
                Codec.floatRange(0F, 8F).optionalFieldOf("height", DEFAULT.height).forGetter(Airborne::height),
                Codec.floatRange(0F, 4F).optionalFieldOf("height_per_level", DEFAULT.heightPerLevel)
                        .forGetter(Airborne::heightPerLevel),
                Codec.intRange(1, 100).optionalFieldOf("rise_ticks", DEFAULT.riseTicks).forGetter(Airborne::riseTicks),
                Codec.intRange(1, 100).optionalFieldOf("fall_ticks", DEFAULT.fallTicks).forGetter(Airborne::fallTicks),
                Codec.unboundedMap(Codec.STRING, Codec.floatRange(0F, 1F)).optionalFieldOf("size", DEFAULT.size)
                        .forGetter(Airborne::size)
        ).apply(i, Airborne::new));
    }

    /**
     * O combo físico ({@code combat.melee.Openings}): por quanto tempo o golpe pesado (segurar) de qualquer arma desequilibra,
     * por quanto tempo a abertura gasta ainda vale para os outros acertos do mesmo arremate, e o efeito do arremate.
     */
    public record Openings(int heavyTicks, int spentTicks, Optional<ResourceLocation> finishFx) {
        public static final Openings DEFAULT = new Openings(50, 8, Optional.empty());
        public static final Codec<Openings> CODEC = RecordCodecBuilder.create(i -> i.group(
                Codec.intRange(0, 1200).optionalFieldOf("heavy_ticks", DEFAULT.heavyTicks).forGetter(Openings::heavyTicks),
                Codec.intRange(0, 100).optionalFieldOf("spent_ticks", DEFAULT.spentTicks).forGetter(Openings::spentTicks),
                ResourceLocation.CODEC.optionalFieldOf("finish_fx").forGetter(Openings::finishFx)
        ).apply(i, Openings::new));
    }

    public static final SpellRules DEFAULT = new SpellRules(Airborne.DEFAULT, Openings.DEFAULT);

    public static final Codec<SpellRules> CODEC = RecordCodecBuilder.create(i -> i.group(
            Airborne.CODEC.optionalFieldOf("airborne", Airborne.DEFAULT).forGetter(SpellRules::airborne),
            Openings.CODEC.optionalFieldOf("openings", Openings.DEFAULT).forGetter(SpellRules::openings)
    ).apply(i, SpellRules::new));

    public static final DataDefinitions<SpellRules> RULES =
            new DataDefinitions<>("oldstories/spell_rules", CODEC, "regras de magia");

    private static final ResourceLocation ID = ResourceLocation.fromNamespaceAndPath(OldStories.MODID, "default");

    public static SpellRules get() {
        SpellRules rules = RULES.get(ID);
        return rules != null ? rules : DEFAULT;
    }
}
