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
 * {"name": "Mineração", "kind": "gathering", "icon": "oldstories:harvest_pick", "description": "Tirar minério e cristal da rocha.",
 *  "max_level": 50, "xp": {"base": 40, "exponent": 1.3},
 *  "unlocks": [{"level": 1, "text": "Afloramento de ferro"}, {"level": 10, "text": "Drusa do Véu pequena"}],
 *  "yield": {"base": 1.0, "per_level": 0.04, "per_dex": 0.03, "per_luck": 0.03, "per_tool_tier": 0.3,
 *            "spread": 0.6, "max": 5}}
 * </pre>
 *
 * {@code kind}: {@code gathering} (coleta) ou {@code craft} (ofício); cada jogador tem uma de cada.
 * {@code xp}: XP para sair do nível n = {@code base * n^exponent}. {@code icon}: o item que o
 * representa no caderno (livro por padrão). {@code unlocks}: só o que o caderno mostra; a regra
 * de verdade mora no JSON de quem usa o nível (o ponto de coleta, a receita).
 * {@code yield} (só coleta; revisão O5b, OFICIOS_FERRARIA.md seção 19: a pureza saiu, a mineração decide a
 * <b>quantidade</b>): quantas vezes a tabela do ponto rola. Média = {@code base + per_level × (nível − 1) +
 * per_dex × (DES − 1) + per_tool_tier × (nível da ferramenta − 1)}; a rolagem soma ±{@code spread} e até
 * {@code per_luck × (SOR − 1)}, arredonda ao acaso pela fração (1,3 = 1 com 70%, 2 com 30%) e fica entre 0 (nada)
 * e {@code max}. Vale nos pontos de coleta com {@code "gathering": {"yield": true}}.
 */
public record ProfessionDefinition(String name, Kind kind, ResourceLocation icon, String description, int maxLevel, XpCurve xp,
                                   List<Unlock> unlocks, Optional<Yield> yieldRoll) {

    private static final ResourceLocation DEFAULT_ICON = ResourceLocation.withDefaultNamespace("book");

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

    public record Yield(double base, double perLevel, double perDex, double perLuck, double perToolTier,
                        double spread, int max) {
        static final Codec<Yield> CODEC = RecordCodecBuilder.create(instance -> instance.group(
                Codec.DOUBLE.optionalFieldOf("base", 1.0).forGetter(Yield::base),
                Codec.DOUBLE.optionalFieldOf("per_level", 0.04).forGetter(Yield::perLevel),
                Codec.DOUBLE.optionalFieldOf("per_dex", 0.03).forGetter(Yield::perDex),
                Codec.DOUBLE.optionalFieldOf("per_luck", 0.03).forGetter(Yield::perLuck),
                Codec.DOUBLE.optionalFieldOf("per_tool_tier", 0.3).forGetter(Yield::perToolTier),
                Codec.doubleRange(0.0, 10.0).optionalFieldOf("spread", 0.6).forGetter(Yield::spread),
                Codec.intRange(1, 64).optionalFieldOf("max", 5).forGetter(Yield::max)
        ).apply(instance, Yield::new));

        /** Quantas vezes a tabela do ponto rola (0 = o veio não rendeu). */
        public int roll(int level, int dexterity, int luck, int toolTier, RandomSource random) {
            double mean = base + perLevel * (level - 1) + perDex * (dexterity - 1)
                    + perToolTier * Math.max(0, toolTier - 1);
            double value = mean + (random.nextDouble() * 2 - 1) * spread
                    + random.nextDouble() * perLuck * Math.max(0, luck - 1);
            value = Math.max(0.0, value);
            int whole = (int) Math.floor(value);
            if (random.nextDouble() < value - whole) {
                whole++;
            }
            return Math.max(0, Math.min(max, whole));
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
            ResourceLocation.CODEC.optionalFieldOf("icon", DEFAULT_ICON).forGetter(ProfessionDefinition::icon),
            Codec.STRING.optionalFieldOf("description", "").forGetter(ProfessionDefinition::description),
            Codec.intRange(1, 1000).optionalFieldOf("max_level", 50).forGetter(ProfessionDefinition::maxLevel),
            XpCurve.CODEC.optionalFieldOf("xp", XpCurve.DEFAULT).forGetter(ProfessionDefinition::xp),
            Unlock.CODEC.listOf().optionalFieldOf("unlocks", List.of()).forGetter(ProfessionDefinition::unlocks),
            Yield.CODEC.optionalFieldOf("yield").forGetter(ProfessionDefinition::yieldRoll)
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
