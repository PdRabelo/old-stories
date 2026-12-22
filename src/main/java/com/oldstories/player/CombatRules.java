package com.oldstories.player;

import java.util.Map;

import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import com.oldstories.OldStories;
import com.oldstories.data.DataDefinitions;

import net.minecraft.resources.ResourceLocation;

/**
 * As regras dos números do personagem (docs/EQUIPAMENTO.md seção 3), em JSON:
 * {@code data/<ns>/oldstories/combat/default.json} (base, por nível, tetos, acerto, esquiva) e
 * {@code data/<ns>/oldstories/attribute/<atributo>.json} (o que cada ponto de atributo soma).
 *
 * <p>Os números são chaves livres ({@code max_health}, {@code physical_max}, {@code crit_chance}...): a lista e a unidade
 * de cada uma estão em {@link CharacterStats}. Mudar o papel de um atributo é mudar o JSON dele.
 */
public final class CombatRules {
    private CombatRules() {}

    /** O que um ponto do atributo soma em cada número. */
    public record AttributeRule(Map<String, Float> perPoint) {
        public static final Codec<AttributeRule> CODEC = RecordCodecBuilder.create(i -> i.group(
                Codec.unboundedMap(Codec.STRING, Codec.FLOAT).optionalFieldOf("per_point", Map.of())
                        .forGetter(AttributeRule::perPoint)
        ).apply(i, AttributeRule::new));
    }

    /** Chance de acerto do golpe físico: base + (precisão − evasão do alvo) × per_point, entre min e max (em %). */
    public record Hit(float base, float perPoint, float min, float max) {
        static final Hit DEFAULT = new Hit(95F, 0.5F, 60F, 100F);
        static final Codec<Hit> CODEC = RecordCodecBuilder.create(i -> i.group(
                Codec.FLOAT.optionalFieldOf("base", DEFAULT.base).forGetter(Hit::base),
                Codec.FLOAT.optionalFieldOf("per_point", DEFAULT.perPoint).forGetter(Hit::perPoint),
                Codec.FLOAT.optionalFieldOf("min", DEFAULT.min).forGetter(Hit::min),
                Codec.FLOAT.optionalFieldOf("max", DEFAULT.max).forGetter(Hit::max)
        ).apply(i, Hit::new));
    }

    /**
     * A esquiva de ação: custo, recarga e janela de invulnerabilidade (fixa para todos, nenhum atributo mexe nela).
     * Esquivas seguidas dentro de {@code fatigue_window_ticks} custam {@code fatigue_step}% a mais cada uma; a AGI
     * ({@code dodge_fatigue_reduction}) tira parte desse acréscimo.
     */
    public record Dodge(float cost, int cooldownTicks, int invulnerableTicks, double speed, int fatigueWindowTicks,
                        float fatigueStep) {
        static final Dodge DEFAULT = new Dodge(30F, 12, 6, 1.1, 30, 50F);
        static final Codec<Dodge> CODEC = RecordCodecBuilder.create(i -> i.group(
                Codec.FLOAT.optionalFieldOf("cost", DEFAULT.cost).forGetter(Dodge::cost),
                Codec.INT.optionalFieldOf("cooldown_ticks", DEFAULT.cooldownTicks).forGetter(Dodge::cooldownTicks),
                Codec.INT.optionalFieldOf("invulnerable_ticks", DEFAULT.invulnerableTicks)
                        .forGetter(Dodge::invulnerableTicks),
                Codec.DOUBLE.optionalFieldOf("speed", DEFAULT.speed).forGetter(Dodge::speed),
                Codec.INT.optionalFieldOf("fatigue_window_ticks", DEFAULT.fatigueWindowTicks)
                        .forGetter(Dodge::fatigueWindowTicks),
                Codec.FLOAT.optionalFieldOf("fatigue_step", DEFAULT.fatigueStep).forGetter(Dodge::fatigueStep)
        ).apply(i, Dodge::new));

        /** O custo base com {@code reduction} de stamina a menos ({@code dodge_cost_reduction}, o Fôlego no rank 5). */
        public float costFor(float reduction) {
            return Math.max(0F, cost - Math.max(0F, reduction));
        }
    }

    /**
     * Fora de combate (docs/CLASSES_MAGO.md seção 4): depois de {@code delay_ticks} sem levar dano, causar dano ou
     * conjurar, a regeneração de mana ({@code mana_regen}) é multiplicada por {@code mana_regen_multiplier}.
     */
    public record OutOfCombat(int delayTicks, float manaRegenMultiplier) {
        static final OutOfCombat DEFAULT = new OutOfCombat(100, 3F);
        static final Codec<OutOfCombat> CODEC = RecordCodecBuilder.create(i -> i.group(
                Codec.intRange(0, 72_000).optionalFieldOf("delay_ticks", DEFAULT.delayTicks)
                        .forGetter(OutOfCombat::delayTicks),
                Codec.floatRange(0F, 100F).optionalFieldOf("mana_regen_multiplier", DEFAULT.manaRegenMultiplier)
                        .forGetter(OutOfCombat::manaRegenMultiplier)
        ).apply(i, OutOfCombat::new));
    }

    /**
     * As regras gerais: valores de base, quanto cada nível acima do 1 soma, os tetos, o acerto, a esquiva, a fração
     * do golpe que o ataque em arco (vanilla) passa aos vizinhos, os pontos de skill por nível (a partir da classe
     * base, docs/CLASSES_MAGO.md seção 2) e o que muda fora de combate.
     */
    public record Rules(Map<String, Float> base, Map<String, Float> perLevel, Map<String, Float> caps, Hit hit,
                        Dodge dodge, float sweepFraction, int skillPointsPerLevel, OutOfCombat outOfCombat) {
        public static final Codec<Rules> CODEC = RecordCodecBuilder.create(i -> i.group(
                Codec.unboundedMap(Codec.STRING, Codec.FLOAT).optionalFieldOf("base", Map.of()).forGetter(Rules::base),
                Codec.unboundedMap(Codec.STRING, Codec.FLOAT).optionalFieldOf("per_level", Map.of())
                        .forGetter(Rules::perLevel),
                Codec.unboundedMap(Codec.STRING, Codec.FLOAT).optionalFieldOf("caps", Map.of()).forGetter(Rules::caps),
                Hit.CODEC.optionalFieldOf("hit", Hit.DEFAULT).forGetter(Rules::hit),
                Dodge.CODEC.optionalFieldOf("dodge", Dodge.DEFAULT).forGetter(Rules::dodge),
                Codec.floatRange(0F, 1F).optionalFieldOf("sweep_fraction", 0.25F).forGetter(Rules::sweepFraction),
                Codec.intRange(0, 100).optionalFieldOf("skill_points_per_level", 3).forGetter(Rules::skillPointsPerLevel),
                OutOfCombat.CODEC.optionalFieldOf("out_of_combat", OutOfCombat.DEFAULT).forGetter(Rules::outOfCombat)
        ).apply(i, Rules::new));

        /** Sem o JSON: os números de antes da revisão (vida 100 + 10/VIT, mana 50 + 8/INT, stamina 100 + 2/AGI). */
        static final Rules DEFAULT = new Rules(
                Map.of("max_health", 100F, "max_mana", 50F, "max_stamina", 100F, "stamina_regen", 25F,
                        "physical_max", 2F, "physical_floor", 40F, "crit_bonus", 40F, "mana_regen", 1F),
                Map.of("max_health", 5F, "max_mana", 3F),
                Map.of("physical_floor", 95F, "crit_chance", 75F, "cc_reduction", 60F, "magic_effect_resistance", 60F,
                        "knockback_resistance", 80F, "dodge_fatigue_reduction", 90F),
                Hit.DEFAULT, Dodge.DEFAULT, 0.25F, 3, OutOfCombat.DEFAULT);
    }

    public static final DataDefinitions<Rules> RULES = new DataDefinitions<>("oldstories/combat", Rules.CODEC, "regra de combate");
    public static final DataDefinitions<AttributeRule> ATTRIBUTES =
            new DataDefinitions<>("oldstories/attribute", AttributeRule.CODEC, "atributo");

    private static final ResourceLocation DEFAULT_ID = ResourceLocation.fromNamespaceAndPath(OldStories.MODID, "default");

    public static Rules rules() {
        Rules r = RULES.get(DEFAULT_ID);
        return r == null ? Rules.DEFAULT : r;
    }

    /** A regra do atributo (arquivo {@code attribute/<id>.json} do namespace do mod), ou null. */
    public static AttributeRule attribute(RpgAttribute attribute) {
        return ATTRIBUTES.get(ResourceLocation.fromNamespaceAndPath(OldStories.MODID, attribute.id()));
    }
}
