package com.oldstories.entity;

import java.util.ArrayList;
import java.util.List;

import com.oldstories.mob.BossKit;
import com.oldstories.mob.fx.Burst;

import net.minecraft.server.level.ServerLevel;
import net.minecraft.util.Mth;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.ClipContext;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;

/**
 * Os extras de golpe do kit de chefe ({@link BossKit.Move}), no servidor: passo-relâmpago, corte em linha, marca da
 * linha no chão e sons marcados. Um por mob; {@link #begin} no começo do golpe, {@link #tick} a cada tick dele.
 *
 * O passo move o mob por posição (setPos), em linha reta, do ponto onde estava até o destino travado: é rápido demais
 * para a física e não pode desviar. A linha de cada passo fica guardada para os "line_hits" que vêm depois.
 */
public class BossMoveRunner {
    /** Altura acima dos pés em que a parede é procurada (o passo para antes dela). */
    private static final double WALL_PROBE_HEIGHT = 0.6;
    /** Folga vertical do corte em linha (blocos): quem pulou por cima de um corte rente ao chão ainda leva. */
    private static final double LINE_REACH_UP = 1.6;

    private final GeoRpgMob mob;
    private BossKit.Move move;
    private List<BossKit.Dash> dashes = List.of();
    /** Destino travado de cada passo (null antes do lock_tick). */
    private Vec3[] lockedEnd = new Vec3[0];
    /** Onde cada passo começou (gravado no start_tick). */
    private Vec3[] startedAt = new Vec3[0];
    /** Onde cada passo terminou de fato (pode parar antes, na parede). */
    private Vec3[] endedAt = new Vec3[0];

    /** Extras do golpe em curso (null fora de golpe ou sem extras). */
    public BossKit.Move current() {
        return move;
    }

    public BossMoveRunner(GeoRpgMob mob) {
        this.mob = mob;
    }

    public void begin(BossKit.Move move) {
        this.move = move;
        this.dashes = move == null ? List.of() : move.allDashes();
        int n = dashes.size();
        lockedEnd = new Vec3[n];
        startedAt = new Vec3[n];
        endedAt = new Vec3[n];
    }

    public void end() {
        move = null;
        dashes = List.of();
        leapLanding = null;
    }

    /** As linhas dos passos já travados (início e fim), para o modo de depuração. */
    public List<Vec3[]> debugLines() {
        List<Vec3[]> out = new ArrayList<>();
        for (int i = 0; i < dashes.size(); i++) {
            Vec3 a = startedAt[i] != null ? startedAt[i] : (i == 0 ? mob.position() : lockedEnd[i - 1]);
            Vec3 b = endedAt[i] != null ? endedAt[i] : lockedEnd[i];
            if (a != null && b != null) {
                out.add(new Vec3[] {a, b});
            }
        }
        return out;
    }

    /** Está no meio de um passo-relâmpago (o objetivo de IA não mexe no movimento). */
    public boolean isDashing(int tick) {
        for (BossKit.Dash d : dashes) {
            if (tick >= d.startTick() && tick <= d.endTick()) {
                return true;
            }
        }
        return false;
    }

    public void tick(ServerLevel level, int tick, LivingEntity target, float damageMul) {
        if (move == null) {
            return;
        }
        for (BossKit.TimedSound s : move.sounds()) {
            if (s.tick() == tick) {
                s.sound().play(level, mob);
            }
        }
        for (int i = 0; i < dashes.size(); i++) {
            tickDash(level, i, dashes.get(i), tick, target);
        }
        move.lineMarker().ifPresent(marker -> tickMarker(level, marker, tick, target));
        for (BossKit.Wave w : move.projectiles()) {
            if (w.tick() == tick) {
                mob.getHazards().launch(level, w, false, damageMul);
            }
        }
        for (BossKit.Wave w : move.fissures()) {
            if (w.tick() == tick) {
                mob.getHazards().launch(level, w, true, damageMul);
            }
        }
        for (BossKit.Scar sc : move.scars()) {
            if (sc.tick() == tick) {
                mob.getHazards().scar(level, sc, damageMul);
            }
        }
        move.leap().ifPresent(leap -> tickLeap(level, leap, tick, target));
        for (BossKit.LineHit hit : move.lineHits()) {
            if (hit.tick() == tick) {
                strikeLine(level, hit, damageMul);
            }
        }
    }

    // --- salto em arco ---

    private Vec3 leapLanding;

    private void tickLeap(ServerLevel level, BossKit.Leap leap, int tick, LivingEntity target) {
        if (tick == leap.lockTick() || (tick == leap.startTick() && leapLanding == null)) {
            leapLanding = landingNear(level, target);
        }
        if (tick == leap.startTick() && leapLanding != null) {
            mob.startArc(leapLanding, Math.max(1, leap.landTick() - leap.startTick()), leap.height());
        }
        if (tick == leap.landTick()) {
            leapLanding = null;
            leap.landFx().ifPresent(fx -> {
                float yaw = mob.getYRot() * Mth.DEG_TO_RAD;
                com.oldstories.fx.FxNet.play(level, net.minecraft.resources.ResourceLocation.parse(
                        fx.contains(":") ? fx : "oldstories:" + fx), mob.position(), new Vec3(-Mth.sin(yaw), 0, Mth.cos(yaw)));
            });
        }
    }

    /** Ponto de queda: um bloco antes do alvo, no chão dele (sem alvo: 4 blocos à frente). */
    private Vec3 landingNear(ServerLevel level, LivingEntity target) {
        if (target == null) {
            return mob.position().add(facing().scale(4));
        }
        Vec3 to = target.position();
        Vec3 back = mob.position().subtract(to).multiply(1, 0, 1);
        back = back.lengthSqr() < 1.0E-4 ? Vec3.ZERO : back.normalize();
        return to.add(back.scale(1.0));
    }

    // --- passo-relâmpago ---

    private void tickDash(ServerLevel level, int i, BossKit.Dash dash, int tick, LivingEntity target) {
        if (tick == dash.lockTick()) {
            lockedEnd[i] = aim(level, dash, target);
        }
        if (tick == dash.startTick()) {
            if (lockedEnd[i] == null) {
                lockedEnd[i] = aim(level, dash, target);
            }
            startedAt[i] = mob.position();
            Vec3 dir = lockedEnd[i].subtract(startedAt[i]);
            if (dir.horizontalDistanceSqr() > 1.0E-4) {
                float yaw = (float) (Mth.atan2(dir.z, dir.x) * Mth.RAD_TO_DEG) - 90F;
                mob.setYRot(yaw);
                mob.setYHeadRot(yaw);
                mob.setYBodyRot(yaw);
            }
        }
        if (startedAt[i] != null && tick > dash.startTick() && tick <= dash.endTick()) {
            float u = (tick - dash.startTick()) / (float) Math.max(1, dash.endTick() - dash.startTick());
            Vec3 at = startedAt[i].lerp(lockedEnd[i], Math.min(1F, u));
            mob.setPos(at.x, at.y, at.z);
            mob.setDeltaMovement(Vec3.ZERO);
            mob.getNavigation().stop();
            if (tick == dash.endTick()) {
                endedAt[i] = at;
            }
        }
    }

    /**
     * Destino do passo: através do alvo, "overshoot" além dele, no máximo "distance" de onde o mob está, parando meio
     * bloco antes de uma parede. Sem alvo, segue reto para a frente.
     */
    private Vec3 aim(ServerLevel level, BossKit.Dash dash, LivingEntity target) {
        Vec3 from = mob.position();
        Vec3 dir;
        double length;
        if (target != null) {
            Vec3 to = target.position().subtract(from).multiply(1, 0, 1);
            length = to.length() + dash.overshoot();
            dir = to.lengthSqr() < 1.0E-4 ? facing() : to.normalize();
        } else {
            dir = facing();
            length = dash.distance();
        }
        length = Math.min(length, dash.distance());
        Vec3 probeFrom = from.add(0, WALL_PROBE_HEIGHT, 0);
        Vec3 probeTo = probeFrom.add(dir.scale(length));
        BlockHitResult wall = level.clip(new ClipContext(probeFrom, probeTo, ClipContext.Block.COLLIDER,
                ClipContext.Fluid.NONE, mob));
        if (wall.getType() == HitResult.Type.BLOCK) {
            length = Math.max(0, wall.getLocation().distanceTo(probeFrom) - mob.getBbWidth() * 0.5 - 0.3);
        }
        return from.add(dir.scale(length));
    }

    private Vec3 facing() {
        float yaw = mob.getYRot() * Mth.DEG_TO_RAD;
        return new Vec3(-Mth.sin(yaw), 0, Mth.cos(yaw));
    }

    // --- a linha no chão ---

    private void tickMarker(ServerLevel level, BossKit.LineMarker marker, int tick, LivingEntity target) {
        if (tick < marker.fromTick() || tick > marker.toTick() || (tick - marker.fromTick()) % marker.everyTicks() != 0) {
            return;
        }
        if (dashes.isEmpty()) {
            return;
        }
        boolean drewLocked = false;
        for (int i = 0; i < dashes.size(); i++) {
            Vec3 a = startedAt[i] != null ? startedAt[i] : (i == 0 ? mob.position() : lockedEnd[i - 1]);
            Vec3 b = endedAt[i] != null ? endedAt[i] : lockedEnd[i];
            if (a != null && b != null) {
                drawLine(level, marker, a, b);
                drewLocked = true;
            }
        }
        // O primeiro passo ainda não travou: a linha segue o alvo (aviso de que vem um passo, sem dizer onde termina)
        if (!drewLocked && target != null) {
            drawLine(level, marker, mob.position(), aim(level, dashes.get(0), target));
        }
    }

    private void drawLine(ServerLevel level, BossKit.LineMarker marker, Vec3 a, Vec3 b) {
        Vec3 d = b.subtract(a);
        double len = d.horizontalDistance();
        int n = Math.max(1, (int) Math.ceil(len / marker.spacing()));
        for (int k = 0; k <= n; k++) {
            Vec3 p = a.add(d.scale(k / (double) n));
            level.sendParticles(marker.particle(), p.x, p.y + 0.08, p.z, 1, 0.03, 0, 0.03, 0);
        }
    }

    // --- o corte em linha ---

    private void strikeLine(ServerLevel level, BossKit.LineHit hit, float damageMul) {
        int i = hit.dash();
        if (i >= dashes.size() || startedAt[i] == null) {
            return;
        }
        Vec3 a = startedAt[i];
        Vec3 b = endedAt[i] != null ? endedAt[i] : mob.position();
        double half = hit.width() * 0.5;
        AABB box = new AABB(a, b).inflate(half + 1.0, LINE_REACH_UP + 2.0, half + 1.0);
        float damage = (float) mob.getAttributeValue(Attributes.ATTACK_DAMAGE) * hit.damage() * damageMul;
        DamageSource source = mob.damageSources().mobAttack(mob);
        List<Player> victims = new ArrayList<>();
        for (Player player : level.getEntitiesOfClass(Player.class, box,
                p -> !p.isCreative() && !p.isSpectator() && p.isAlive())) {
            double dist = distanceToSegment(player.position(), a, b);
            boolean height = player.getY() <= Math.max(a.y, b.y) + LINE_REACH_UP
                    && player.getY() + player.getBbHeight() >= Math.min(a.y, b.y) - 0.5;
            if (height && dist <= half + player.getBbWidth() * 0.5) {
                victims.add(player);
            }
        }
        // telemetria: o desfecho contra o alvo da luta
        LivingEntity target = mob.getTarget();
        BossTelemetry.Outcome outcome = target == null ? BossTelemetry.Outcome.NO_TARGET : null;
        if (target != null && !victims.contains(target)) {
            double dist = distanceToSegment(target.position(), a, b);
            outcome = dist <= half + target.getBbWidth() * 0.5 ? BossTelemetry.Outcome.HEIGHT : BossTelemetry.Outcome.LINE;
        }
        for (Player player : victims) {
            boolean landed = player.hurt(source, damage);
            if (player == target) {
                outcome = landed ? BossTelemetry.Outcome.HIT : BossTelemetry.Outcome.BLOCKED;
            }
            if (landed) {
                mob.telemetry().damageDealt(damage);
                mob.setLastHurtMob(player);
                if (hit.knockback() > 0) {
                    Vec3 away = awayFromLine(player.position(), a, b);
                    player.knockback(hit.knockback(), -away.x, -away.z);
                    player.hurtMarked = true;
                }
            }
        }
        if (mob.isTracked() && mob.currentAttack() != null) {
            mob.telemetry().strike(mob.telemetryPrefix() + mob.currentAttack().anim() + "/linha" + (i + 1), outcome,
                    target == null ? 0 : Math.max(0, distanceToSegment(target.position(), a, b) - half));
        }
        hit.sound().ifPresent(sound -> level.playSound(null, (a.x + b.x) / 2, a.y, (a.z + b.z) / 2,
                sound.sound(), net.minecraft.sounds.SoundSource.HOSTILE, sound.volume(), sound.pitch()));
        // o corte acende na linha inteira
        Vec3 d = b.subtract(a);
        int n = Math.max(1, (int) Math.ceil(d.horizontalDistance()));
        for (int k = 0; k <= n; k++) {
            Vec3 p = a.add(d.scale(k / (double) n));
            for (Burst burst : hit.particles()) {
                level.sendParticles(burst.particle(), p.x, p.y + 0.9, p.z, burst.count(), burst.spread().x,
                        burst.spread().y, burst.spread().z, burst.speed());
            }
        }
    }

    private static double distanceToSegment(Vec3 p, Vec3 a, Vec3 b) {
        double abx = b.x - a.x, abz = b.z - a.z;
        double len2 = abx * abx + abz * abz;
        double u = len2 < 1.0E-6 ? 0 : Mth.clamp(((p.x - a.x) * abx + (p.z - a.z) * abz) / len2, 0, 1);
        double cx = a.x + abx * u, cz = a.z + abz * u;
        return Math.sqrt((p.x - cx) * (p.x - cx) + (p.z - cz) * (p.z - cz));
    }

    /** Direção horizontal da linha para o jogador (o empurrão sai da linha). */
    private static Vec3 awayFromLine(Vec3 p, Vec3 a, Vec3 b) {
        double abx = b.x - a.x, abz = b.z - a.z;
        double len2 = abx * abx + abz * abz;
        double u = len2 < 1.0E-6 ? 0 : Mth.clamp(((p.x - a.x) * abx + (p.z - a.z) * abz) / len2, 0, 1);
        Vec3 away = new Vec3(p.x - (a.x + abx * u), 0, p.z - (a.z + abz * u));
        if (away.lengthSqr() < 1.0E-4) {
            away = new Vec3(-abz, 0, abx);
        }
        return away.normalize();
    }
}
