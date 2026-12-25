package com.oldstories.combat.melee;

import java.util.List;
import java.util.Map;
import java.util.Optional;

import com.mojang.serialization.Codec;
import com.mojang.serialization.DataResult;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import com.oldstories.data.DataDefinitions;

import net.minecraft.resources.ResourceLocation;

/**
 * Uma família de arma do corpo a corpo (docs/COMBATE_CORPO_A_CORPO.md seções 4 e 5), lida de
 * {@code data/<ns>/oldstories/weapon_family/<id>.json}. O item aponta para a família pelo {@code "family"} do JSON de
 * equipamento ({@code "family": "sword"} = {@code oldstories:sword}).
 *
 * <pre>
 * {"name": "Espada", "hands": 1, "charge_ticks": 12,
 *  "effect": {"type": "bleed", "chance": 20, "percent": 30, "ticks": 60, "max_stacks": 1},
 *  "trail": {"fx": "oldstories:melee_trail_sword", "length": 1.05},
 *  "hit_fx": "oldstories:melee_hit_sword", "dps_ratio": 1.0,
 *  "combo": [{"name": "corte horizontal", "windup": 4, "active": 3, "recover": 6, "power": 100,
 *             "shape": {"type": "arc", "angle": 100, "range": 3.0}, "cancel_at": 3}, ...],
 *  "heavy": {...}}
 * </pre>
 *
 * <ul>
 * <li>{@code hands}: 2 = a mão secundária não bloqueia (espadão, katar).
 * <li>{@code paired}: um item só que é um par (katar): ocupa as duas mãos, aparece uma em cada, e o que estiver na mão
 * secundária não aparece, não é usado e não soma.
 * <li>{@code dual}: a família que vale quando a mão secundária leva uma arma da mesma família (adaga + adaga =
 * {@code oldstories:dual_daggers}).
 * <li>{@code effect}: o efeito ao acertar, que é da arma (C6). {@code crit_chance}: chance de crítico a mais com ela.
 * <li>{@code skill_power}: a força da arma nas skills (o que {@code heavy: 1} vale nelas); sem ele, o golpe pesado inteiro.
 * O golpe comum e o pesado podem ficar mais fracos sem levar as skills junto (docs/BALANCO_COMBATE.md 8).
 * <li>{@code dps_ratio}: o DPS relativo alvo (a espada é a régua, 1,0); o laboratório confere (seção 11).
 * </ul>
 * Os números de tempo são em ticks (20 = 1 s) e os golpes já saem com a velocidade de ataque aplicada pela
 * {@link MeleeMachine}.
 */
public record WeaponFamily(String name, int hands, int chargeTicks, List<Move> combo, Move heavy,
                           Optional<WeaponEffect> effect, float critChance, Optional<Trail> trail,
                           Optional<ResourceLocation> hitFx, Optional<ResourceLocation> heavyHitFx,
                           Optional<ResourceLocation> dual, float dpsRatio, boolean paired, float skillPower) {

    /** A forma da área do golpe (4.1): arco na altura do corpo, linha que segue o olhar, círculo à frente. */
    public record Shape(String type, float angle, float range, float width, float radius, float offset) {
        public static final List<String> TYPES = List.of("arc", "line", "circle");
        public static final Codec<Shape> CODEC = RecordCodecBuilder.<Shape>create(i -> i.group(
                Codec.STRING.optionalFieldOf("type", "arc").forGetter(Shape::type),
                Codec.floatRange(1F, 360F).optionalFieldOf("angle", 90F).forGetter(Shape::angle),
                Codec.floatRange(0F, 16F).optionalFieldOf("range", 3F).forGetter(Shape::range),
                Codec.floatRange(0F, 8F).optionalFieldOf("width", 1F).forGetter(Shape::width),
                Codec.floatRange(0F, 8F).optionalFieldOf("radius", 2F).forGetter(Shape::radius),
                Codec.floatRange(-4F, 8F).optionalFieldOf("offset", 0F).forGetter(Shape::offset)
        ).apply(i, Shape::new)).validate(s -> TYPES.contains(s.type) ? DataResult.success(s)
                : DataResult.error(() -> "shape.type \"" + s.type + "\" (use arc, line ou circle)"));

        /** Até onde a forma alcança a partir do jogador (para buscar os candidatos). */
        public float reach() {
            return switch (type) {
                case "circle" -> Math.abs(offset) + radius;
                default -> range;
            };
        }
    }

    /**
     * O efeito da arma no golpe: {@code bonus} soma pontos na chance, {@code sure} garante, {@code stacks} quantos
     * acúmulos o golpe põe (machado pesado: 2, katar pesado: 3).
     */
    public record MoveEffect(float bonus, boolean sure, int stacks) {
        public static final MoveEffect NONE = new MoveEffect(0F, false, 1);
        public static final Codec<MoveEffect> CODEC = RecordCodecBuilder.create(i -> i.group(
                Codec.floatRange(0F, 100F).optionalFieldOf("bonus", 0F).forGetter(MoveEffect::bonus),
                Codec.BOOL.optionalFieldOf("sure", false).forGetter(MoveEffect::sure),
                Codec.intRange(1, 10).optionalFieldOf("stacks", 1).forGetter(MoveEffect::stacks)
        ).apply(i, MoveEffect::new));
    }

    /** O golpe da mão secundária (adagas duplas, C8): {@code delay} ticks depois do começo do ativo, {@code power}%. */
    public record Offhand(int delay, float power) {
        public static final Codec<Offhand> CODEC = RecordCodecBuilder.create(i -> i.group(
                Codec.intRange(1, 20).optionalFieldOf("delay", 3).forGetter(Offhand::delay),
                Codec.floatRange(0F, 400F).optionalFieldOf("power", 35F).forGetter(Offhand::power)
        ).apply(i, Offhand::new));
    }

    /**
     * Um golpe (4.1). {@code strikes} &gt; 1 divide o ativo em vários acertos (as três estocadas da katar): cada alvo
     * leva no máximo um por acerto. {@code backstab}: multiplica o dano pelas costas (adaga pesada: 2).
     * {@code interrupt}: o golpe interrompe o preparo de mob pequeno (o pesado, seção 10).
     */
    public record Move(String name, int windup, int active, int recover, float power, Shape shape, int maxTargets,
                       float step, int cancelAt, MoveEffect effect, int strikes, Optional<Offhand> offhand,
                       float backstab, boolean interrupt) {
        public static final Codec<Move> CODEC = RecordCodecBuilder.<Move>create(i -> i.group(
                Codec.STRING.optionalFieldOf("name", "").forGetter(Move::name),
                Codec.intRange(0, 100).fieldOf("windup").forGetter(Move::windup),
                Codec.intRange(1, 60).fieldOf("active").forGetter(Move::active),
                Codec.intRange(0, 100).fieldOf("recover").forGetter(Move::recover),
                Codec.floatRange(0F, 1000F).optionalFieldOf("power", 100F).forGetter(Move::power),
                Shape.CODEC.fieldOf("shape").forGetter(Move::shape),
                Codec.intRange(1, 32).optionalFieldOf("max_targets", 6).forGetter(Move::maxTargets),
                Codec.floatRange(0F, 8F).optionalFieldOf("step", 0F).forGetter(Move::step),
                Codec.intRange(-1, 100).optionalFieldOf("cancel_at", -1).forGetter(Move::cancelAt),
                MoveEffect.CODEC.optionalFieldOf("effect", MoveEffect.NONE).forGetter(Move::effect),
                Codec.intRange(1, 10).optionalFieldOf("strikes", 1).forGetter(Move::strikes),
                Offhand.CODEC.optionalFieldOf("offhand").forGetter(Move::offhand),
                Codec.floatRange(1F, 10F).optionalFieldOf("backstab", 1F).forGetter(Move::backstab),
                Codec.BOOL.optionalFieldOf("interrupt", false).forGetter(Move::interrupt)
        ).apply(i, Move::new)).validate(Move::validate);

        private static DataResult<Move> validate(Move m) {
            if (m.strikes > m.active) {
                return DataResult.error(() -> "golpe \"" + m.name + "\": strikes (" + m.strikes + ") maior que active ("
                        + m.active + ")");
            }
            if (m.offhand.isPresent() && m.offhand.get().delay() + m.active > m.active + m.recover) {
                return DataResult.error(() -> "golpe \"" + m.name + "\": a mão secundária (delay "
                        + m.offhand.get().delay() + ") passa do fim da recuperação");
            }
            return DataResult.success(m);
        }

        /** O tick da recuperação a partir do qual a esquiva cancela (sem o campo: o {@code cancel.recover_from}). */
        public int cancelTick() {
            return Math.min(cancelAt < 0 ? MeleeRules.get().cancel().recoverFrom() : cancelAt, recover);
        }
    }

    /** O rastro da arma (forja de efeitos, camada {@code blade}): o efeito e o comprimento da lâmina em blocos. */
    public record Trail(ResourceLocation fx, float length) {
        public static final Codec<Trail> CODEC = RecordCodecBuilder.create(i -> i.group(
                ResourceLocation.CODEC.fieldOf("fx").forGetter(Trail::fx),
                Codec.floatRange(0.1F, 4F).optionalFieldOf("length", 1F).forGetter(Trail::length)
        ).apply(i, Trail::new));
    }

    public static final Codec<WeaponFamily> CODEC = RecordCodecBuilder.<WeaponFamily>create(i -> i.group(
            Codec.STRING.optionalFieldOf("name", "").forGetter(WeaponFamily::name),
            Codec.intRange(1, 2).optionalFieldOf("hands", 1).forGetter(WeaponFamily::hands),
            Codec.intRange(1, 100).optionalFieldOf("charge_ticks", 12).forGetter(WeaponFamily::chargeTicks),
            Move.CODEC.listOf().fieldOf("combo").forGetter(WeaponFamily::combo),
            Move.CODEC.fieldOf("heavy").forGetter(WeaponFamily::heavy),
            WeaponEffect.CODEC.optionalFieldOf("effect").forGetter(WeaponFamily::effect),
            Codec.floatRange(0F, 100F).optionalFieldOf("crit_chance", 0F).forGetter(WeaponFamily::critChance),
            Trail.CODEC.optionalFieldOf("trail").forGetter(WeaponFamily::trail),
            ResourceLocation.CODEC.optionalFieldOf("hit_fx").forGetter(WeaponFamily::hitFx),
            ResourceLocation.CODEC.optionalFieldOf("heavy_hit_fx").forGetter(WeaponFamily::heavyHitFx),
            ResourceLocation.CODEC.optionalFieldOf("dual").forGetter(WeaponFamily::dual),
            Codec.floatRange(0.1F, 5F).optionalFieldOf("dps_ratio", 1F).forGetter(WeaponFamily::dpsRatio),
            Codec.BOOL.optionalFieldOf("paired", false).forGetter(WeaponFamily::paired),
            Codec.floatRange(0F, 2000F).optionalFieldOf("skill_power", 0F).forGetter(WeaponFamily::skillPower)
    ).apply(i, WeaponFamily::new)).validate(f -> f.combo.isEmpty()
            ? DataResult.error(() -> "família de arma sem golpes em \"combo\"") : DataResult.success(f));

    public static final Codec<Map<ResourceLocation, WeaponFamily>> MAP_CODEC =
            Codec.unboundedMap(ResourceLocation.CODEC, CODEC);

    public static final DataDefinitions<WeaponFamily> DEFINITIONS =
            new DataDefinitions<>("oldstories/weapon_family", CODEC, "família de arma");

    /** O pesado da arma inteiro: as estocadas da katar e a segunda adaga entram na soma. */
    public float heavyTotal() {
        return heavy.power() * heavy.strikes() + heavy.offhand().map(Offhand::power).orElse(0F);
    }

    /** A potência que uma skill de força 1 tira desta arma. */
    public float skillBase() {
        return skillPower > 0F ? skillPower : heavyTotal();
    }

    /** O golpe pelo índice da sequência ({@code -1} = o pesado). */
    public Move move(int index) {
        return index < 0 ? heavy : combo.get(Math.floorMod(index, combo.size()));
    }
}
