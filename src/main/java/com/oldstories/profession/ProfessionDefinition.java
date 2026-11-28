package com.oldstories.profession;

import java.util.List;
import java.util.Locale;

import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import com.oldstories.data.DataDefinitions;

import net.minecraft.resources.ResourceLocation;
import net.minecraft.util.StringRepresentable;

/**
 * Uma profissão, lida de {@code data/<namespace>/oldstories/profession/<id>.json} (docs/OFICIOS_FERRARIA.md seção 4).
 *
 * <pre>
 * {"name": "Mineração", "kind": "gathering", "description": "Tirar minério e cristal da rocha.",
 *  "max_level": 50, "xp": {"base": 40, "exponent": 1.3},
 *  "unlocks": [{"level": 1, "text": "Afloramento de ferro"}, {"level": 10, "text": "Drusa do Véu pequena"}]}
 * </pre>
 *
 * {@code kind}: {@code gathering} (coleta) ou {@code craft} (ofício); cada jogador tem uma de cada.
 * {@code xp}: XP para sair do nível n = {@code base * n^exponent}. {@code unlocks}: só o que o diário mostra; a regra
 * de verdade mora no JSON de quem usa o nível (o ponto de coleta, a receita).
 */
public record ProfessionDefinition(String name, Kind kind, String description, int maxLevel, XpCurve xp,
                                   List<Unlock> unlocks) {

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
            Unlock.CODEC.listOf().optionalFieldOf("unlocks", List.of()).forGetter(ProfessionDefinition::unlocks)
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
