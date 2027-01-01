package com.oldstories.equipment;

import java.util.List;
import java.util.Map;
import java.util.Optional;

import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import com.oldstories.OldStories;
import com.oldstories.data.DataDefinitions;

import net.minecraft.resources.ResourceLocation;

/**
 * A sorte nos itens (docs/REFINO.md 6.1), de {@code data/oldstories/oldstories/roll/default.json}:
 *
 * <pre>
 * {"main": ["physical_attack", "magic_power", "block", "defense", "resistance"],
 *  "luck": 1,
 *  "qualities": [{"id": "common", "weight": 60, "bonuses": 0}, {"id": "fine", "weight": 28, "bonuses": 1}, ...],
 *  "lines": [{"types": ["weapon"], "families": ["sword"], "bonuses": [{"stat": "strength", "min": 1, "max": 3}, ...]}, ...]}
 * </pre>
 *
 * <ul>
 * <li>{@code main}: os números da peça que a qualidade multiplica. Os outros (velocidade, custo do bloqueio) ficam como estão.
 * <li>{@code qualities}, da pior à melhor: o peso no sorteio do drop e quantos bônus cada uma traz. Por quanto ela multiplica mora em
 * {@code quality.tiers} da oficina ({@code forge_workshop/default.json}): uma obra-prima vale o mesmo caída ou forjada.
 * <li>{@code luck}: quanto cada ponto de Sorte de quem achou soma ao peso das qualidades acima da comum, em %.
 * <li>{@code lines}: o que cada tipo de peça pode trazer; vale a primeira linha que serve. {@code families} vazio: todas. {@code stat} é
 * um número do personagem ou um atributo ({@code strength}...); {@code step} (1) é de quanto em quanto ele varia.
 * </ul>
 */
public record RollRules(List<String> main, float luck, List<Quality> qualities, List<Line> lines) {

    public record Quality(String id, float weight, int bonuses) {
        static final Codec<Quality> CODEC = RecordCodecBuilder.create(i -> i.group(
                Codec.STRING.fieldOf("id").forGetter(Quality::id),
                Codec.floatRange(0F, 1000000F).fieldOf("weight").forGetter(Quality::weight),
                Codec.intRange(0, 8).fieldOf("bonuses").forGetter(Quality::bonuses)
        ).apply(i, Quality::new));
    }

    public record Range(String stat, float min, float max, float step) {
        static final Codec<Range> CODEC = RecordCodecBuilder.create(i -> i.group(
                Codec.STRING.fieldOf("stat").forGetter(Range::stat),
                Codec.FLOAT.fieldOf("min").forGetter(Range::min),
                Codec.FLOAT.fieldOf("max").forGetter(Range::max),
                Codec.floatRange(0.01F, 1000F).optionalFieldOf("step", 1F).forGetter(Range::step)
        ).apply(i, Range::new));

        int steps() {
            return Math.max(0, Math.round((max - min) / step));
        }

        /** Quão bom foi o sorteio, em losangos cheios de {@code of}: o pior tem um, o melhor tem todos. */
        public int pips(float value, int of) {
            float at = max <= min ? 1F : Math.clamp((value - min) / (max - min), 0F, 1F);
            return 1 + Math.round(at * (of - 1));
        }

        /** Quantos losangos a faixa mostra: um por valor possível, até cinco. */
        public int scale() {
            return Math.min(5, steps() + 1);
        }
    }

    public record Line(List<String> types, List<String> families, List<Range> bonuses) {
        static final Codec<Line> CODEC = RecordCodecBuilder.create(i -> i.group(
                Codec.STRING.listOf().fieldOf("types").forGetter(Line::types),
                Codec.STRING.listOf().optionalFieldOf("families", List.of()).forGetter(Line::families),
                Range.CODEC.listOf().fieldOf("bonuses").forGetter(Line::bonuses)
        ).apply(i, Line::new));

        boolean fits(EquipmentDefinition def) {
            return types.contains(def.type()) && (families.isEmpty() || families.contains(def.family()));
        }
    }

    public static final Codec<RollRules> CODEC = RecordCodecBuilder.create(i -> i.group(
            Codec.STRING.listOf().fieldOf("main").forGetter(RollRules::main),
            Codec.floatRange(0F, 100F).optionalFieldOf("luck", 0F).forGetter(RollRules::luck),
            Quality.CODEC.listOf().fieldOf("qualities").forGetter(RollRules::qualities),
            Line.CODEC.listOf().fieldOf("lines").forGetter(RollRules::lines)
    ).apply(i, RollRules::new));

    private static final RollRules EMPTY = new RollRules(List.of(), 0F, List.of(), List.of());
    private static final ResourceLocation ID = ResourceLocation.fromNamespaceAndPath(OldStories.MODID, "default");

    /** Um arquivo com erro é recusado inteiro: sorteio pela metade daria peça errada para sempre. */
    public static final DataDefinitions<RollRules> DEFINITIONS = new DataDefinitions<>("oldstories/roll", CODEC, "sorteio", true);

    /** O que o cliente recebeu do servidor. */
    private static volatile RollRules client = EMPTY;

    public static void setClient(RollRules rules) {
        client = rules;
    }

    public static RollRules get() {
        RollRules server = DEFINITIONS.get(ID);
        return server != null ? server : client;
    }

    public Optional<Line> line(EquipmentDefinition def) {
        return def == null ? Optional.empty() : lines.stream().filter(line -> line.fits(def)).findFirst();
    }

    /** A faixa de onde saiu o bônus, para a ficha dizer se foi bom; vazia se a regra mudou e ele não existe mais. */
    public Optional<Range> range(EquipmentDefinition def, String stat) {
        return line(def).flatMap(line -> line.bonuses().stream().filter(r -> r.stat().equals(stat)).findFirst());
    }

    /** A posição da qualidade na lista, da pior (0) à melhor; a desconhecida é a pior. */
    public int rank(String quality) {
        for (int i = 0; i < qualities.size(); i++) {
            if (qualities.get(i).id().equals(quality)) {
                return i;
            }
        }
        return 0;
    }
}
