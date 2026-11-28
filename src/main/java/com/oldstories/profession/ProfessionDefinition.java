package com.oldstories.profession;

import java.util.List;
import java.util.Locale;
import java.util.Optional;

import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import com.oldstories.data.DataDefinitions;

import net.minecraft.resources.ResourceLocation;
import net.minecraft.util.RandomSource;
import net.minecraft.util.StringRepresentable;

/**
 * Uma profissão, lida de {@code data/<namespace>/oldstories/profession/<id>.json} (docs/OFICIOS_FERRARIA.md seção 4).
 *
 * <pre>
 * {"name": "Mineração", "kind": "gathering", "description": "Tirar minério e cristal da rocha.",
 *  "max_level": 50, "xp": {"base": 40, "exponent": 1.3},
 *  "unlocks": [{"level": 1, "text": "Afloramento de ferro"}, {"level": 10, "text": "Drusa do Véu pequena"}],
 *  "purity": {"base": 35, "per_level": 1.2, "per_dex": 0.8, "per_luck": 0.5, "per_tool_tier": 5,
 *             "spread": 12, "step": 10}}
 * </pre>
 *
 * {@code kind}: {@code gathering} (coleta) ou {@code craft} (ofício); cada jogador tem uma de cada.
 * {@code xp}: XP para sair do nível n = {@code base * n^exponent}. {@code unlocks}: só o que o diário mostra; a regra
 * de verdade mora no JSON de quem usa o nível (o ponto de coleta, a receita).
 * {@code purity} (só coleta, OFICIOS_FERRARIA.md 13.1): pureza média = {@code base + per_level × (nível − 1) +
 * per_dex × (DES − 1) + per_tool_tier × (nível da ferramenta − 1)}; a rolagem soma ±{@code spread} e até
 * {@code per_luck × (SOR − 1)}, fica entre 1 e 100 e é arredondada para o {@code step} mais próximo (pilhas não se
 * partem em cem). Vale nos pontos de coleta com {@code "gathering": {"purity": true}}.
 */
public record ProfessionDefinition(String name, Kind kind, String description, int maxLevel, XpCurve xp,
                                   List<Unlock> unlocks, Optional<Purity> purity) {

    public enum Kind implements StringRepresentable {
        GATHERING, CRAFT;

        public static final Codec<Kind> CODEC = StringRepresentable.fromEnum(Kind::values);

        @Override
        public String getSerializedName() {
            return name().toLowerCase(Locale.ROOT);
        }
    }

    public record XpCurve(int base, double exponent) {
        static final Codec<XpCurve> CODEC = RecordCodecBuilder.create(instance -> instance.group(
                Codec.intRange(1, 1_000_000).optionalFieldOf("base", 40).forGetter(XpCurve::base),
                Codec.doubleRange(0.0, 4.0).optionalFieldOf("exponent", 1.3).forGetter(XpCurve::exponent)
        ).apply(instance, XpCurve::new));

        static final XpCurve DEFAULT = new XpCurve(40, 1.3);
    }

    public record Purity(double base, double perLevel, double perDex, double perLuck, double perToolTier,
                         double spread, int step) {
        static final Codec<Purity> CODEC = RecordCodecBuilder.create(instance -> instance.group(
                Codec.DOUBLE.optionalFieldOf("base", 35.0).forGetter(Purity::base),
                Codec.DOUBLE.optionalFieldOf("per_level", 1.2).forGetter(Purity::perLevel),
                Codec.DOUBLE.optionalFieldOf("per_dex", 0.8).forGetter(Purity::perDex),
                Codec.DOUBLE.optionalFieldOf("per_luck", 0.5).forGetter(Purity::perLuck),
                Codec.DOUBLE.optionalFieldOf("per_tool_tier", 5.0).forGetter(Purity::perToolTier),
                Codec.doubleRange(0.0, 100.0).optionalFieldOf("spread", 12.0).forGetter(Purity::spread),
                Codec.intRange(1, 50).optionalFieldOf("step", 10).forGetter(Purity::step)
        ).apply(instance, Purity::new));

        /** Uma rolagem de pureza (1..100, no degrau). */
        public int roll(int level, int dexterity, int luck, int toolTier, RandomSource random) {
            double mean = base + perLevel * (level - 1) + perDex * (dexterity - 1)
                    + perToolTier * Math.max(0, toolTier - 1);
            double value = mean + (random.nextDouble() * 2 - 1) * spread + random.nextDouble() * perLuck * (luck - 1);
            int rounded = (int) Math.round(Math.max(1, Math.min(100, value)) / step) * step;
            return Math.max(1, Math.min(100, rounded));
        }
    }

    public record Unlock(int level, String text) {
        static final Codec<Unlock> CODEC = RecordCodecBuilder.create(instance -> instance.group(
                Codec.intRange(1, 1000).fieldOf("level").forGetter(Unlock::level),
                Codec.STRING.fieldOf("text").forGetter(Unlock::text)
        ).apply(instance, Unlock::new));
    }

    public static final Codec<ProfessionDefinition> CODEC = RecordCodecBuilder.create(instance -> instance.group(
            Codec.STRING.fieldOf("name").forGetter(ProfessionDefinition::name),
            Kind.CODEC.fieldOf("kind").forGetter(ProfessionDefinition::kind),
            Codec.STRING.optionalFieldOf("description", "").forGetter(ProfessionDefinition::description),
            Codec.intRange(1, 1000).optionalFieldOf("max_level", 50).forGetter(ProfessionDefinition::maxLevel),
            XpCurve.CODEC.optionalFieldOf("xp", XpCurve.DEFAULT).forGetter(ProfessionDefinition::xp),
            Unlock.CODEC.listOf().optionalFieldOf("unlocks", List.of()).forGetter(ProfessionDefinition::unlocks),
            Purity.CODEC.optionalFieldOf("purity").forGetter(ProfessionDefinition::purity)
    ).apply(instance, ProfessionDefinition::new));

    public static final DataDefinitions<ProfessionDefinition> PROFESSIONS =
            new DataDefinitions<>("oldstories/profession", CODEC, "profissão");

    public static ProfessionDefinition get(ResourceLocation id) {
        return PROFESSIONS.get(id);
    }

    /** XP para sair do nível {@code level}; zero no nível máximo. */
    public int xpToNext(int level) {
        if (level >= maxLevel) {
            return 0;
        }
        return Math.max(1, (int) Math.round(xp.base() * Math.pow(level, xp.exponent())));
    }
}
