package com.oldstories.entity;

import java.util.ArrayList;
import java.util.List;

import com.oldstories.mob.BossKit;
import com.oldstories.mob.fx.Burst;

import net.minecraft.server.level.ServerLevel;
import net.minecraft.util.Mth;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.entity.EntityDimensions;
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
 * O passo move o mob por posição (setPos), do ponto onde estava até o destino travado, seguindo o chão (sobe e desce
 * degraus até 1,5 bloco, para na parede ou na beirada funda): é rápido demais
 * para a física e não pode desviar. A linha de cada passo fica guardada para os "line_hits" que vêm depois.
 */
public class BossMoveRunner {
    /** Degrau mais alto que o passo sobe e beirada mais funda que ele desce (blocos); além disso, para. */
    private static final double MAX_CLIMB = 1.5;
    private static final double MAX_DROP = 1.5;
    /** Amostragem do caminho pelo chão (blocos) e o passo vertical da busca do chão. */
    private static final double PATH_STEP = 0.4;
    private static final double GROUND_STEP = 0.125;
    /**
     * Altura acima dos pés em que a parede é procurada na mira (o passo para antes dela): acima do degrau que ele
     * sobe, para um degrau baixo não parar o passo (o caminho pelo chão cuida dele).
     */
    private static final double WALL_PROBE_HEIGHT = MAX_CLIMB + 0.1;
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
    /** O caminho de cada passo pelo chão (null antes do start_tick). */
    private List<List<Vec3>> paths = new ArrayList<>();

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
        paths = new ArrayList<>(java.util.Collections.nCopies(n, (List<Vec3>) null));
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
            leapLanding = landingNear(level, target, leap.landTick() - tick);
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

    /**
     * Ponto de queda: um bloco antes de onde o alvo vai estar no pouso (a antecipação da fase, R3), na altura dele
     * (sem alvo: 4 blocos à frente).
     */
    private Vec3 landingNear(ServerLevel level, LivingEntity target, int ticksAhead) {
        if (target == null) {
            return mob.position().add(facing().scale(4));
        }
        Vec3 to = mob.aimPoint(target, ticksAhead);
        Vec3 back = mob.position().subtract(to).multiply(1, 0, 1);
        back = back.lengthSqr() < 1.0E-4 ? Vec3.ZERO : back.normalize();
        return to.add(back.scale(1.0));
    }

    // --- passo-relâmpago ---

    private void tickDash(ServerLevel level, int i, BossKit.Dash dash, int tick, LivingEntity target) {
        if (tick == dash.lockTick()) {
            lockedEnd[i] = aim(level, i, dash, target, tick);
        }
        if (tick == dash.startTick()) {
            if (lockedEnd[i] == null) {
                lockedEnd[i] = aim(level, i, dash, target, tick);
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
        if (tick == dash.startTick() && startedAt[i] != null) {
            // o caminho segue o chão: sobe e desce degraus até MAX_CLIMB/MAX_DROP, para na parede ou na beirada
            paths.set(i, groundPath(level, startedAt[i], lockedEnd[i]));
            lockedEnd[i] = paths.get(i).get(paths.get(i).size() - 1);
        }
        if (startedAt[i] != null && tick > dash.startTick() && tick <= dash.endTick()) {
            float u = (tick - dash.startTick()) / (float) Math.max(1, dash.endTick() - dash.startTick());
            Vec3 at = paths.get(i) != null ? along(paths.get(i), Math.min(1F, u))
                    : startedAt[i].lerp(lockedEnd[i], Math.min(1F, u));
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
     * bloco antes de uma parede. Sem alvo, segue reto para a frente. O alvo é onde ele vai estar quando a linha do
     * passo cortar (ou no fim do passo), pela antecipação da mira (R3: a linha travada à frente de quem anda de lado).
     */
    private Vec3 aim(ServerLevel level, int index, BossKit.Dash dash, LivingEntity target, int tick) {
        Vec3 from = mob.position();
        Vec3 dir;
        double length;
        if (target != null) {
            Vec3 to = mob.aimPoint(target, dangerTick(index, dash) - tick).subtract(from).multiply(1, 0, 1);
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

    /** O tick em que o passo {@code index} fere: o primeiro corte da linha dele, ou o fim do passo. */
    private int dangerTick(int index, BossKit.Dash dash) {
        int at = Integer.MAX_VALUE;
        for (BossKit.LineHit hit : move.lineHits()) {
            if (hit.dash() == index) {
                at = Math.min(at, hit.tick());
            }
        }
        return at == Integer.MAX_VALUE ? dash.endTick() : at;
    }

    private Vec3 facing() {
        float yaw = mob.getYRot() * Mth.DEG_TO_RAD;
        return new Vec3(-Mth.sin(yaw), 0, Mth.cos(yaw));
    }

    /**
     * O caminho do passo pelo chão, de {@code from} até {@code to} (na horizontal), amostrado a cada
     * {@link #PATH_STEP} blocos: em cada ponto a altura dos pés é a do chão ali, partindo da altura do ponto anterior.
     * Para antes de uma parede (nada livre até {@link #MAX_CLIMB} acima) ou de uma beirada (chão mais de
     * {@link #MAX_DROP} abaixo). -> pontos, o primeiro é {@code from}.
     */
    private List<Vec3> groundPath(ServerLevel level, Vec3 from, Vec3 to) {
        List<Vec3> pts = new ArrayList<>();
        pts.add(from);
        double fx = to.x - from.x;
        double fz = to.z - from.z;
        double len = Math.sqrt(fx * fx + fz * fz);
        if (len < 1.0E-3) {
            return pts;
        }
        double y = from.y;
        int n = (int) Math.ceil(len / PATH_STEP);
        for (int k = 1; k <= n; k++) {
            double d = Math.min(len, k * PATH_STEP);
            double x = from.x + fx / len * d;
            double z = from.z + fz / len * d;
            Double ground = groundY(level, x, y, z);
            if (ground == null) {
                break;
            }
            y = ground;
            pts.add(new Vec3(x, y, z));
        }
        return pts;
    }

    /** A altura dos pés no chão em (x, z), partindo de y: sobe até MAX_CLIMB, desce até MAX_DROP; null = não dá. */
    private Double groundY(ServerLevel level, double x, double y, double z) {
        EntityDimensions dims = mob.getDimensions(mob.getPose());
        double free = Double.NaN;
        for (double h = 0; h <= MAX_CLIMB + 1.0E-6; h += GROUND_STEP) {
            if (level.noCollision(mob, dims.makeBoundingBox(x, y + h, z))) {
                free = y + h;
                break;
            }
        }
        if (Double.isNaN(free)) {
            return null;                              // parede
        }
        for (double h = 0; h <= MAX_DROP + 1.0E-6; h += GROUND_STEP) {
            double at = free - h;
            AABB below = dims.makeBoundingBox(x, at - GROUND_STEP, z);
            if (!level.noCollision(mob, below)) {
                // chão entre at - GROUND_STEP e at: acha a altura com algumas bisseções
                double lo = at - GROUND_STEP;
                double hi = at;
                for (int it = 0; it < 4; it++) {
                    double mid = (lo + hi) * 0.5;
                    if (level.noCollision(mob, dims.makeBoundingBox(x, mid, z))) {
                        hi = mid;
                    } else {
                        lo = mid;
                    }
                }
                return hi;
            }
        }
        return null;                                  // beirada funda
    }

    /** O ponto na fração {@code u} (0..1) do comprimento horizontal do caminho. */
    private static Vec3 along(List<Vec3> path, float u) {
        if (path.size() == 1) {
            return path.get(0);
        }
        double total = 0;
        for (int k = 1; k < path.size(); k++) {
            total += horizontal(path.get(k - 1), path.get(k));
        }
        double want = total * u;
        for (int k = 1; k < path.size(); k++) {
            double seg = horizontal(path.get(k - 1), path.get(k));
            if (want <= seg || k == path.size() - 1) {
                return path.get(k - 1).lerp(path.get(k), seg < 1.0E-6 ? 1.0 : Math.min(1.0, want / seg));
            }
            want -= seg;
        }
        return path.get(path.size() - 1);
    }

    private static double horizontal(Vec3 a, Vec3 b) {
        double dx = b.x - a.x;
        double dz = b.z - a.z;
        return Math.sqrt(dx * dx + dz * dz);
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
            drawLine(level, marker, mob.position(), aim(level, 0, dashes.get(0), target, tick));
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
                mob.telemetry().damageDealt(damage, mob.telemetryPrefix());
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
