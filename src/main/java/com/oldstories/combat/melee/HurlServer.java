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

import javax.annotation.Nullable;

import com.oldstories.entity.GeoRpgMob;
import com.oldstories.entity.RpgMob;
import com.oldstories.fx.FxNet;
import com.oldstories.network.GripPayload;
import com.oldstories.network.SkillAnimPayload;
import com.oldstories.network.WindupPayload;

import net.minecraft.core.Direction;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.MoverType;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.ClipContext;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.neoforge.event.entity.living.LivingIncomingDamageEvent;
import net.neoforged.neoforge.event.entity.player.PlayerEvent;
import net.neoforged.neoforge.event.server.ServerStoppedEvent;
import net.neoforged.neoforge.event.tick.PlayerTickEvent;
import net.neoforged.neoforge.event.tick.ServerTickEvent;
import net.neoforged.neoforge.network.PacketDistributor;

/**
 * O Arremesso no servidor ({@link HurlSpec}). Na mão, o mob não pensa e o servidor o põe no lugar a cada tick (o cliente faz
 * a mesma conta para não depender da rede: {@link GripPayload}); no voo, anda com a colisão do jogo. Ele só é posto onde
 * cabe: nunca é solto dentro da parede. Quem segura e morre, sai, muda de dimensão ou é atordoado larga ali mesmo.
 */
public final class HurlServer {
    private HurlServer() {}

    private static final int SLACK = 2;
    /** Abertura do agarrão (graus). */
    private static final WeaponFamily.Shape FRONT = new WeaponFamily.Shape("arc", 90F, 3.5F, 0F, 0F, 0F);
    /** Folga do alcance entre começar e a mão fechar: o mob andou. */
    private static final double GRAB_SLACK = 1.5;
    /** Voo que não acha chão (abismo): solta depois disto. */
    private static final int MAX_FLIGHT = 80;
    private static final double GRAVITY = 0.08;

    private static final class Entry {
        final HurlSpec spec;
        final ResourceLocation familyId;
        final WeaponFamily family;
        final LivingEntity target;
        final boolean shoulder;
        int ticks;
        /** Já está na mão; {@code start} = onde ele estava quando ela fechou. */
        boolean holding;
        Vec3 start = Vec3.ZERO;
        /** O último lugar em que o corpo dele coube. */
        Vec3 free;

        Entry(HurlSpec spec, ResourceLocation familyId, WeaponFamily family, LivingEntity target, boolean shoulder) {
            this.spec = spec;
            this.familyId = familyId;
            this.family = family;
            this.target = target;
            this.shoulder = shoulder;
            this.free = target.position();
        }

        int end() {
            return shoulder ? spec.shoulder().at() + spec.shoulder().recover() : spec.release() + spec.recover();
        }
    }

    /** Um mob no ar. */
    private static final class Flight {
        final ServerPlayer owner;
        final Entry entry;
        final LivingEntity mob;
        final Vec3 from;
        final Vec3 to;
        final Vec3 dir;
        final int length;
        int ticks;
        /** Já bateu em alguém ou na parede: só cai. */
        boolean falling;
        double fall;

        Flight(ServerPlayer owner, Entry entry, Vec3 to) {
            this.owner = owner;
            this.entry = entry;
            this.mob = entry.target;
            this.from = mob.position();
            this.to = to;
            Vec3 flat = to.subtract(from).multiply(1, 0, 1);
            this.dir = flat.lengthSqr() < 1.0E-4 ? Vec3.directionFromRotation(0F, owner.getYRot()) : flat.normalize();
            this.length = HurlPath.flightTicks(flat.length(), entry.spec.speed());
        }
    }

    private static final Map<UUID, Entry> ENTRIES = new ConcurrentHashMap<>();
    private static final List<Flight> FLIGHTS = new ArrayList<>();
    /** Quem está na mão ou no ar (por id da entidade): não fere ninguém. */
    private static final Set<Integer> HELD = ConcurrentHashMap.newKeySet();

    // --- Quem dá para agarrar ---

    private static boolean grabbable(LivingEntity t, HurlSpec spec) {
        return !HELD.contains(t.getId()) && DashCarry.movable(t, spec.maxSize());
    }

    /** Grande demais para erguer: leva a ombrada. Enterrado ou em pedra, não. */
    private static boolean heavy(LivingEntity t, HurlSpec spec) {
        return (BossStun.unmovable(t) || WeaponEffects.SIZES.indexOf(WeaponEffects.sizeOf(t))
                > WeaponEffects.SIZES.indexOf(spec.maxSize()))
                && !(t instanceof GeoRpgMob geo && (geo.isDormant() || geo.getStoneFactor() > 0F));
    }

    /** O mob da frente: o mais perto que dá para agarrar ou empurrar. Null = ninguém. */
    @Nullable
    public static LivingEntity candidate(Player player, HurlSpec spec) {
        WeaponFamily.Shape front = new WeaponFamily.Shape("arc", FRONT.angle(), spec.reach(), 0F, 0F, 0F);
        for (LivingEntity t : MeleeStrike.findTargets(player, front, player.getYRot(), 0F, Set.of())) {
            if (grabbable(t, spec) || heavy(t, spec)) {
                return t;
            }
        }
        return null;
    }

    // --- Começo ---

    public static void start(ServerPlayer player, HurlSpec spec) {
        ResourceLocation familyId = WeaponFamilies.current(player);
        WeaponFamily family = WeaponFamilies.get(familyId);
        LivingEntity target = family == null || player.isPassenger() ? null : candidate(player, spec);
        if (target == null) {
            return;
        }
        cancel(player);
        boolean shoulder = !grabbable(target, spec);
        Entry e = new Entry(spec, familyId, family, target, shoulder);
        ENTRIES.put(player.getUUID(), e);
        double away = target.position().subtract(player.position()).horizontalDistance();
        double gap = shoulder ? player.getBbWidth() / 2.0 + target.getBbWidth() / 2.0 : spec.gap();
        int hit = shoulder ? spec.shoulder().at() : spec.release();
        PacketDistributor.sendToPlayersTrackingEntityAndSelf(player, new WindupPayload(player.getId(),
                shoulder ? spec.shoulder().anim() : spec.body().anim(), hit, hit, 0,
                shoulder ? spec.shoulder().recover() : spec.recover(), (float) Math.max(0.0, away - gap), Optional.empty(), 0,
                0, false, 0F, 0F, 1, 0));
    }

    // --- O tick de quem segura ---

    @SubscribeEvent
    public static void onPlayerTick(PlayerTickEvent.Post event) {
        if (!(event.getEntity() instanceof ServerPlayer player)) {
            return;
        }
        Entry e = ENTRIES.get(player.getUUID());
        if (e == null) {
            return;
        }
        if (!player.isAlive() || player.isSpectator() || player.isPassenger() || WeaponEffects.isStunned(player)
                || !e.familyId.equals(WeaponFamilies.current(player))) {
            cancel(player);
            return;
        }
        e.ticks++;
        if (e.shoulder) {
            if (e.ticks == e.spec.shoulder().at()) {
                shoulder(player, e);
            }
        } else if (e.holding && !valid(player, e.target)) {
            cancel(player);                             // morreu ou sumiu na mão
            return;
        } else if (e.ticks == e.spec.grab()) {
            if (!grab(player, e)) {
                cancel(player);
                return;
            }
        } else if (e.holding && e.ticks < e.spec.release()) {
            carry(player, e);
        } else if (e.holding && e.ticks == e.spec.release()) {
            carry(player, e);
            launch(player, e);
        }
        if (e.ticks >= e.end()) {
            ENTRIES.remove(player.getUUID(), e);
        }
    }

    private static boolean valid(ServerPlayer player, LivingEntity t) {
        return t.isAlive() && !t.isRemoved() && t.level() == player.level();
    }

    private static boolean near(ServerPlayer player, LivingEntity t, HurlSpec spec) {
        return valid(player, t) && t.position().subtract(player.position()).horizontalDistance() - t.getBbWidth() / 2.0
                <= spec.reach() + GRAB_SLACK && Math.abs(t.getY() - player.getY()) < 3.0;
    }

    private static boolean grab(ServerPlayer player, Entry e) {
        LivingEntity t = e.target;
        if (!near(player, t, e.spec) || !grabbable(t, e.spec)) {
            return false;
        }
        e.holding = true;
        e.free = t.position();
        e.start = HurlPath.local(t.position().subtract(player.position()), player.getYRot());
        hold(t, true);
        e.spec.fx().grab().ifPresent(fx -> feet(player, fx));
        PacketDistributor.sendToPlayersTrackingEntityAndSelf(player, GripPayload.hold(t.getId(), player.getId(), e.start,
                e.spec.body().hold(),
                e.spec.up() - e.spec.grab(), e.spec.distance(), e.spec.fx().aim()));
        carry(player, e);
        return true;
    }

    /** Põe o mob na mão; se ali não cabe (teto baixo), desce até caber, ou fica no último lugar em que coube. */
    private static void carry(ServerPlayer player, Entry e) {
        LivingEntity t = e.target;
        Vec3 at = HurlPath.held(player.position(), player.getYRot(), e.start, e.spec.body().hold(), e.ticks - e.spec.grab(),
                e.spec.up() - e.spec.grab(), t.getBbHeight());
        for (double down = 0.0; down <= 2.0; down += 0.25) {
            Vec3 p = at.subtract(0, down, 0);
            if (t.level().noCollision(t, t.getDimensions(t.getPose()).makeBoundingBox(p))) {
                e.free = p;
                break;
            }
        }
        t.setPos(e.free);
        still(t);
    }

    private static void still(LivingEntity t) {
        t.setDeltaMovement(Vec3.ZERO);
        t.resetFallDistance();
        t.hasImpulse = true;
    }

    private static void hold(LivingEntity t, boolean on) {
        if (on) {
            HELD.add(t.getId());
        } else {
            HELD.remove(t.getId());
        }
        if (t instanceof RpgMob mob) {
            mob.setHeld(on);
            if (on && mob instanceof GeoRpgMob geo) {
                geo.dropAttack();
            }
        }
    }

    /** Sai da mão, do ar ou do mundo: volta a ser um mob comum, parado onde está. */
    private static void let(LivingEntity t) {
        hold(t, false);
        still(t);
        PacketDistributor.sendToPlayersTrackingEntity(t, GripPayload.release(t.getId()));
    }

    private static void feet(ServerPlayer player, ResourceLocation fx) {
        FxNet.play(player.serverLevel(), fx, player.position(), Vec3.directionFromRotation(0F, player.getYRot()), 0F, null,
                player, List.of());
    }

    // --- A ombrada ---

    private static void shoulder(ServerPlayer player, Entry e) {
        LivingEntity t = e.target;
        if (!near(player, t, e.spec) || !MeleeStrike.isTarget(player, t)) {
            return;
        }
        Vec3 to = t.position().subtract(player.position()).multiply(1, 0, 1);
        Vec3 dir = to.lengthSqr() < 1.0E-4 ? Vec3.directionFromRotation(0F, player.getYRot()) : to.normalize();
        e.spec.shoulder().fx().ifPresent(fx -> FxNet.play(player.serverLevel(), fx,
                player.position().add(dir.scale(Math.max(0.3, to.length() - t.getBbWidth() / 2.0))), dir, 0F, null, player,
                List.of()));
        MeleeStrike.skillHit(player, e.familyId, e.family, e.spec.shoulder().strike(), List.of(t), new HashSet<>(), false);
    }

    // --- O voo ---

    private static void launch(ServerPlayer player, Entry e) {
        e.holding = false;
        Flight f = new Flight(player, e, HurlPath.landing(player, e.spec.distance()));
        FLIGHTS.add(f);
        e.spec.fx().release().ifPresent(fx -> feet(player, fx));
        e.spec.fx().flight().ifPresent(fx -> FxNet.play(player.serverLevel(), fx,
                f.mob.position().add(0, f.mob.getBbHeight() / 2.0, 0), f.dir, 0F, f.mob, player, List.of()));
        PacketDistributor.sendToPlayersTrackingEntityAndSelf(player, GripPayload.fly(f.mob.getId(), player.getId(),
                HurlPath.row(e.spec.body().hold(), e.spec.release() - e.spec.grab())[3], f.length));
    }

    @SubscribeEvent
    public static void onServerTick(ServerTickEvent.Post event) {
        for (Flight f : List.copyOf(FLIGHTS)) {              // o golpe da queda pode começar outro arremesso
            if (fly(f)) {
                FLIGHTS.remove(f);
                f.entry.spec.fx().flight().ifPresent(fx -> FxNet.release(f.mob, fx, false));
                let(f.mob);
            }
        }
    }

    /** Um tick no ar. Verdadeiro = acabou. */
    private static boolean fly(Flight f) {
        LivingEntity t = f.mob;
        if (!t.isAlive() || t.isRemoved() || ++f.ticks > MAX_FLIGHT) {
            return true;
        }
        boolean paid = f.owner.isAlive() && !f.owner.isRemoved() && f.owner.level() == t.level();
        Vec3 before = t.position();
        Vec3 step;
        if (f.falling) {
            f.fall += GRAVITY;
            step = f.dir.scale(0.12).add(0, -f.fall, 0);
        } else {
            step = HurlPath.flight(f.from, f.to, f.entry.spec.arc(), f.ticks, f.length).subtract(before);
        }
        if (!f.falling && paid) {
            // primeiro quem está no caminho: contra a parede ele ainda leva a pancada do corpo
            Set<Integer> skip = new HashSet<>(Set.of(t.getId()));
            List<LivingEntity> hit = t.level().getEntitiesOfClass(LivingEntity.class,
                    t.getBoundingBox().expandTowards(step).inflate(0.2),
                    o -> !skip.contains(o.getId()) && !HELD.contains(o.getId()) && MeleeStrike.isTarget(f.owner, o));
            if (!hit.isEmpty()) {
                hit.sort(Comparator.comparingDouble(o -> o.distanceToSqr(before)));
                strike(f, f.entry.spec.struck(), hit);
                strike(f, f.entry.spec.thrown(), List.of(t));
                f.falling = true;
                step = step.multiply(0.4, 0.4, 0.4);
                if (!t.isAlive()) {
                    return true;
                }
            }
        }
        t.move(MoverType.SELF, step);
        still(t);
        boolean floor = t.onGround() || t.verticalCollision && step.y < 0;
        Vec3 moved = t.position().subtract(before);
        double want = step.dot(f.dir);
        if (!f.falling && !floor && t.horizontalCollision && moved.dot(f.dir) < want * 0.5) {
            wall(f, paid);
            f.falling = true;
            return !t.isAlive();
        }
        if (!floor) {
            return t.isInWater();
        }
        f.entry.spec.fx().land().ifPresent(fx -> FxNet.play((net.minecraft.server.level.ServerLevel) t.level(), fx, t.position(),
                f.dir, 0F, null, f.owner, List.of()));
        if (!f.falling && paid) {
            strike(f, f.entry.spec.thrown(), List.of(t));
        }
        return true;
    }

    private static void strike(Flight f, SkillStrike strike, List<LivingEntity> targets) {
        MeleeStrike.skillHit(f.owner, f.entry.familyId, f.entry.family, strike, targets, new HashSet<>(), false);
    }

    private static void wall(Flight f, boolean paid) {
        LivingEntity t = f.mob;
        Vec3 mid = t.position().add(0, t.getBbHeight() / 2.0, 0);
        BlockHitResult hit = t.level().clip(new ClipContext(mid, mid.add(f.dir.scale(t.getBbWidth() + 0.6)),
                ClipContext.Block.COLLIDER, ClipContext.Fluid.NONE, t));
        boolean face = hit.getType() == HitResult.Type.BLOCK && hit.getDirection().getAxis() != Direction.Axis.Y;
        Vec3 at = face ? hit.getLocation() : mid.add(f.dir.scale(t.getBbWidth() / 2.0));
        Vec3 out = face ? Vec3.atLowerCornerOf(hit.getDirection().getNormal()) : f.dir.scale(-1);
        f.entry.spec.fx().wall().ifPresent(fx -> FxNet.play((net.minecraft.server.level.ServerLevel) t.level(), fx, at, out,
                0F, null, f.owner, List.of()));
        if (paid) {
            if (f.entry.spec.wallStun() > 0) {
                WeaponEffects.stun(t, f.entry.spec.wallStun());   // antes do golpe: o do golpe, menor, não o encurta
            }
            strike(f, f.entry.spec.thrown(), List.of(t));
        }
    }

    // --- O preso não fere ---

    @SubscribeEvent
    public static void onIncoming(LivingIncomingDamageEvent event) {
        var attacker = event.getSource().getEntity();
        if (attacker != null && !HELD.isEmpty() && HELD.contains(attacker.getId())
                && event.getSource().getDirectEntity() == attacker) {
            event.setCanceled(true);
        }
    }

    // --- O que os outros sistemas perguntam ---

    public static boolean locked(Player player) {
        Entry e = ENTRIES.get(player.getUUID());
        return e != null && e.ticks < e.end() - SLACK;
    }

    /** O corpo segura outra skill: tudo, menos o fim da recuperação (docs/BALANCO_COMBATE.md 8). */
    static boolean blocksSkill(Player player) {
        Entry e = ENTRIES.get(player.getUUID());
        return e != null && locked(player) && e.ticks < (e.shoulder ? e.spec.shoulder().at() : e.spec.release()) + MeleeRules.get().cancel().skillFrom();
    }

    /** Outra skill cortou a recuperação: a animação dela troca a daqui, sem aviso de parar. */
    static void yield(ServerPlayer player) {
        Entry e = ENTRIES.get(player.getUUID());
        if (e != null) {
            ENTRIES.remove(player.getUUID(), e);
            drop(e);
        }
    }

    /** Com o mob nas mãos não se esquiva; depois de jogar, a esquiva corta a recuperação. */
    public static boolean canDodge(Player player) {
        Entry e = ENTRIES.get(player.getUUID());
        return e == null || e.ticks > (e.shoulder ? e.spec.shoulder().at() : e.spec.release());
    }

    /** Acaba já; quem estiver na mão é solto onde está. Quem já voa continua. */
    public static void cancel(ServerPlayer player) {
        Entry e = ENTRIES.remove(player.getUUID());
        if (e == null) {
            return;
        }
        drop(e);
        PacketDistributor.sendToPlayersTrackingEntityAndSelf(player, SkillAnimPayload.stop(player.getId()));
    }

    private static void drop(Entry e) {
        if (e.holding) {
            e.holding = false;
            let(e.target);
        }
    }

    @SubscribeEvent
    public static void onLogout(PlayerEvent.PlayerLoggedOutEvent event) {
        Entry e = ENTRIES.remove(event.getEntity().getUUID());
        if (e != null) {
            drop(e);
        }
    }

    @SubscribeEvent
    public static void onRespawn(PlayerEvent.PlayerRespawnEvent event) {
        Entry e = ENTRIES.remove(event.getEntity().getUUID());
        if (e != null) {
            drop(e);
        }
    }

    @SubscribeEvent
    public static void onChangeDimension(PlayerEvent.PlayerChangedDimensionEvent event) {
        if (event.getEntity() instanceof ServerPlayer player) {
            cancel(player);
        }
    }

    @SubscribeEvent
    public static void onServerStopped(ServerStoppedEvent event) {
        ENTRIES.clear();
        FLIGHTS.clear();
        HELD.clear();
    }
}
