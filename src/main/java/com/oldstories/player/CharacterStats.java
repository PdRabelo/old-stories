package com.oldstories.player;

import java.util.HashMap;
import java.util.Map;

/**
 * Os números do personagem (docs/EQUIPAMENTO.md 3.1 e 3.4): base + nível + atributos (regras em {@link CombatRules}) +
 * equipamento ativo, com os tetos aplicados. Imutável; {@link PlayerStats} guarda o último calculado.
 *
 * <p>As chaves e as unidades (quem lê cada uma):
 * <ul>
 * <li>{@code max_health}, {@code max_mana}, {@code max_stamina}: pontos. {@code stamina_regen}: por segundo.
 * {@code stamina_regen_percent}: % a mais na regeneração (Fôlego). {@code stamina_on_kill}: stamina ao matar um mob, e
 * {@code stamina_on_skill_kill}: a mais quando a morte foi com uma skill (Segundo Fôlego).
 * <li>{@code physical_max}: teto do dano físico sem arma (a arma soma {@code physical_attack}). {@code physical_floor}:
 * o piso do golpe, em % do teto. {@code accuracy}: precisão contra a {@code evasion} do mob.
 * <li>{@code crit_chance} (%), {@code crit_bonus} (% a mais sobre o dano máximo).
 * <li>{@code attack_speed} (% sobre a velocidade de ataque), {@code reach} (blocos a mais de alcance).
 * <li>{@code cast_speed}: conjuração = tempo × 100 / (100 + cast_speed).
 * <li>{@code dodge_fatigue_reduction} (% do acréscimo das esquivas seguidas que some), {@code dodge_distance} (%),
 * {@code dodge_cost_reduction} (stamina a menos no custo base da esquiva), {@code dodge_cost} (stamina a mais: o peso da armadura de
 * ferro; entra descontado na redução, que fica negativa quando o peso ganha), {@code can_dodge} (maior que zero = o personagem
 * esquiva; vem da classe, {@link ClassDefinition#stats()}).
 * <li>{@code damage_<família>} e {@code attack_speed_<família>} (%) e {@code effect_*_<família>}
 * ({@code WeaponEffect.boosted}): só com aquela família de arma (maestrias).
 * <li>{@code defense} e {@code resistance}: dano físico e mágico × 100 / (100 + valor).
 * <li>{@code cc_reduction} e {@code magic_effect_resistance} (% a menos de duração dos status de controle e dos
 * efeitos mágicos), {@code knockback_resistance} (% do empurrão que some).
 * <li>{@code effect_chance} (% a mais na chance de efeito secundário das magias).
 * <li>{@code magic_power}: o Poder Mágico, em pontos (docs/CLASSES_MAGO.md seção 3). O jogador não sobe direto: vem da
 * INT, da arma e do equipamento. As skills dão uma porcentagem dele ({@code "power"} no JSON da skill).
 * <li>{@code mana_regen}: mana por segundo, em combate; fora de combate, vezes o multiplicador das regras.
 * <li>{@code cast_interrupt_threshold}: % da vida máxima que um golpe tem de tirar para interromper a conjuração
 * (0 = qualquer golpe interrompe; a passiva Concentração sobe). {@code cast_forgive}: quantos golpes que interromperiam são
 * perdoados em cada conjuração.
 * <li>{@code mana_calm_bonus} (% a mais na regeneração de mana) depois de {@code mana_calm_ticks} sem conjurar.
 * <li>Passivas do Guerreiro: {@code max_health_percent} (% da vida máxima, depois de tudo somado),
 * {@code combat_health_regen} (% da regeneração de vida que vale em combate), {@code damage_below_half} e
 * {@code damage_below_quarter} (% a mais no dano causado abaixo de metade e, somando, abaixo de um quarto da vida),
 * {@code attack_speed_below_quarter} (%), {@code block_cost_reduction} (% da stamina do bloqueio),
 * {@code guard_break_reduction} (% do tempo de guarda quebrada), {@code block_arc_bonus} (graus a mais no bloqueio),
 * {@code block_bonus} (pontos a mais na % do dano que o escudo segura).
 * </ul>
 * O id de um atributo ({@code strength}...) também é chave: os pontos dele que vêm do equipamento (docs/REFINO.md 6.1).
 * Além do equipamento, somam as passivas aprendidas na árvore de skills.
 */
public record CharacterStats(Map<String, Float> values) {

    public static final CharacterStats EMPTY = new CharacterStats(Map.of());

    public float get(String key) {
        return values.getOrDefault(key, 0F);
    }

    /** Este personagem tem esquiva? É da classe (o Guerreiro tem, o Mago não). */
    public boolean canDodge() {
        return get("can_dodge") > 0F;
    }

    /** Os números de um personagem com esse nível, esses atributos e esse equipamento ativo (e passivas). */
    public static CharacterStats compute(int level, Map<RpgAttribute, Integer> attributes, Map<String, Float> equipment) {
        CombatRules.Rules rules = CombatRules.rules();
        Map<String, Float> out = new HashMap<>(rules.base());
        rules.perLevel().forEach((k, v) -> out.merge(k, v * Math.max(0, level - 1), Float::sum));
        for (RpgAttribute attribute : RpgAttribute.values()) {
            CombatRules.AttributeRule rule = CombatRules.attribute(attribute);
            // o atributo que o equipamento dá vale como ponto gasto, mas não conta para requisito de outra peça
            float points = attributes.getOrDefault(attribute, StatFormulas.BASE_ATTRIBUTE) + equipment.getOrDefault(attribute.id(), 0F);
            if (rule != null) {
                rule.perPoint().forEach((k, v) -> out.merge(k, v * points, Float::sum));
            }
        }
        equipment.forEach((k, v) -> out.merge(k, v, Float::sum));
        float weight = out.getOrDefault("dodge_cost", 0F);
        if (weight != 0F) {
            out.merge("dodge_cost_reduction", -weight, Float::sum);
        }
        float health = out.getOrDefault("max_health_percent", 0F);
        if (health != 0F) {
            out.computeIfPresent("max_health", (k, v) -> v * (1F + health / 100F));
        }
        rules.caps().forEach((k, cap) -> out.computeIfPresent(k, (key, v) -> Math.min(v, cap)));
        return new CharacterStats(Map.copyOf(out));
    }

    /** Chance de acerto (0 a 1) de um golpe físico com essa precisão contra essa evasão. */
    public static float hitChance(float accuracy, float evasion) {
        CombatRules.Hit hit = CombatRules.rules().hit();
        float pct = hit.base() + (accuracy - evasion) * hit.perPoint();
        return Math.max(hit.min(), Math.min(hit.max(), pct)) / 100F;
    }

    /** Redução de dano por defesa ou resistência: dano × 100 / (100 + valor). */
    public static float reduce(float amount, float value) {
        // amount * (100 / (100 + valor)): o /kill dá Float.MAX_VALUE, e multiplicar por 100 antes estourava para
        // infinito (o vanilla então fazia inf - inf e a vida do jogador virava NaN).
        return value <= 0 ? amount : amount * (100F / (100F + value));
    }
}
