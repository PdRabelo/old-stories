package com.oldstories.combat.melee;

import java.util.ArrayList;
import java.util.Comparator;
import java.util.HashMap;
import java.util.HashSet;
import java.util.Iterator;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.UUID;
import java.util.concurrent.ConcurrentHashMap;

import com.oldstories.entity.GeoRpgMob;
import com.oldstories.equipment.Equipment;
import com.oldstories.fx.FxNet;
import com.oldstories.network.SkillAnimPayload;
import com.oldstories.network.WindupPayload;
import com.oldstories.player.PlayerStatsManager;
import com.oldstories.skill.SkillManager;
import com.oldstories.spell.HealthCost;
import com.oldstories.spell.SkillRun;

import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;
import net.minecraft.world.phys.shapes.CollisionContext;
import net.minecraft.world.phys.shapes.VoxelShape;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.neoforge.event.entity.player.PlayerEvent;
import net.neoforged.neoforge.event.tick.PlayerTickEvent;
import net.neoforged.neoforge.network.PacketDistributor;

/**
 * O golpe carregado no servidor ({@link WindupSpec}): o preparo é a conjuração da skill (quem cobra e quem cancela é o
 * {@code SkillManager}); aqui se manda animar, se corta o preparo de quem foi atordoado ou empurrado com força, e no
 * impacto sai o golpe, de onde o servidor vê o jogador e para onde ele mira naquele tick.
 *
 * <p>A linha que corre pelo chão ({@code speed}) não depende mais do corpo: esquivar depois do impacto não a para. O
 * segundo impacto ({@code again}) é do corpo, e a esquiva o cancela.
 */
public final class WindupServer {
    private WindupServer() {}

    /** O servidor solta as ações antes do fim da recuperação: o clique do cliente chega pela rede. */
    private static final int SLACK = 2;
    /** O pesado da arma bate um tick depois do fim do preparo: é quando a lâmina chega, na animação. */
    private static final int HEAVY_DELAY = 1;
    /** De quanto em quanto a linha confere o chão (blocos). */
    private static final double SAMPLE = 0.5;
    /** A linha corre deste ponto à frente do corpo; o que está antes leva no primeiro tick. */
    private static final double START = 1.0;
    private static final double STEP_HEIGHT = 1.05;

    private static final class Entry {
        final SkillRun run;
        final WindupSpec spec;
        WeaponFamily.Move move;
        SkillStrike strike;
        MeleeMachine.Swing swing;
        final int recover;
        /** Ticks desde o impacto (-1 = preparo). */
        int after = -1;
        float yaw;
        float pitch;
        /** Quem já levou, por acerto. */
        final Map<Integer, Set<Integer>> struck = new HashMap<>();
        /** O primeiro que levou: é nele que a arma cravou. */
        int first = -1;
        boolean wore;

        Entry(SkillRun run, WindupSpec spec, ResourceLocation familyId, WeaponFamily family) {
            this.run = run;
            this.spec = spec;
            this.recover = spec.recover(family);
            load(familyId, family, 0F);
        }

        /** Monta o golpe, com {@code extra} pontos de potência (o Revide só se sabe no impacto). */
        void load(ResourceLocation familyId, WeaponFamily family, float extra) {
            move = spec.move(family, extra);
            strike = spec.strike(move);
            swing = new MeleeMachine.Swing(familyId, family, -1, move, move.windup(), move.active(), move.recover(), 0, 0);
        }
    }

    /** Uma linha correndo pelo chão. */
    private static final class Rift {
        final Entry entry;
        final Vec3 origin;
        final Vec3 dir;
        /** A altura do chão a cada {@link #SAMPLE}, até onde a linha chega. */
        final double[] ground;
        final double length;
        final Set<Integer> struck = new HashSet<>();
        double front;

        Rift(Entry entry, Vec3 origin, Vec3 dir, double[] ground, double length) {
            this.entry = entry;
            this.origin = origin;
            this.dir = dir;
            this.ground = ground;
            this.length = length;
        }
    }

    private static final Map<UUID, Entry> ENTRIES = new ConcurrentHashMap<>();
    private static final Map<UUID, List<Rift>> RIFTS = new ConcurrentHashMap<>();

    // --- Preparo ---

    /** A conjuração começou: anima. */
    public static void prepare(ServerPlayer player, WindupSpec spec, SkillRun run, int castTicks) {
        ResourceLocation familyId = WeaponFamilies.current(player);
        WeaponFamily family = WeaponFamilies.get(familyId);
        if (family == null || player.isPassenger()) {
            return;
        }
        Entry e = new Entry(run, spec, familyId, family);
        ENTRIES.put(player.getUUID(), e);
        WindupSpec.Body body = spec.body();
        WeaponFamily.Shape shape = e.move.shape();
        // o rastro é o da arma, não o da área: a rachadura vai longe, a lâmina não
        boolean thrust = family.combo().get(0).shape().type().equals("line");
        float range = spec.shield().isPresent() ? 0F : spec.asHeavy() || thrust ? shape.reach() : Math.min(shape.reach(), family.heavy().shape().reach());
        PacketDistributor.sendToPlayersTrackingEntityAndSelf(player, new WindupPayload(player.getId(), body.anim(),
                castTicks, body.windup(), body.freeze(), e.recover, body.step(), body.glintFx(), body.glintAt(),
                spec.again().map(WindupSpec.Again::delay).orElse(0), spec.asHeavy(), range,
                shape.type().equals("arc") ? shape.angle() : 40F, -1, -1,
                BoneFx.resolve(body.prepFx(), family, e.move), BoneFx.resolve(body.swingFx(), family, e.move)));
    }

    /** A conjuração foi cortada (esquiva, atordoamento, falta de stamina): nada sai. */
    public static void canceled(ServerPlayer player, SkillRun run) {
        Entry e = ENTRIES.get(player.getUUID());
        if (e != null && e.run == run) {
            end(player, e, true);
        }
    }

    // --- Impacto ---

    /** A skill saiu (já paga): o golpe. */
    public static void release(ServerPlayer player, SkillRun run) {
        Entry e = ENTRIES.get(player.getUUID());
        if (e == null || e.run != run || e.after >= 0) {
            return;
        }
        if (!player.isAlive() || !e.swing.familyId().equals(WeaponFamilies.current(player))) {
            end(player, e, true);
            return;
        }
        e.after = 0;
        e.yaw = player.getYRot();
        e.pitch = player.getXRot();
        riposte(player, e);
        Vec3 dir = Vec3.directionFromRotation(0F, e.yaw);
        double reach = e.move.shape().reach();
        if (e.spec.speed() > 0F) {
            Rift rift = rift(player, e, dir);
            // parou antes numa parede ou num buraco: a marca encolhe junto
            reach = Math.max(1.5, rift.length);
            RIFTS.computeIfAbsent(player.getUUID(), k -> new ArrayList<>()).add(rift);
            advance(player, rift);
        } else {
            strikeTick(player, e);
        }
        float radius = (float) reach;
        e.spec.groundFx().ifPresent(fx -> FxNet.play(player.serverLevel(), fx, player.position(), dir, radius, null,
                player, List.of()));
    }

    /** O Golpe de Escudo gasta as cargas do Revide: mais potência e, com todas, o clarão à frente. */
    private static void riposte(ServerPlayer player, Entry e) {
        Riposte.Spent spent = e.spec.shield().map(WindupSpec.ShieldHit::riposte).orElse(false)
                ? Riposte.take(player) : null;
        if (spent == null) {
            return;
        }
        e.load(e.swing.familyId(), e.swing.family(), spent.power());
        if (!spent.full()) {
            spent.spec().spendFx(spent.count()).ifPresent(fx -> FxNet.play(player.serverLevel(), fx,
                    player.position().add(0, player.getBbHeight() * 0.65, 0), Vec3.directionFromRotation(0F, e.yaw), 0F, null,
                    player, List.of()));
        }
        spent.spec().flash().filter(f -> spent.full()).ifPresent(f -> {
            f.fx().ifPresent(fx -> FxNet.play(player.serverLevel(), fx, player.position(),
                    Vec3.directionFromRotation(0F, e.yaw), f.strike().shape().reach(), null, player, List.of()));
            MeleeStrike.skillStrike(player, f.strike(), e.yaw, 0F);
        });
    }

    @SubscribeEvent
    public static void onPlayerTick(PlayerTickEvent.Post event) {
        if (!(event.getEntity() instanceof ServerPlayer player)) {
            return;
        }
        tickRifts(player);
        Entry e = ENTRIES.get(player.getUUID());
        if (e == null) {
            return;
        }
        if (e.after < 0) {
            if (e.run.finished()) {
                end(player, e, true);
            } else if (WeaponEffects.isStunned(player) || player.isPassenger() || shoved(player, e)
                    || !e.swing.familyId().equals(WeaponFamilies.current(player))) {
                SkillManager.breakCast(player, e.run);
            }
            return;
        }
        if (!player.isAlive() || player.isSpectator() || player.isPassenger() || WeaponEffects.isStunned(player)) {
            end(player, e, true);
            return;
        }
        e.after++;
        if (e.spec.speed() <= 0F) {
            strikeTick(player, e);
        }
        e.spec.again().ifPresent(a -> {
            if (e.after == a.delay()) {
                second(player, e, a);
            }
        });
        if (e.after >= e.recover) {
            end(player, e, false);
        }
    }

    /** Um empurrão forte neste tick (a pancada de um mob grande, a onda de um chefe). */
    private static boolean shoved(ServerPlayer player, Entry e) {
        return player.hurtMarked && !WarriorStates.unshakable(player) && player.getDeltaMovement().length() >= e.spec.body().breakPush();
    }

    /** A área parada: os ticks em que ela acerta, com os acertos e a outra mão do pesado quando é ele. */
    private static void strikeTick(ServerPlayer player, Entry e) {
        int t = e.after - (e.spec.asHeavy() && !e.spec.body().exact() ? HEAVY_DELAY : 0);
        if (t < 0) {
            return;
        }
        int strikes = e.move.strikes();
        if (t < e.move.active()) {
            group(player, e, strikes > 1 ? Math.min(strikes - 1, t * strikes / e.move.active()) : 0, false);
        }
        e.move.offhand().ifPresent(o -> {
            if (t >= o.delay() && t < o.delay() + e.move.active()) {
                group(player, e, MeleeMachine.OFFHAND, true);
            }
        });
    }

    private static void group(ServerPlayer player, Entry e, int group, boolean off) {
        Set<Integer> already = e.struck.computeIfAbsent(group, k -> new HashSet<>());
        for (LivingEntity target : MeleeStrike.findTargets(player, e.move.shape(), e.yaw, e.pitch, already)) {
            if (already.size() >= e.move.maxTargets()) {
                return;
            }
            already.add(target.getId());
            hit(player, e, e.strike, target, off);
        }
    }

    private static boolean hit(ServerPlayer player, Entry e, SkillStrike strike, LivingEntity target, boolean off) {
        WindupSpec.ShieldHit shield = e.spec.shield().orElse(null);
        boolean armed = shield != null && target instanceof GeoRpgMob mob && mob.isWindingUp() && !mob.isUninterruptible();
        if (!MeleeStrike.skillHitOne(player, e.swing, strike, target, off)) {
            return false;
        }
        if (!target.isAlive()) {
            HealthCost.killed(player, e.run);
        } else if (armed && cut((GeoRpgMob) target)) {
            ((GeoRpgMob) target).silence(shield.silence());
            shield.cutFx().ifPresent(fx -> MeleeStrike.playHit(player, fx, target, true));
        }
        if (e.first < 0) {
            e.first = target.getId();
        }
        if (!e.wore) {
            e.wore = true;
            Equipment.wear(player, player.getMainHandItem(), 1);
        }
        PlayerStatsManager.markCombat(player);
        return true;
    }

    /** Corta o golpe que o mob arma. Chefe só larga se o atordoamento pegou ({@link BossStun}). */
    private static boolean cut(GeoRpgMob mob) {
        if (BossStun.timed(mob)) {
            return WeaponEffects.isStunned(mob);
        }
        return mob.interruptWindup() || !mob.isWindingUp();
    }

    /** O segundo impacto, no alvo em que a arma cravou. */
    private static void second(ServerPlayer player, Entry e, WindupSpec.Again a) {
        if (!(player.level().getEntity(e.first) instanceof LivingEntity target) || !MeleeStrike.isTarget(player, target)) {
            return;
        }
        double reach = a.range() + target.getBbWidth() / 2.0;
        if (target.distanceToSqr(player) > reach * reach) {
            return;
        }
        Vec3 feet = target.position();
        Vec3 to = feet.subtract(player.position()).multiply(1, 0, 1);
        if (hit(player, e, e.spec.second(e.move, a), target, false)) {
            a.groundFx().ifPresent(fx -> FxNet.play(player.serverLevel(), fx, feet,
                    to.lengthSqr() < 1.0E-4 ? new Vec3(0, 0, 1) : to.normalize()));
        }
    }

    // --- A linha que corre pelo chão ---

    private static Rift rift(ServerPlayer player, Entry e, Vec3 dir) {
        Vec3 origin = player.position();
        double range = e.move.shape().range();
        Level level = player.level();
        int n = Mth.ceil(range / SAMPLE);
        double[] ground = new double[n + 1];
        double y = ground(level, player, origin, STEP_HEIGHT, 3.0);
        if (Double.isNaN(y)) {
            y = origin.y;                               // no ar, longe do chão: vale o plano dos pés, parado neles
            n = Math.min(n, Mth.ceil(START / SAMPLE));
        }
        ground[0] = y;
        double length = range;
        for (int i = 1; i <= n; i++) {
            Vec3 at = origin.add(dir.scale(i * SAMPLE));
            double next = ground(level, player, new Vec3(at.x, y, at.z), STEP_HEIGHT, STEP_HEIGHT);
            if (Double.isNaN(next)) {
                length = Math.max(START, (i - 1) * SAMPLE);
                java.util.Arrays.fill(ground, i, ground.length, y);
                break;
            }
            y = next;
            ground[i] = y;
        }
        java.util.Arrays.fill(ground, n, ground.length, ground[n]);
        return new Rift(e, origin, dir, ground, Math.min(length, range));
    }

    /** O topo do chão embaixo de {@code at}, até {@code up} acima e {@code down} abaixo; NaN = parede ou buraco. */
    static double ground(Level level, Player player, Vec3 at, double up, double down) {
        BlockPos.MutableBlockPos pos = new BlockPos.MutableBlockPos();
        double lx = at.x - Math.floor(at.x);
        double lz = at.z - Math.floor(at.z);
        for (int b = Mth.floor(at.y + up); b >= Mth.floor(at.y - down) - 1; b--) {
            pos.set(Mth.floor(at.x), b, Mth.floor(at.z));
            VoxelShape shape = level.getBlockState(pos).getCollisionShape(level, pos, CollisionContext.of(player));
            if (shape.isEmpty()) {
                continue;
            }
            double top = shape.max(Direction.Axis.Y, lz, lx);     // a ordem do jogo é (z, x)
            if (top == Double.NEGATIVE_INFINITY) {
                continue;                               // há bloco, mas não neste ponto (cerca, poste)
            }
            top += b;
            return top > at.y + up || top < at.y - down ? Double.NaN : top;
        }
        return Double.NaN;
    }

    private static void tickRifts(ServerPlayer player) {
        List<Rift> rifts = RIFTS.get(player.getUUID());
        if (rifts == null) {
            return;
        }
        for (Iterator<Rift> it = rifts.iterator(); it.hasNext(); ) {
            Rift rift = it.next();
            if (rift.front >= rift.length || !player.isAlive() || !advance(player, rift)) {
                it.remove();
            }
        }
        if (rifts.isEmpty()) {
            RIFTS.remove(player.getUUID());
        }
    }

    /** A ponta anda um tick; quem ela alcança leva. Devolve falso quando os alvos acabaram. */
    private static boolean advance(ServerPlayer player, Rift rift) {
        Entry e = rift.entry;
        double speed = e.spec.speed();
        double to = rift.front <= 0.0 && speed < rift.length ? START : rift.front + speed;
        to = Math.min(rift.length, to);
        rift.front = to;
        double half = e.move.shape().width() / 2.0;
        Vec3 tip = rift.origin.add(rift.dir.scale(rift.length));
        AABB box = new AABB(rift.origin, tip).inflate(half + 2.0, 12.0, half + 2.0);
        List<LivingEntity> targets = new ArrayList<>();
        // quem a ponta já passou e entrou na linha depois não leva: só o trecho deste tick, com a folga do corpo
        for (LivingEntity t : player.level().getEntitiesOfClass(LivingEntity.class, box,
                t -> !rift.struck.contains(t.getId()) && MeleeStrike.isTarget(player, t))) {
            Vec3 d = t.position().subtract(rift.origin);
            double along = d.dot(rift.dir);
            double side = Math.abs(d.x * rift.dir.z - d.z * rift.dir.x);
            double body = t.getBbWidth() / 2.0;
            double from = to - Math.max(speed, START) - body;
            if (along < Math.max(-body, from) || along > to + body || side > half + body) {
                continue;
            }
            int i = Mth.clamp((int) Math.round(along / SAMPLE), 0, rift.ground.length - 1);
            double floor = rift.ground[i];
            if (t.getBoundingBox().minY <= floor + 1.6 && t.getBoundingBox().maxY >= floor - 0.5) {
                targets.add(t);
            }
        }
        targets.sort(Comparator.comparingDouble(t -> t.position().subtract(rift.origin).dot(rift.dir)));
        for (LivingEntity t : targets) {
            if (rift.struck.size() >= e.move.maxTargets()) {
                return false;
            }
            rift.struck.add(t.getId());
            hit(player, e, e.strike, t, false);
        }
        return true;
    }

    // --- Fim ---

    private static void end(ServerPlayer player, Entry e, boolean canceled) {
        ENTRIES.remove(player.getUUID(), e);
        if (canceled) {
            PacketDistributor.sendToPlayersTrackingEntityAndSelf(player, SkillAnimPayload.stop(player.getId()));
        }
    }

    // --- O que os outros sistemas perguntam ---

    /** Preparando, golpeando ou recuperando: nem golpe comum nem outra skill. */
    public static boolean locked(Player player) {
        Entry e = ENTRIES.get(player.getUUID());
        return e != null && e.after < e.recover - SLACK;
    }

    /** O corpo segura outra skill: tudo, menos o fim da recuperação (docs/BALANCO_COMBATE.md 8). */
    static boolean blocksSkill(Player player) {
        Entry e = ENTRIES.get(player.getUUID());
        return e != null && locked(player) && e.after < e.spec.chainAt(e.move);
    }

    /** Outra skill cortou a recuperação: a animação dela troca a daqui, sem aviso de parar. */
    static void yield(ServerPlayer player) {
        Entry e = ENTRIES.get(player.getUUID());
        if (e != null) {
            end(player, e, false);
        }
    }

    /** A esquiva cancela o preparo e corta a recuperação; só o tick do impacto a segura. */
    public static boolean canDodge(Player player) {
        Entry e = ENTRIES.get(player.getUUID());
        return e == null || e.after != 0;
    }

    /** A esquiva saiu (ou o laboratório recomeçou). O preparo quem cancela é o {@code SkillManager}. */
    public static void cancel(ServerPlayer player) {
        Entry e = ENTRIES.get(player.getUUID());
        if (e != null) {
            end(player, e, true);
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
            RIFTS.remove(player.getUUID());
            cancel(player);
        }
    }

    private static void forget(Player player) {
        ENTRIES.remove(player.getUUID());
        RIFTS.remove(player.getUUID());
    }
}
