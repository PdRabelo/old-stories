package com.oldstories.combat.melee;

import java.util.List;
import java.util.Optional;

import com.mojang.serialization.Codec;
import com.mojang.serialization.DataResult;
import com.mojang.serialization.codecs.RecordCodecBuilder;

import net.minecraft.resources.ResourceLocation;

/**
 * O golpe de uma skill com a arma que está na mão (docs/CLASSE_GUERREIRO.md): a mesma conta do golpe comum
 * ({@link MeleeStrike}: faixa física, crítico, acerto, efeito da arma), com a potência e a forma da skill.
 *
 * <pre>
 * {"power": 150, "power_mul": 1, "shape": {"type": "arc", "angle": 90, "range": 3}, "max_targets": 3,
 *  "controls": [{"push": 2, "stun": 10, "max_size": "medium"}],
 *  "hit_fx": "oldstories:x", "mark_fx": "oldstories:y", "effect": {"mul": 1}, "combo": {"opens": 60}}
 * </pre>
 *
 * @param powerMul multiplica a potência (as formas por arma mexem aqui, para não refazer a lista dos ranks)
 * @param controls empurrão e atordoamento no acerto; com mais de um valendo para o alvo, fica o maior de cada
 * @param hitFx    o efeito do acerto no lugar do pesado da arma
 * @param markFx   um efeito a mais em cada alvo
 * @param effect   o efeito da arma garantido; vazio = o sorteio do golpe comum
 * @param heavy    a potência em vezes a força da arma nas skills ({@link WeaponFamily#skillBase}), no lugar de {@code power}
 * @param body     golpe do escudo ou do corpo: a arma não entra com o efeito nem com o crítico dela; sem {@code hit_fx}, não
 *                 toca nada
 * @param combo    abre a guarda do alvo, ou arremata quem está com ela aberta ({@link Openings})
 */
public record SkillStrike(float power, float powerMul, WeaponFamily.Shape shape, int maxTargets, List<Control> controls,
                          Optional<ResourceLocation> hitFx, Optional<ResourceLocation> markFx,
                          Optional<Effect> effect, Optional<Float> heavy, boolean body, Combo combo) {
    /** Quem é atingido já foi escolhido por outro caminho (quem o corpo leva, em quem o mob bate). */
    public static final WeaponFamily.Shape ANY = new WeaponFamily.Shape("arc", 360F, 1F, 0F, 0F, 0F);

    /**
     * O papel do golpe no combo físico: {@code opens} ticks de Desequilibrado em quem leva, ou {@code finisher} vezes o
     * dano em quem está Desequilibrado, atordoado ou no ar.
     */
    public record Combo(int opens, float finisher) {
        public static final Combo NONE = new Combo(0, 1F);
        public static final Codec<Combo> CODEC = RecordCodecBuilder.create(i -> i.group(
                Codec.intRange(0, 1200).optionalFieldOf("opens", 0).forGetter(Combo::opens),
                Codec.floatRange(1F, 10F).optionalFieldOf("finisher", 1F).forGetter(Combo::finisher)
        ).apply(i, Combo::new));
    }

    /**
     * O efeito da arma, sem sorteio. {@code mul} multiplica o que ele tem de forte: acúmulos (se a arma acumula) ou a
     * duração e o total (sangramento que só renova), os ticks parado, a parte do bônus de crítico; em perfurar, cada
     * vez a mais soma de novo o que a arma já ignora. Os outros campos trocam o número da arma (-1 = o dela); o que a
     * maestria soma continua somando. {@code roll}: nada disso; é o sorteio do golpe comum.
     */
    public record Effect(float mul, int ticks, float percent, float distance, boolean roll) {
        public static final Effect SURE = new Effect(1F, -1, -1F, -1F, false);
        public static final Codec<Effect> CODEC = RecordCodecBuilder.create(i -> i.group(
                Codec.floatRange(0F, 10F).optionalFieldOf("mul", 1F).forGetter(Effect::mul),
                Codec.intRange(-1, 1200).optionalFieldOf("ticks", -1).forGetter(Effect::ticks),
                Codec.floatRange(-1F, 100F).optionalFieldOf("percent", -1F).forGetter(Effect::percent),
                Codec.floatRange(-1F, 8F).optionalFieldOf("distance", -1F).forGetter(Effect::distance),
                Codec.BOOL.optionalFieldOf("roll", false).forGetter(Effect::roll)
        ).apply(i, Effect::new));

        /** @param base o efeito da família; {@code boosted} o mesmo com o que o personagem soma */
        WeaponEffect apply(WeaponEffect base, WeaponEffect boosted) {
            float t = boosted.ticks() + (ticks < 0 ? 0 : ticks - base.ticks());
            float p = boosted.percent() + (percent < 0 ? 0F : percent - base.percent());
            float d = distance < 0 ? boosted.distance()
                    : distance * (base.distance() > 0F ? boosted.distance() / base.distance() : 1F);
            switch (base.type()) {
                case "pierce" -> p = Math.min(100F, p + base.percent() * (mul - 1F));
                case "bleed" -> {
                    if (base.maxStacks() == 1) {
                        t *= mul;
                        p *= mul;
                    }
                }
                case "stun", "knockdown" -> t *= mul;
                default -> { }
            }
            return new WeaponEffect(base.type(), 100F, Math.round(t), p, boosted.maxStacks(), d);
        }

        /** Acúmulos por acerto, na arma que acumula. */
        int stacks(WeaponEffect base, int each) {
            return base.maxStacks() > 1 ? Math.max(1, Math.round(each * mul)) : each;
        }
    }

    /**
     * Empurra {@code push} blocos, joga {@code lift} blocos para o alto e atordoa {@code stun} ticks (contados da queda) quem
     * for até do porte {@code maxSize}.
     */
    public record Control(float push, int stun, String maxSize, float lift) {
        public static final Codec<Control> CODEC = RecordCodecBuilder.<Control>create(i -> i.group(
                Codec.floatRange(0F, 16F).optionalFieldOf("push", 0F).forGetter(Control::push),
                Codec.intRange(0, 200).optionalFieldOf("stun", 0).forGetter(Control::stun),
                Codec.STRING.optionalFieldOf("max_size", "medium").forGetter(Control::maxSize),
                Codec.floatRange(0F, 8F).optionalFieldOf("lift", 0F).forGetter(Control::lift)
        ).apply(i, Control::new)).validate(c -> WeaponEffects.SIZES.contains(c.maxSize) ? DataResult.success(c)
                : DataResult.error(() -> "max_size \"" + c.maxSize + "\" (use " + WeaponEffects.SIZES + ")"));
    }

    public static final Codec<SkillStrike> CODEC = RecordCodecBuilder.create(i -> i.group(
            Codec.floatRange(0F, 5000F).optionalFieldOf("power", 100F).forGetter(SkillStrike::power),
            Codec.floatRange(0F, 10F).optionalFieldOf("power_mul", 1F).forGetter(SkillStrike::powerMul),
            WeaponFamily.Shape.CODEC.optionalFieldOf("shape", ANY).forGetter(SkillStrike::shape),
            Codec.intRange(1, 64).optionalFieldOf("max_targets", 6).forGetter(SkillStrike::maxTargets),
            Control.CODEC.listOf().optionalFieldOf("controls", List.of()).forGetter(SkillStrike::controls),
            ResourceLocation.CODEC.optionalFieldOf("hit_fx").forGetter(SkillStrike::hitFx),
            ResourceLocation.CODEC.optionalFieldOf("mark_fx").forGetter(SkillStrike::markFx),
            Effect.CODEC.optionalFieldOf("effect").forGetter(SkillStrike::effect),
            Codec.floatRange(0F, 20F).optionalFieldOf("heavy").forGetter(SkillStrike::heavy),
            Codec.BOOL.optionalFieldOf("body", false).forGetter(SkillStrike::body),
            Combo.CODEC.optionalFieldOf("combo", Combo.NONE).forGetter(SkillStrike::combo)
    ).apply(i, SkillStrike::new));

    /** O golpe no formato da máquina (é um pesado: a guarda do mob, a pausa e a interrupção o tratam como tal). */
    MeleeMachine.Swing swing(ResourceLocation familyId, WeaponFamily family) {
        float base = heavy.map(mul -> mul * family.skillBase()).orElse(power);
        WeaponFamily.Move move = new WeaponFamily.Move("", 0, 1, 0, base * powerMul, shape, maxTargets, 0F, -1,
                effect.isPresent() && !effect.get().roll() ? new WeaponFamily.MoveEffect(0F, true, 1) : WeaponFamily.MoveEffect.NONE, 1,
                Optional.empty(), 1F, true);
        return new MeleeMachine.Swing(familyId, family, -1, move, 0, 1, 0, 0, 0);
    }
}
