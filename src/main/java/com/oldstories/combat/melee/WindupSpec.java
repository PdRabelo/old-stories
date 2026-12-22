package com.oldstories.combat.melee;

import java.util.List;
import java.util.Optional;

import com.mojang.serialization.Codec;
import com.mojang.serialization.MapCodec;
import com.mojang.serialization.codecs.RecordCodecBuilder;

import net.minecraft.resources.ResourceLocation;

/**
 * O golpe carregado de uma skill (docs/CLASSE_GUERREIRO.md, Golpe Esmagador): ergue a arma durante a conjuração e
 * descarrega quando ela acaba. É o evento {@code windup_strike}, no tick 0 da fase {@code active}; o preparo
 * ({@code phases.cast}) começa sozinho, com a animação. Quem conta é o {@link WindupServer}.
 *
 * <pre>
 * {"type": "windup_strike", "heavy": 1.3, "power_mul": 1, "area": 1, "active": 2, "speed": 0,
 *  "shape": {"type": "line", "width": 1, "range": 5}, "max_targets": 6, "effect": {"mul": 1},
 *  "fx": "oldstories:x", "wide_fx": "oldstories:x_wide", "hit_fx": "...", "mark_fx": "...",
 *  "again": {"delay": 6, "range": 5.5, "fx": "...", "ground_fx": "..."},
 *  "body": {"anim": "oldstories:crushing_sword", "windup": 10, "freeze": 4, "recover": 12, "step": 1,
 *           "glint_fx": "oldstories:y", "glint_at": 5, "break_push": 0.7}}
 * </pre>
 *
 * @param heavy      a potência, em vezes a do golpe pesado da arma na mão
 * @param powerMul   multiplica a potência (as formas por arma mexem aqui)
 * @param shape      a área; vazia = o golpe pesado da arma, com os acertos, a outra mão e as costas dele
 * @param maxTargets quantos alvos; vazio = os do pesado
 * @param area       multiplica a área (o marco do rank 3)
 * @param active     por quantos ticks a área acerta (só com {@code shape} parada)
 * @param speed      maior que 0: a linha corre pelo chão a tantos blocos por tick e fere quem ela alcança; segue degrau
 *                   de 1 bloco, para em parede e buraco. A partir de {@code range}, sai inteira no mesmo tick
 * @param effect     o efeito da arma, garantido
 * @param fx         a forma no chão, nos pés e virada para a mira, com o raio igual ao alcance
 * @param wideFx     no lugar de {@code fx} quando {@code area} passa de 1
 */
public record WindupSpec(float heavy, float powerMul, Optional<WeaponFamily.Shape> shape, Optional<Integer> maxTargets,
                         float area, int active, float speed, SkillStrike.Effect effect,
                         List<SkillStrike.Control> controls, Optional<ResourceLocation> fx,
                         Optional<ResourceLocation> wideFx, Optional<ResourceLocation> hitFx,
                         Optional<ResourceLocation> markFx, Optional<Again> again, Body body) {

    /** O segundo impacto no mesmo alvo (o machado arranca), {@code delay} ticks depois, se ele estiver a {@code range}. */
    public record Again(int delay, float range, Optional<ResourceLocation> fx, Optional<ResourceLocation> groundFx) {
        static final Codec<Again> CODEC = RecordCodecBuilder.create(i -> i.group(
                Codec.intRange(1, 100).fieldOf("delay").forGetter(Again::delay),
                Codec.floatRange(0F, 16F).optionalFieldOf("range", 5F).forGetter(Again::range),
                ResourceLocation.CODEC.optionalFieldOf("fx").forGetter(Again::fx),
                ResourceLocation.CODEC.optionalFieldOf("ground_fx").forGetter(Again::groundFx)
        ).apply(i, Again::new));
    }

    /**
     * O corpo.
     *
     * @param windup    o preparo com que a animação foi escrita (o de verdade, da conjuração, estica ou encurta essa parte)
     * @param freeze    ticks cravado depois do impacto (parado também na animação)
     * @param recover   ticks do impacto até ficar livre; sem {@code shape}, o ativo e a recuperação do pesado
     * @param step      o passo à frente, em blocos, que termina no impacto
     * @param glintFx   o brilho que corre do punho à ponta, a partir do tick {@code glintAt} da animação
     * @param breakPush empurrão (blocos por tick) que corta o preparo; atordoar corta sempre
     */
    public record Body(ResourceLocation anim, int windup, int freeze, int recover, float step,
                       Optional<ResourceLocation> glintFx, int glintAt, float breakPush) {
        static final Codec<Body> CODEC = RecordCodecBuilder.create(i -> i.group(
                ResourceLocation.CODEC.fieldOf("anim").forGetter(Body::anim),
                Codec.intRange(1, 200).fieldOf("windup").forGetter(Body::windup),
                Codec.intRange(0, 100).optionalFieldOf("freeze", 0).forGetter(Body::freeze),
                Codec.intRange(1, 200).optionalFieldOf("recover", 12).forGetter(Body::recover),
                Codec.floatRange(0F, 8F).optionalFieldOf("step", 0F).forGetter(Body::step),
                ResourceLocation.CODEC.optionalFieldOf("glint_fx").forGetter(Body::glintFx),
                Codec.intRange(0, 200).optionalFieldOf("glint_at", 0).forGetter(Body::glintAt),
                Codec.floatRange(0F, 10F).optionalFieldOf("break_push", 0.7F).forGetter(Body::breakPush)
        ).apply(i, Body::new));
    }

    public static final MapCodec<WindupSpec> MAP_CODEC = RecordCodecBuilder.mapCodec(i -> i.group(
            Codec.floatRange(0F, 20F).optionalFieldOf("heavy", 1F).forGetter(WindupSpec::heavy),
            Codec.floatRange(0F, 10F).optionalFieldOf("power_mul", 1F).forGetter(WindupSpec::powerMul),
            WeaponFamily.Shape.CODEC.optionalFieldOf("shape").forGetter(WindupSpec::shape),
            Codec.intRange(1, 64).optionalFieldOf("max_targets").forGetter(WindupSpec::maxTargets),
            Codec.floatRange(0.1F, 4F).optionalFieldOf("area", 1F).forGetter(WindupSpec::area),
            Codec.intRange(1, 20).optionalFieldOf("active", 2).forGetter(WindupSpec::active),
            Codec.floatRange(0F, 64F).optionalFieldOf("speed", 0F).forGetter(WindupSpec::speed),
            SkillStrike.Effect.CODEC.optionalFieldOf("effect", SkillStrike.Effect.SURE).forGetter(WindupSpec::effect),
            SkillStrike.Control.CODEC.listOf().optionalFieldOf("controls", List.of()).forGetter(WindupSpec::controls),
            ResourceLocation.CODEC.optionalFieldOf("fx").forGetter(WindupSpec::fx),
            ResourceLocation.CODEC.optionalFieldOf("wide_fx").forGetter(WindupSpec::wideFx),
            ResourceLocation.CODEC.optionalFieldOf("hit_fx").forGetter(WindupSpec::hitFx),
            ResourceLocation.CODEC.optionalFieldOf("mark_fx").forGetter(WindupSpec::markFx),
            Again.CODEC.optionalFieldOf("again").forGetter(WindupSpec::again),
            Body.CODEC.fieldOf("body").forGetter(WindupSpec::body)
    ).apply(i, WindupSpec::new));

    /** Sem forma própria: é o pesado da arma, com o preparo da skill. */
    public boolean asHeavy() {
        return shape.isEmpty();
    }

    /** O golpe no formato da máquina, com a arma {@code family}: potência, área e acertos já resolvidos. */
    WeaponFamily.Move move(WeaponFamily family) {
        WeaponFamily.Move h = family.heavy();
        float mul = heavy * powerMul;
        WeaponFamily.MoveEffect sure = new WeaponFamily.MoveEffect(0F, true, 1);
        int targets = maxTargets.orElse(h.maxTargets());
        if (asHeavy()) {
            return new WeaponFamily.Move("", body.windup(), h.active(), h.recover(), h.power() * mul,
                    widened(h.shape()), targets, 0F, -1, sure, h.strikes(),
                    h.offhand().map(o -> new WeaponFamily.Offhand(o.delay(), o.power() * mul)), h.backstab(), true);
        }
        return new WeaponFamily.Move("", body.windup(), active, body.recover(), h.power() * mul, widened(shape.get()),
                targets, 0F, -1, sure, 1, Optional.empty(), 1F, true);
    }

    private WeaponFamily.Shape widened(WeaponFamily.Shape s) {
        return area == 1F ? s : new WeaponFamily.Shape(s.type(), Math.min(360F, s.angle() * area), s.range() * area,
                s.width() * area, s.radius() * area, s.offset());
    }

    /** Ticks do impacto até ficar livre. */
    int recover(WeaponFamily family) {
        return asHeavy() ? family.heavy().active() + family.heavy().recover() : body.recover();
    }

    /** O golpe para a conta do acerto. */
    SkillStrike strike(WeaponFamily.Move move) {
        return new SkillStrike(move.power(), 1F, move.shape(), move.maxTargets(), controls, hitFx, markFx,
                Optional.of(effect));
    }

    /** A arrancada: o mesmo golpe, com o efeito dela no alvo. */
    SkillStrike second(WeaponFamily.Move move, Again a) {
        return new SkillStrike(move.power(), 1F, move.shape(), 1, controls, a.fx().or(() -> hitFx), Optional.empty(),
                Optional.of(effect));
    }

    Optional<ResourceLocation> groundFx() {
        return area > 1F ? wideFx.or(() -> fx) : fx;
    }
}
