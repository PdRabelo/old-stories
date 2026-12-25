package com.oldstories.spell;

import java.util.ArrayList;
import java.util.Comparator;
import java.util.List;
import java.util.Optional;

import javax.annotation.Nullable;

import com.mojang.serialization.Codec;
import com.mojang.serialization.MapCodec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import com.oldstories.combat.melee.Openings;
import com.oldstories.combat.melee.SkillStrike;
import com.oldstories.entity.SwarmDart;
import com.oldstories.fx.FxNet;
import com.oldstories.magic.Elements;
import com.oldstories.skill.Element;

import net.minecraft.resources.ResourceLocation;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.level.ClipContext;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;

/**
 * Evento {@code swarm}: setas que se abrem em leque em volta de quem conjura (na conjuração) e, na saída, partem uma a uma,
 * sozinhas, repartidas entre os mobs perto da mira ({@link SwarmDart}). Vai no tick 0 da fase {@code active}.
 *
 * <pre>
 * { "type": "swarm", "count": 5, "amount": { "power": 16 }, "range": 10, "cone": 35, "open": 6, "gap": 2,
 *   "speed": [0.45, 1.0], "speed_ticks": 7, "turn": [0.08, 0.045], "fan": [0.5, 1.45, 0.95],
 *   "retarget": false, "master": { "power": 2, "fx": "...", "fx_hit": "..." },
 *   "fx": "oldstories:x_dart", "fx_go": "...", "fx_hit": "..." }
 * </pre>
 * {@code cone}: graus em volta da mira; {@code open}: em quantos ticks o leque se completa; {@code gap}: ticks entre uma saída
 * e a seguinte; {@code fan}: à frente, altura do centro e raio do leque; {@code retarget}: seta de alvo morto procura outro;
 * {@code master}: a última a sair é a mestra, com esse múltiplo do dano. {@code combo}: toda seta arremata; quem abre é a
 * última a chegar, para o enxame não se aproveitar da própria abertura.
 */
public record Swarm(int count, Amount amount, float range, float cone, int open, int gap, SwarmDart.Flight flight, Fan fan,
                    Element element, ResourceLocation damageType, boolean retarget, SkillStrike.Combo combo,
                    Optional<Master> master, ResourceLocation fx, Optional<ResourceLocation> goFx, Optional<ResourceLocation> hitFx)
        implements SpellAction {

    public record Fan(float ahead, float up, float radius) {
        static final Codec<Fan> CODEC = triple().xmap(v -> new Fan(v.get(0), v.get(1), v.get(2)),
                f -> List.of(f.ahead, f.up, f.radius));
    }

    public record Master(float power, ResourceLocation fx, Optional<ResourceLocation> hitFx) {
        static final Codec<Master> CODEC = RecordCodecBuilder.create(instance -> instance.group(
                Codec.floatRange(0F, 10F).fieldOf("power").forGetter(Master::power),
                ResourceLocation.CODEC.fieldOf("fx").forGetter(Master::fx),
                ResourceLocation.CODEC.optionalFieldOf("fx_hit").forGetter(Master::hitFx)
        ).apply(instance, Master::new));
    }

    private static Codec<List<Float>> triple() {
        return Codec.floatRange(-8F, 8F).listOf(3, 3);
    }

    private static Codec<List<Float>> pair(float max) {
        return Codec.floatRange(0F, max).listOf(2, 2);
    }

    private static final MapCodec<SwarmDart.Flight> FLIGHT = RecordCodecBuilder.mapCodec(instance -> instance.group(
            pair(4F).optionalFieldOf("speed", List.of(0.45F, 1F)).forGetter(f -> List.of(f.slow(), f.fast())),
            Codec.intRange(1, 100).optionalFieldOf("speed_ticks", 7).forGetter(SwarmDart.Flight::ramp),
            pair(3F).optionalFieldOf("turn", List.of(0.08F, 0.045F)).forGetter(f -> List.of(f.turn(), f.turnGrow()))
    ).apply(instance, (speed, ramp, turn) -> new SwarmDart.Flight(speed.get(0), speed.get(1), ramp, turn.get(0), turn.get(1))));

    static final MapCodec<Swarm> CODEC = RecordCodecBuilder.mapCodec(instance -> instance.group(
            Codec.intRange(1, 32).fieldOf("count").forGetter(Swarm::count),
            Amount.CODEC.fieldOf("amount").forGetter(Swarm::amount),
            Codec.floatRange(1F, 48F).fieldOf("range").forGetter(Swarm::range),
            Codec.floatRange(1F, 180F).optionalFieldOf("cone", 35F).forGetter(Swarm::cone),
            Codec.intRange(0, 100).optionalFieldOf("open", 6).forGetter(Swarm::open),
            Codec.intRange(0, 100).optionalFieldOf("gap", 2).forGetter(Swarm::gap),
            FLIGHT.forGetter(Swarm::flight),
            Fan.CODEC.optionalFieldOf("fan", new Fan(0.5F, 1.45F, 0.95F)).forGetter(Swarm::fan),
            Element.CODEC.optionalFieldOf("element", Element.ARCANE).forGetter(Swarm::element),
            ResourceLocation.CODEC.optionalFieldOf("damage_type", SpellDamage.SPELL).forGetter(Swarm::damageType),
            Codec.BOOL.optionalFieldOf("retarget", false).forGetter(Swarm::retarget),
            SkillStrike.Combo.CODEC.optionalFieldOf("combo", SkillStrike.Combo.NONE).forGetter(Swarm::combo),
            Master.CODEC.optionalFieldOf("master").forGetter(Swarm::master),
            ResourceLocation.CODEC.fieldOf("fx").forGetter(Swarm::fx),
            ResourceLocation.CODEC.optionalFieldOf("fx_go").forGetter(Swarm::goFx),
            ResourceLocation.CODEC.optionalFieldOf("fx_hit").forGetter(Swarm::hitFx)
    ).apply(instance, Swarm::new));

    /** Folga entre a primeira e a última seta chegarem no mesmo alvo, além da saída escalonada. */
    private static final int SPREAD_TICKS = 6;

    /** Abertura do leque, em graus para cada lado do alto. */
    private static final double SPREAD = 105;

    /** As setas desta skill, na ordem em que saem. */
    private record Darts(List<SwarmDart> list, Volley volley) {}

    /** O que as setas dividem: o dano travado na saída e quantas ainda não chegaram. */
    private static final class Volley {
        float damage;
        int flying;
    }

    @Override
    public String type() {
        return "swarm";
    }

    /** A mestra é a última. */
    private boolean isMaster(int turn) {
        return master.isPresent() && turn == count - 1;
    }

    @Override
    public void prepare(SkillRun run, int castTicks) {
        LivingEntity caster = run.caster().entity();
        //  as de fora saem primeiro, alternando os lados; a do meio por último
        List<Integer> order = new ArrayList<>();
        for (int i = 0; i < count; i++) {
            order.add(i);
        }
        order.sort(Comparator.<Integer>comparingDouble(i -> -Math.abs(i - (count - 1) / 2.0)).thenComparing(i -> i));
        List<SwarmDart> list = new ArrayList<>(count);
        Volley volley = new Volley();
        volley.flying = count;
        for (int turn = 0; turn < count; turn++) {
            int i = order.get(turn);
            double a = Math.toRadians(count == 1 ? 0 : -SPREAD + 2 * SPREAD * i / (count - 1));
            Vec3 slot = new Vec3(fan.ahead, fan.up + Math.cos(a) * fan.radius * 0.75, Math.sin(a) * fan.radius);
            Vec3 heading = new Vec3(0.75, 0.25 + 0.55 * Math.cos(a), 1.05 * Math.sin(a)).normalize();
            boolean big = isMaster(turn);
            list.add(SwarmDart.spawn(caster, big ? master.get().fx() : fx, run.projectileSeed(), slot, heading,
                    1 + i * open / count, flight, new Dart(run, big, volley)));
        }
        run.remember(this, new Darts(list, volley));
    }

    @Override
    public void canceled(SkillRun run) {
        if (run.recall(this) instanceof Darts darts) {
            darts.list.forEach(Entity::discard);
        }
    }

    @Override
    public void run(SkillRun run, int index) {
        if (!(run.recall(this) instanceof Darts darts)) {
            return;
        }
        darts.volley.damage = amount.value(run.caster()) * run.power();
        LivingEntity caster = run.caster().entity();
        Vec3 eye = run.caster().eyePosition();
        Vec3 look = run.caster().lookDirection();
        List<LivingEntity> targets = targets(run, eye, look);
        Vec3 end = eye.add(look.scale(range));
        HitResult wall = run.level().clip(new ClipContext(eye, end, ClipContext.Block.COLLIDER, ClipContext.Fluid.NONE, caster));
        Vec3 goal = wall.getType() == HitResult.Type.MISS ? end : wall.getLocation();
        for (int turn = 0; turn < darts.list.size(); turn++) {
            darts.list.get(turn).arm(turn * gap, targets.isEmpty() ? null : targets.get(turn % targets.size()), goal);
        }
    }

    /** Os mobs à vista dentro do cone, do mais perto da mira para o mais longe. */
    private List<LivingEntity> targets(SkillRun run, Vec3 eye, Vec3 look) {
        LivingEntity caster = run.caster().entity();
        double least = Math.cos(Math.toRadians(cone));
        List<LivingEntity> out = run.level().getEntitiesOfClass(LivingEntity.class, caster.getBoundingBox().inflate(range + 1),
                e -> e != caster && AffectRule.canAffect(run.caster(), e, AffectKind.DAMAGE)
                        && e.position().subtract(caster.position()).horizontalDistance() - e.getBbWidth() / 2 <= range
                        && towards(eye, look, e) >= least && LeyLine.sees(caster, eye, e));
        out.sort(Comparator.comparingDouble(e -> -towards(eye, look, e)));
        return out;
    }

    /** Cosseno do ângulo entre a mira e o meio do corpo. */
    private static double towards(Vec3 eye, Vec3 look, LivingEntity mob) {
        Vec3 to = mob.getBoundingBox().getCenter().subtract(eye);
        return to.lengthSqr() < 1.0E-6 ? 1 : Mth.clamp(to.normalize().dot(look), -1.0, 1.0);
    }

    /** O que uma seta faz no servidor. */
    private final class Dart implements SwarmDart.Mind {
        private final SkillRun run;
        private final boolean big;
        private final Volley volley;

        Dart(SkillRun run, boolean big, Volley volley) {
            this.run = run;
            this.big = big;
            this.volley = volley;
        }

        @Override
        public void left(SwarmDart dart) {
            goFx.ifPresent(id -> play(dart, id, dart.position(), dart.heading()));
        }

        @Override
        @Nullable
        public LivingEntity next(SwarmDart dart) {
            if (!retarget) {
                return null;
            }
            Vec3 from = dart.position();
            return run.level().getEntitiesOfClass(LivingEntity.class, dart.getBoundingBox().inflate(range),
                    e -> e != run.caster().entity() && AffectRule.canAffect(run.caster(), e, AffectKind.DAMAGE)
                            && run.level().clip(new ClipContext(from, e.getBoundingBox().getCenter(), ClipContext.Block.COLLIDER,
                            ClipContext.Fluid.NONE, dart)).getType() == HitResult.Type.MISS)
                    .stream().min(Comparator.comparingDouble(e -> e.distanceToSqr(from))).orElse(null);
        }

        @Override
        public void hit(SwarmDart dart, @Nullable LivingEntity target, Vec3 at) {
            Optional<ResourceLocation> id = big ? master.get().hitFx().or(() -> hitFx) : hitFx;
            id.ifPresent(f -> play(dart, f, at, dart.heading().scale(-1)));
            LivingEntity caster = run.caster().entity();
            String before = com.oldstories.lab.LabTap.enter(run.skillId());
            SkillStrike.Combo role = --volley.flying <= 0 ? combo : new SkillStrike.Combo(0, combo.finisher());
            if (target != null && AffectRule.canAffect(run.caster(), target, AffectKind.DAMAGE)
                    && Openings.spellHit(caster, target, SpellDamage.by(run.level(), damageType, dart, caster),
                    volley.damage * (big ? master.get().power() : 1F), role, count * gap + SPREAD_TICKS)) {
                Elements.onHit(caster, target, element, 0);
            }
            com.oldstories.lab.LabTap.leave(before);
        }

        private void play(SwarmDart dart, ResourceLocation id, Vec3 at, Vec3 facing) {
            FxNet.play(run.level(), id, at, facing, 0F, null, run.caster().entity(), List.of());
        }
    }
}
