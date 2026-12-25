package com.oldstories.spell;

import java.util.ArrayList;
import java.util.HashSet;
import java.util.List;
import java.util.Optional;
import java.util.Set;

import javax.annotation.Nullable;

import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import com.oldstories.combat.melee.BossStun;
import com.oldstories.fx.FxNet;
import com.oldstories.magic.Elements;
import com.oldstories.registry.ModEffects;
import com.oldstories.skill.Element;
import com.oldstories.skill.SkillManager;

import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.level.ClipContext;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.neoforge.event.entity.player.PlayerEvent;
import net.neoforged.neoforge.event.server.ServerStoppingEvent;
import net.neoforged.neoforge.event.tick.ServerTickEvent;

/**
 * O projétil que prende (campo {@code capture} do evento {@code projectile}, a Bolha d'Água): o primeiro alvo fica No ar
 * ({@link Airborne}) dentro do efeito {@code fx} e, no fim, tudo estoura em volta dele. Sem ninguém para prender (parede, fim do
 * alcance), ou se o alvo recusa (chefe), estoura onde bateu.
 * <pre>
 * "capture": {
 *   "ticks": 20, "level": 0,          quanto prende desde o contato (o porte e os retornos decrescentes encurtam) e o nível do No ar
 *   "rise_delay": 0, "rise_ticks": 0, ticks no chão antes de subir (o "fx" ainda fecha) e em quantos sobe (0: spell_rules)
 *   "fx": "oldstories:x_hold",        preso ao alvo, do tamanho dele (raio = meia diagonal + "margin"); a frente do efeito aponta
 *                                     do contato para o meio do corpo: o que está em -x nasce do lado de onde o projétil veio
 *   "fx_tremble": "oldstories:x_tremble", "tremble_ticks": 10,   por cima do "fx", no último trecho
 *   "margin": 0.35,
 *   "burst": { "radius": 2, "height": 3, "amount": { "power": 40 }, "element": "water", "damage_type": "oldstories:spell",
 *              "wet_ticks": 160, "fx": "oldstories:x_burst" },
 *   "refused_status": { "id": "minecraft:slowness", "ticks": 20, "amplifier": 1 },     em quem recusou, com o estouro
 *   "recast": false,                  usar a skill de novo com alguém preso estoura na hora, de graça e sem mexer na recarga
 *   "extra": 0, "extra_range": 3      quantos mais prende, os mais perto do primeiro
 * }
 * </pre>
 * Estoura também quando o No ar acaba antes (terra o consome no Esmagar) ou o alvo morre. O alvo que descarrega e o conjurador
 * que sai do mundo soltam tudo, sem dano. Com vários presos, cada mob leva o estouro uma vez só.
 */
public final class Captures {
    private Captures() {}

    public record Burst(float radius, float height, Amount amount, Element element, ResourceLocation damageType, int wetTicks,
                        Optional<ResourceLocation> fx) {
        static final Codec<Burst> CODEC = RecordCodecBuilder.create(i -> i.group(
                Codec.floatRange(0.1F, 32F).fieldOf("radius").forGetter(Burst::radius),
                Codec.floatRange(0.5F, 32F).optionalFieldOf("height", 3F).forGetter(Burst::height),
                Amount.CODEC.optionalFieldOf("amount", Amount.fixed(0F)).forGetter(Burst::amount),
                Element.CODEC.optionalFieldOf("element", Element.ARCANE).forGetter(Burst::element),
                ResourceLocation.CODEC.optionalFieldOf("damage_type", SpellDamage.SPELL).forGetter(Burst::damageType),
                Codec.intRange(0, 72_000).optionalFieldOf("wet_ticks", 0).forGetter(Burst::wetTicks),
                ResourceLocation.CODEC.optionalFieldOf("fx").forGetter(Burst::fx)
        ).apply(i, Burst::new));
    }

    /** A subida de quem foi preso: espera {@code delay} ticks no chão e leva {@code ticks} até o alto (0: o das regras). */
    public record Rise(int delay, int ticks) {
        static final com.mojang.serialization.MapCodec<Rise> CODEC = RecordCodecBuilder.mapCodec(i -> i.group(
                Codec.intRange(0, 100).optionalFieldOf("rise_delay", 0).forGetter(Rise::delay),
                Codec.intRange(0, 100).optionalFieldOf("rise_ticks", 0).forGetter(Rise::ticks)
        ).apply(i, Rise::new));
    }

    public record Spec(int ticks, int level, Rise rise, Optional<ResourceLocation> fx, Optional<ResourceLocation> fxTremble,
                       int trembleTicks, float margin, Burst burst, Optional<SpellActions.Status> refusedStatus,
                       boolean recast, int extra, float extraRange) {
        public static final Codec<Spec> CODEC = RecordCodecBuilder.create(i -> i.group(
                Codec.intRange(1, 1200).fieldOf("ticks").forGetter(Spec::ticks),
                Codec.intRange(0, 16).optionalFieldOf("level", 0).forGetter(Spec::level),
                Rise.CODEC.forGetter(Spec::rise),
                ResourceLocation.CODEC.optionalFieldOf("fx").forGetter(Spec::fx),
                ResourceLocation.CODEC.optionalFieldOf("fx_tremble").forGetter(Spec::fxTremble),
                Codec.intRange(0, 200).optionalFieldOf("tremble_ticks", 10).forGetter(Spec::trembleTicks),
                Codec.floatRange(0F, 4F).optionalFieldOf("margin", 0.35F).forGetter(Spec::margin),
                Burst.CODEC.fieldOf("burst").forGetter(Spec::burst),
                SpellActions.Status.CODEC.optionalFieldOf("refused_status").forGetter(Spec::refusedStatus),
                Codec.BOOL.optionalFieldOf("recast", false).forGetter(Spec::recast),
                Codec.intRange(0, 8).optionalFieldOf("extra", 0).forGetter(Spec::extra),
                Codec.floatRange(0F, 16F).optionalFieldOf("extra_range", 3F).forGetter(Spec::extraRange)
        ).apply(i, Spec::new));
    }

    private static final class Held {
        final SkillRun run;
        final Spec spec;
        final ServerLevel level;
        final LivingEntity target;
        /** Quem o estouro desta conjuração já feriu (de todos os presos por ela). */
        final Set<Integer> struck;
        final List<ResourceLocation> playing = new ArrayList<>();
        boolean trembling;

        Held(SkillRun run, Spec spec, LivingEntity target, Set<Integer> struck) {
            this.run = run;
            this.spec = spec;
            this.level = run.level();
            this.target = target;
            this.struck = struck;
        }
    }

    private static final List<Held> HELD = new ArrayList<>();

    /** O que o projétil desta skill faz ao bater: prende ou estoura. */
    static com.oldstories.entity.SpellProjectile.Catcher catcher(SkillRun run, Spec spec) {
        return (target, at) -> {
            Set<Integer> struck = new HashSet<>();
            if (target == null || !hold(run, spec, target, struck, at)) {
                burst(run, spec, target == null ? ground(run.level(), at, run.caster().entity()) : ground(target), struck);
                if (target != null && target.isAlive()) {
                    spec.refusedStatus().ifPresent(status -> status.apply(run, target));
                }
                return;
            }
            for (int i = 0; i < spec.extra(); i++) {
                LivingEntity next = nearest(run, spec, target);
                if (next == null || !hold(run, spec, next, struck, target.position())) {
                    break;
                }
            }
        };
    }

    /** {@code from}: de onde a prisão chega (o contato do projétil; nos {@code extra}, o primeiro preso). */
    private static boolean hold(SkillRun run, Spec spec, LivingEntity target, Set<Integer> struck, Vec3 from) {
        if (!target.isAlive() || BossStun.unmovable(target) || !AffectRule.canAffect(run.caster(), target, AffectKind.HARMFUL_STATUS)) {
            return false;
        }
        //  engolir e subir não encurtam: o porte e os retornos cortam só o tempo boiando
        Airborne.apply(target, spec.ticks(), spec.level(), spec.rise().delay() + spec.rise().ticks(), run.caster().entity());
        if (!Airborne.is(target)) {
            return false;                                         // recusou: Iai, enterrado, trocando de fase
        }
        Airborne.holdUp(target, spec.rise().delay(), spec.rise().ticks());
        HELD.removeIf(old -> {                                    // já estava preso por outra: a de agora vale
            if (old.target == target) {
                stopFx(old);
                return true;
            }
            return false;
        });
        Held held = new Held(run, spec, target, struck);
        HELD.add(held);
        Vec3 toward = target.position().subtract(from).multiply(1, 0, 1);
        spec.fx().ifPresent(fx -> play(held, fx, toward.lengthSqr() < 1.0E-4 ? run.forward() : toward.normalize()));
        markRecast(run);
        return true;
    }

    @Nullable
    private static LivingEntity nearest(SkillRun run, Spec spec, LivingEntity first) {
        LivingEntity best = null;
        double bestDist = spec.extraRange() * spec.extraRange();
        for (LivingEntity e : run.level().getEntitiesOfClass(LivingEntity.class, first.getBoundingBox().inflate(spec.extraRange()),
                e -> e.isAlive() && !Airborne.refuses(e) && AffectRule.canAffect(run.caster(), e, AffectKind.DAMAGE))) {
            double d = e.distanceToSqr(first);
            if (d <= bestDist && HELD.stream().noneMatch(h -> h.target == e)) {
                bestDist = d;
                best = e;
            }
        }
        return best;
    }

    private static void play(Held held, ResourceLocation fx, Vec3 forward) {
        LivingEntity t = held.target;
        //  meia diagonal da caixa: corpo largo e baixo (sapo, ermitão) não deixa as pontas de fora
        float radius = (float) Math.hypot(t.getBbWidth(), t.getBbHeight()) * 0.5F + held.spec.margin();
        FxNet.play(held.level, fx, t.position(), forward, radius, t, held.run.caster().entity(), List.of());
        held.playing.add(fx);
    }

    private static void stopFx(Held held) {
        if (!held.target.isRemoved()) {
            held.playing.forEach(fx -> FxNet.release(held.target, fx, true));
        }
        held.playing.clear();
    }

    /** O chão embaixo de quem boia (a coroa do estouro nasce nele); longe do chão, os pés. */
    public static Vec3 ground(LivingEntity target) {
        return ground(target.level(), target.position(), target);
    }

    private static Vec3 ground(net.minecraft.world.level.Level level, Vec3 at, LivingEntity viewer) {
        BlockHitResult hit = level.clip(new ClipContext(at.add(0, 0.2, 0), at.add(0, -2.5, 0),
                ClipContext.Block.COLLIDER, ClipContext.Fluid.NONE, viewer));
        return hit.getType() == HitResult.Type.MISS ? at : hit.getLocation();
    }

    private static void burst(SkillRun run, Spec spec, Vec3 at, Set<Integer> struck) {
        Burst burst = spec.burst();
        LivingEntity caster = run.caster().entity();
        burst.fx().ifPresent(fx -> FxNet.play(run.level(), fx, at, run.forward(), burst.radius(), null, caster, List.of()));
        float damage = burst.amount().value(run.caster()) * run.power();
        float r = burst.radius();
        AABB box = new AABB(at.x - r, at.y - 1.5, at.z - r, at.x + r, at.y + burst.height(), at.z + r);
        for (LivingEntity e : run.level().getEntitiesOfClass(LivingEntity.class, box, LivingEntity::isAlive)) {
            double reach = r + e.getBbWidth() * 0.5;
            double dx = e.getX() - at.x;
            double dz = e.getZ() - at.z;
            if (dx * dx + dz * dz > reach * reach || !AffectRule.canAffect(run.caster(), e, AffectKind.DAMAGE)
                    || !struck.add(e.getId())) {
                continue;
            }
            String before = com.oldstories.lab.LabTap.enter(run.skillId());
            if (damage <= 0F || e.hurt(SpellDamage.at(run.level(), burst.damageType(), caster, at), damage)) {
                Elements.onHit(caster, e, burst.element(), burst.wetTicks());
            }
            com.oldstories.lab.LabTap.leave(before);
        }
    }

    // --- Usar de novo ---

    /** Alguém preso por esta skill deste jogador, com {@code recast}: estoura tudo agora. Falso se não há. */
    public static boolean recast(ServerPlayer player, ResourceLocation skill) {
        List<Held> mine = HELD.stream().filter(h -> h.spec.recast() && of(h, player, skill)).toList();
        HELD.removeAll(mine);
        mine.forEach(Captures::finish);
        return !mine.isEmpty();
    }

    /** A barra mostra a skill pronta: usar de novo estoura. */
    public static boolean canRecast(ServerPlayer player, ResourceLocation skill) {
        return HELD.stream().anyMatch(h -> h.spec.recast() && of(h, player, skill));
    }

    private static boolean of(Held held, ServerPlayer player, ResourceLocation skill) {
        return held.run.caster().entity() == player && held.run.skillId().equals(skill);
    }

    private static void markRecast(SkillRun run) {
        if (run.caster().entity() instanceof ServerPlayer player) {
            SkillManager.setRecast(player, run.skillId(), canRecast(player, run.skillId()));
        }
    }

    // --- Fim ---

    private static void finish(Held held) {
        stopFx(held);
        Vec3 at = ground(held.target);
        held.target.removeEffect(ModEffects.AIRBORNE);
        burst(held.run, held.spec, at, held.struck);
        markRecast(held.run);
    }

    private static void letGo(Held held) {
        stopFx(held);
        if (!held.target.isRemoved()) {
            held.target.removeEffect(ModEffects.AIRBORNE);
        }
        markRecast(held.run);
    }

    @SubscribeEvent
    public static void onServerTick(ServerTickEvent.Post event) {
        for (Held held : new ArrayList<>(HELD)) {
            if (!HELD.contains(held)) {
                continue;                                         // o estouro de outro já o tirou
            }
            LivingEntity caster = held.run.caster().entity();
            boolean dead = held.target.isDeadOrDying();
            if (held.target.isRemoved() && !dead || caster.isRemoved() && !caster.isDeadOrDying()
                    || caster.level() != held.level || held.target.level() != held.level) {
                HELD.remove(held);
                letGo(held);
                continue;
            }
            MobEffectInstance air = held.target.getEffect(ModEffects.AIRBORNE);
            if (dead || air == null) {
                HELD.remove(held);
                finish(held);
            } else if (!held.trembling && held.spec.fxTremble().isPresent() && air.getDuration() <= held.spec.trembleTicks()) {
                held.trembling = true;
                play(held, held.spec.fxTremble().get(), held.run.forward());
            }
        }
    }

    @SubscribeEvent
    public static void onLogout(PlayerEvent.PlayerLoggedOutEvent event) {
        List<Held> mine = HELD.stream().filter(h -> h.run.caster().entity() == event.getEntity()).toList();
        HELD.removeAll(mine);
        mine.forEach(Captures::letGo);
    }

    @SubscribeEvent
    public static void onServerStopping(ServerStoppingEvent event) {
        HELD.clear();
    }
}
