package com.oldstories.combat.melee;

import java.util.ArrayList;
import java.util.Comparator;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.Set;
import java.util.UUID;
import java.util.concurrent.ConcurrentHashMap;

import com.oldstories.fx.FxNet;
import com.oldstories.network.DashPayload;
import com.oldstories.network.DashStopPayload;
import com.oldstories.network.SkillAnimPayload;
import com.oldstories.skill.SkillManager;

import net.minecraft.core.Direction;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.ClipContext;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.neoforge.event.entity.player.PlayerEvent;
import net.neoforged.neoforge.event.tick.PlayerTickEvent;
import net.neoforged.neoforge.network.PacketDistributor;

/**
 * A corrida das skills no servidor ({@link DashSpec}): manda o corpo começar ({@link DashPayload}), acompanha, acerta
 * quem está no caminho e, quando o corpo avisa que parou, dá o golpe. O golpe sai de onde o servidor vê o jogador.
 */
public final class DashServer {
    private DashServer() {}

    /** Ticks além do previsto à espera do aviso de chegada; depois, a corrida acaba sem golpe. */
    private static final int GRACE = 40;
    /** O servidor solta as ações antes do fim da recuperação: o clique do cliente chega pela rede. */
    private static final int SLACK = 2;
    /** O chão mirado mais perto que isto ainda dá uma corrida deste tamanho. */
    private static final float MIN_DISTANCE = 1F;

    private static final class Entry {
        final DashSpec spec;
        final ResourceLocation familyId;
        final WeaponFamily family;
        final Vec3 dir;
        final int timeout;
        /** Quem já levou o golpe desta corrida. */
        final Set<Integer> struck = new HashSet<>();
        Vec3 last;
        int ticks;
        /** O corpo avisou que parou, e em quem. */
        boolean arrived;
        int target = -1;
        /** Ticks desde a parada (-1 = correndo). */
        int after = -1;
        boolean wore;
        /** Quem o corpo leva, ou null. */
        final DashCarry carry;
        /** Ticks travado a mais depois do golpe (a prensa). */
        int freeze;

        Entry(DashSpec spec, ResourceLocation familyId, WeaponFamily family, Vec3 dir, float distance, Vec3 pos) {
            this.spec = spec;
            this.familyId = familyId;
            this.family = family;
            this.dir = dir;
            this.last = pos;
            this.timeout = spec.delay() + Mth.ceil((distance + spec.behind() + 4F) / spec.speed()) + GRACE;
            this.carry = spec.carry().map(c -> new DashCarry(c, dir, pos)).orElse(null);
        }

        int recover() {
            return freeze + spec.recover();
        }
    }

    private static final Map<UUID, Entry> ENTRIES = new ConcurrentHashMap<>();

    // --- Começo e chegada ---

    public static void start(ServerPlayer player, DashSpec spec, Vec3 forward) {
        ResourceLocation familyId = WeaponFamilies.current(player);
        WeaponFamily family = WeaponFamilies.get(familyId);
        if (family == null || player.isPassenger()) {
            return;
        }
        Entry old = ENTRIES.get(player.getUUID());
        if (old != null) {
            end(player, old, true);
        }
        float distance = spec.carry().isPresent() ? spec.distance() : aimedDistance(player, spec.distance());
        ENTRIES.put(player.getUUID(), new Entry(spec, familyId, family, forward, distance, player.position()));
        DashMotion.stepUp(player, true);
        PacketDistributor.sendToPlayer(player, DashPayload.of(spec, distance, forward));
        others(player, new SkillAnimPayload(player.getId(), Optional.of(spec.runAnim()), 0, 0F, 0F));
    }

    /** Mirando o chão mais perto que a distância, a corrida acaba ali. */
    private static float aimedDistance(ServerPlayer player, float distance) {
        Vec3 eye = player.getEyePosition();
        BlockHitResult hit = player.level().clip(new ClipContext(eye,
                eye.add(player.getLookAngle().scale(distance + 3.0)), ClipContext.Block.COLLIDER,
                ClipContext.Fluid.NONE, player));
        if (hit.getType() != HitResult.Type.BLOCK || hit.getDirection() != Direction.UP) {
            return distance;
        }
        double aimed = hit.getLocation().subtract(player.position()).horizontalDistance();
        return (float) Mth.clamp(aimed, Math.min(MIN_DISTANCE, distance), distance);
    }

    /** O corpo parou, em {@code target} ou em nada (-1). O golpe sai no tick do jogador. */
    public static void arrived(ServerPlayer player, int target) {
        Entry e = ENTRIES.get(player.getUUID());
        if (e != null && e.after < 0) {
            e.arrived = true;
            e.target = target;
        }
    }

    // --- O tick ---

    @SubscribeEvent
    public static void onPlayerTick(PlayerTickEvent.Post event) {
        if (!(event.getEntity() instanceof ServerPlayer player)) {
            return;
        }
        Entry e = ENTRIES.get(player.getUUID());
        if (e == null) {
            return;
        }
        if (!player.isAlive() || player.isSpectator() || player.isPassenger() || WeaponEffects.isStunned(player)) {
            end(player, e, true);
            return;
        }
        if (e.after < 0) {
            run(player, e);
            return;
        }
        e.after++;
        if (e.after == e.spec.strikeDelay() - 1) {
            bladeTrail(player, e);
        }
        if (e.after == e.spec.strikeDelay()) {
            strike(player, e);
        }
        ResourceLocation then = e.after == e.spec.strikeDelay() + e.freeze
                ? e.spec.carry().flatMap(DashCarry.Spec::then).orElse(null) : null;
        if (then != null && SkillManager.knows(player, then)) {
            end(player, e, false);                             // solta o corpo para a skill que emenda
            SkillManager.castFree(player, then);
            return;
        }
        if (e.after >= e.spec.strikeDelay() + e.recover()) {
            end(player, e, false);
        }
    }

    private static void run(ServerPlayer player, Entry e) {
        DashMotion.muteSteps(player);
        e.ticks++;
        if (e.carry != null && e.ticks <= Math.max(1, e.spec.delay())) {
            e.carry.windup(player, e.ticks);
        }
        if (e.ticks == Math.max(1, e.spec.delay())) {
            if (e.carry != null) {
                e.carry.drag(player, e.family, e.timeout);
            }
            e.spec.fxRun().ifPresent(fx -> FxNet.play(player.serverLevel(), fx, player.position(), e.dir, 0F, player,
                    player, List.of()));
            if (e.spec.trail().equals("sound")) {
                playTrail(player, e);
            }
        }
        Vec3 now = player.position();
        if (e.spec.passWidth() > 0F) {
            hit(player, e, onPath(player, e, e.last, now));
        }
        e.last = now;
        if (e.carry != null && e.ticks > e.spec.delay()) {
            DashCarry.Outcome out = e.carry.tick(player, (strike, target) -> {
                if (MeleeStrike.skillHit(player, e.familyId, e.family, strike, List.of(target), new HashSet<>(), !e.wore)) {
                    e.wore = true;
                }
            });
            if (out.stop()) {
                carryStopped(player, e, out, now);
                return;
            }
        }
        if (e.arrived && e.ticks >= e.spec.delay()) {
            arrive(player, e, now);
        } else if (e.ticks > e.timeout) {
            end(player, e, true);
        }
    }

    /** A corrida que leva mobs parou por eles: a parede, ou um grande demais. O corpo do cliente não sabe: avisa. */
    private static void carryStopped(ServerPlayer player, Entry e, DashCarry.Outcome out, Vec3 at) {
        e.arrived = true;
        e.target = out.target();
        DashCarry.Press press = out.pressed().isEmpty() ? null : e.spec.carry().flatMap(DashCarry.Spec::press).orElse(null);
        Optional<SkillAnim> anim = Optional.empty();
        if (press != null) {
            e.freeze = press.freeze();
            anim = press.anim();
            e.carry.pressFx(player, out.pressed());
            if (MeleeStrike.skillHit(player, e.familyId, e.family, press.strike(), out.pressed(), e.struck, !e.wore)) {
                e.wore = true;
            }
        }
        PacketDistributor.sendToPlayer(player, new DashStopPayload(e.freeze, anim));
        arrive(player, e, at, press == null, anim.orElse(e.spec.strikeAnim()));
    }

    private static void arrive(ServerPlayer player, Entry e, Vec3 at) {
        arrive(player, e, at, true, e.spec.strikeAnim());
    }

    private static void arrive(ServerPlayer player, Entry e, Vec3 at, boolean stopFx, SkillAnim anim) {
        e.after = 0;
        DashMotion.stepUp(player, false);
        if (e.carry != null) {
            e.carry.release(player);
            e.carry.close(player, 1);
        }
        e.spec.fxRun().ifPresent(fx -> FxNet.release(player, fx, false));
        e.spec.fxStop().filter(fx -> stopFx).ifPresent(fx -> FxNet.play(player.serverLevel(), fx, at, e.dir, 0F, null, player, List.of()));
        WeaponFamily.Shape shape = e.spec.strike().shape();
        others(player, new SkillAnimPayload(player.getId(), Optional.of(anim), e.spec.strikeDelay(),
                e.spec.trail().equals("blade") ? shape.reach() : 0F, shape.angle()));
        if (e.spec.strikeDelay() == 1) {
            bladeTrail(player, e);
        }
    }

    /** Quem o corpo cruzou neste tick, na largura do golpe, do mais perto para o mais longe. */
    private static List<LivingEntity> onPath(ServerPlayer player, Entry e, Vec3 from, Vec3 to) {
        List<LivingEntity> out = new ArrayList<>();
        double step = to.subtract(from).dot(e.dir);
        if (step <= 1.0E-3) {
            return out;
        }
        double front = player.getBbWidth() / 2.0 + 0.1;
        double reach = e.spec.passWidth() / 2.0;
        AABB box = player.getBoundingBox().minmax(player.getBoundingBox().move(from.subtract(to)))
                .inflate(reach + 2.0, 0.5, reach + 2.0);
        for (LivingEntity t : player.level().getEntitiesOfClass(LivingEntity.class, box,
                t -> !e.struck.contains(t.getId()) && MeleeStrike.isTarget(player, t))) {
            Vec3 d = t.position().subtract(from);
            double along = d.dot(e.dir);
            double side = Math.abs(d.x * e.dir.z - d.z * e.dir.x);
            double half = t.getBbWidth() / 2.0;
            if (along >= -half && along <= step + half + front && side <= half + reach && player.hasLineOfSight(t)) {
                out.add(t);
            }
        }
        out.sort(Comparator.comparingDouble(t -> t.position().subtract(from).dot(e.dir)));
        return out;
    }

    private static void strike(ServerPlayer player, Entry e) {
        if (e.spec.stop().equals("behind") && !e.struck.isEmpty()) {
            return;                                            // o golpe foi na passagem
        }
        SkillStrike last = e.spec.strike();
        if (last.power() <= 0F && last.heavy().isEmpty()) {
            return;                                            // a corrida é o golpe (o Avanço de Muralha)
        }
        Vec3 aim = e.dir;
        if (player.level().getEntity(e.target) instanceof LivingEntity t && MeleeStrike.isTarget(player, t)) {
            Vec3 to = t.position().subtract(player.position()).multiply(1, 0, 1);
            double near = e.spec.strike().shape().reach() + t.getBbWidth() / 2.0 + 1.0;
            if (to.lengthSqr() > 1.0E-4 && to.lengthSqr() <= near * near) {
                aim = to.normalize();
            }
        }
        float yaw = (float) (Mth.atan2(-aim.x, aim.z) * Mth.RAD_TO_DEG);
        List<LivingEntity> targets = MeleeStrike.findTargets(player, e.spec.strike().shape(), yaw, 0F, e.struck);
        hit(player, e, targets);
        if (e.carry != null) {
            e.carry.close(player, 2);
            e.carry.struck(player, targets);
        }
    }

    private static void hit(ServerPlayer player, Entry e, List<LivingEntity> targets) {
        if (MeleeStrike.skillHit(player, e.familyId, e.family, e.spec.strike(), targets, e.struck, !e.wore)) {
            e.wore = true;
        }
    }

    private static void bladeTrail(ServerPlayer player, Entry e) {
        if (e.spec.trail().equals("blade")) {
            playTrail(player, e);
        }
    }

    /** O rastro da arma para os outros; o próprio jogador toca o dele no cliente. */
    private static void playTrail(ServerPlayer player, Entry e) {
        WeaponFamily.Shape shape = e.spec.strike().shape();
        e.family.trail().ifPresent(trail -> FxNet.playOnBoneToOthers(player.serverLevel(), trail.fx(), player,
                MeleeTrails.MAIN_HAND, MeleeTrails.tip(e.family, MeleeTrails.skillMove(e.family, e.spec.strikeDelay(),
                        shape.reach(), shape.angle())), e.dir, 0F));
    }

    // --- Fim ---

    private static void end(ServerPlayer player, Entry e, boolean canceled) {
        ENTRIES.remove(player.getUUID(), e);
        DashMotion.stepUp(player, false);
        if (e.carry != null) {
            e.carry.release(player);
        }
        if (canceled) {
            if (e.after < 0) {
                e.spec.fxRun().ifPresent(fx -> FxNet.release(player, fx, false));
            }
            others(player, SkillAnimPayload.stop(player.getId()));
        }
    }

    private static void others(ServerPlayer player, SkillAnimPayload payload) {
        PacketDistributor.sendToPlayersTrackingEntity(player, payload);
    }

    // --- O que os outros sistemas perguntam ---

    /** Correndo, golpeando ou recuperando: nem golpe comum nem outra skill. */
    public static boolean locked(Player player) {
        Entry e = ENTRIES.get(player.getUUID());
        return e != null && e.after < e.spec.strikeDelay() + Math.max(0, e.recover() - SLACK);
    }

    /** O corpo segura outra skill: tudo, menos o fim da recuperação (docs/BALANCO_COMBATE.md 8). */
    static boolean blocksSkill(Player player) {
        Entry e = ENTRIES.get(player.getUUID());
        return e != null && locked(player) && e.after < e.spec.strikeDelay() + e.freeze + MeleeRules.get().cancel().skillFrom();
    }

    /** Outra skill cortou a recuperação: a animação dela troca a daqui, sem aviso de parar. */
    static void yield(ServerPlayer player) {
        Entry e = ENTRIES.get(player.getUUID());
        if (e != null) {
            end(player, e, false);
        }
    }

    /** O bloqueio frontal de graça está ligado (Avanço de Muralha: do começo até o golpe do fim). */
    static boolean guarding(Player player) {
        Entry e = ENTRIES.get(player.getUUID());
        return e != null && e.spec.needsShield() && e.after <= e.spec.strikeDelay() + e.freeze;
    }

    /** Para onde o escudo da corrida está virado. */
    static float guardYaw(Player player) {
        Entry e = ENTRIES.get(player.getUUID());
        return e == null ? player.getYHeadRot() : (float) (Mth.atan2(-e.dir.x, e.dir.z) * Mth.RAD_TO_DEG);
    }

    /** A esquiva corta a recuperação, nunca a corrida nem o golpe. */
    public static boolean canDodge(Player player) {
        Entry e = ENTRIES.get(player.getUUID());
        return e == null || e.after >= e.spec.strikeDelay() + e.freeze;
    }

    /** A esquiva saiu (ou o laboratório recomeçou): acaba tudo. */
    public static void cancel(ServerPlayer player) {
        Entry e = ENTRIES.get(player.getUUID());
        if (e != null) {
            end(player, e, true);
        }
    }

    private static void forget(Player player) {
        Entry e = ENTRIES.remove(player.getUUID());
        if (e != null && e.carry != null) {
            e.carry.release(null);
        }
    }

    @SubscribeEvent
    public static void onLogout(PlayerEvent.PlayerLoggedOutEvent event) {
        forget(event.getEntity());
    }

    @SubscribeEvent
    public static void onRespawn(PlayerEvent.PlayerRespawnEvent event) {
        forget(event.getEntity());
    }

    @SubscribeEvent
    public static void onChangeDimension(PlayerEvent.PlayerChangedDimensionEvent event) {
        if (event.getEntity() instanceof ServerPlayer player) {
            cancel(player);
        }
    }
}
