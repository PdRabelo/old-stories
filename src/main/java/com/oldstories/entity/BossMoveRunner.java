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

    /** Efeitos presos (a osso, ao mob, ao alvo) tocados neste golpe e que param se ele for largado: quem e qual. */
    private final List<net.minecraft.world.entity.Entity> heldBy = new ArrayList<>();
    private final List<net.minecraft.resources.ResourceLocation> heldFx = new ArrayList<>();
    /** A linha de cada passo já ganhou o efeito V2 do "line_marker" (uma vez por passo). */
    private boolean[] markedFx = new boolean[0];
    /** A linha de cada passo já foi contada ao laboratório. */
    private boolean[] labMarked = new boolean[0];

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
        markedFx = new boolean[n];
        labMarked = new boolean[n];
        paths = new ArrayList<>(java.util.Collections.nCopies(n, (List<Vec3>) null));
        heldBy.clear();
        heldFx.clear();
    }

    public void end() {
        end(false);
    }

    /**
     * Fim do golpe. {@code early}: largado antes do fim (finta, atordoado, troca de fase): os efeitos presos com
     * "cancel" param na hora (o rastro da espada não continua num golpe que não aconteceu).
     */
    public void end(boolean early) {
        if (early) {
            for (int k = 0; k < heldBy.size(); k++) {
                net.minecraft.world.entity.Entity e = heldBy.get(k);
                if (e != null && !e.isRemoved()) {
                    com.oldstories.fx.FxNet.release(e, heldFx.get(k), true);
                }
            }
        }
        heldBy.clear();
        heldFx.clear();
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

    /** O tick do golpe em curso (para a mira das âncoras de linha). */
    private int nowTick;

    public void tick(ServerLevel level, int tick, LivingEntity target, float damageMul) {
        if (move == null) {
            return;
        }
        nowTick = tick;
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
        for (BossKit.FxCue cue : move.fx()) {
            if (cue.tick() == tick) {
                playCue(level, cue, target);
            }
        }
    }

    // --- a linha do tempo de efeitos V2 (R5) ---

    /** Toca um efeito da linha do tempo do golpe na âncora dele (também o aparo da guarda, fora de golpe). */
    public void playCue(ServerLevel level, BossKit.FxCue cue, LivingEntity target) {
        net.minecraft.resources.ResourceLocation id = cue.idFor(mob.bossPhaseNumber());
        Vec3 fwd = cueDir(cue, target);
        switch (cue.anchor()) {
            case "bone" -> {
                com.oldstories.fx.FxNet.playOnBone(level, id, mob, cue.bone(), cue.offsetVec(), fwd, cue.radius(),
                        cue.tether() ? target : null);
                hold(cue, mob, id);
            }
            case "line" -> {
                Vec3[] line = lineOf(cue.dash(), target, level);
                if (line != null) {
                    playAlong(level, id, line[0], line[1], cue.spacing(), cue.radius(), 0F, 0);
                }
            }
            case "target" -> {
                if (target == null) {
                    return;
                }
                Vec3 at = target.position().add(local(fwd, cue.offsetVec()));
                if (cue.follows()) {
                    com.oldstories.fx.FxNet.play(level, id, at, fwd, cue.radius(), target, mob, List.of());
                    hold(cue, target, id);
                } else {
                    com.oldstories.fx.FxNet.play(level, id, at, fwd, cue.radius(), null, mob, List.of());
                }
            }
            case "aim", "landing" -> {
                Vec3 base;
                if (cue.anchor().equals("landing") && leapLanding != null) {
                    base = leapLanding;
                } else if (target != null && mob.currentAttack() != null) {
                    base = mob.aimPoint(target, Math.max(0, mob.currentAttack().hitTickAfter(cue.tick()) - cue.tick()));
                } else {
                    base = mob.position().add(facing().scale(3));
                }
                com.oldstories.fx.FxNet.play(level, id, base.add(local(fwd, cue.offsetVec())), fwd, cue.radius(), null,
                        mob, List.of());
            }
            default -> {                                  // "mob"
                Vec3 at = mob.position().add(local(fwd, cue.offsetVec()));
                if (cue.follows()) {
                    com.oldstories.fx.FxNet.play(level, id, at, fwd, cue.radius(), mob, mob, List.of());
                    hold(cue, mob, id);
                } else {
                    com.oldstories.fx.FxNet.play(level, id, at, fwd, cue.radius(), null, mob, List.of());
                }
            }
        }
    }

    private void hold(BossKit.FxCue cue, net.minecraft.world.entity.Entity by, net.minecraft.resources.ResourceLocation id) {
        if (cue.cancel() && (cue.follows() || cue.anchor().equals("bone"))) {
            heldBy.add(by);
            heldFx.add(id);
        }
    }

    /** A frente do efeito: para onde ele olha, para o alvo, ou o sentido do passo. */
    private Vec3 cueDir(BossKit.FxCue cue, LivingEntity target) {
        if (cue.dir().equals("target") && target != null) {
            Vec3 d = target.position().subtract(mob.position()).multiply(1, 0, 1);
            if (d.lengthSqr() > 1.0E-4) {
                return d.normalize();
            }
        }
        if (cue.dir().equals("line")) {
            Vec3[] line = lineOf(cue.dash(), target, null);
            if (line != null) {
                Vec3 d = line[1].subtract(line[0]).multiply(1, 0, 1);
                if (d.lengthSqr() > 1.0E-4) {
                    return d.normalize();
                }
            }
        }
        return facing();
    }

    /** [frente, cima, direita] na base da frente {@code fwd}. */
    private static Vec3 local(Vec3 fwd, Vec3 o) {
        if (o.lengthSqr() == 0) {
            return Vec3.ZERO;
        }
        Vec3 right = new Vec3(-fwd.z, 0, fwd.x);
        return fwd.scale(o.x).add(0, o.y, 0).add(right.scale(o.z));
    }

    /**
     * A linha do passo {@code i}: onde começou (ou onde ele está) até onde terminou (ou o destino travado). Sem
     * nada travado ainda e com {@code level}, a mira de agora; null se não há passo.
     */
    private Vec3[] lineOf(int i, LivingEntity target, ServerLevel level) {
        if (i >= dashes.size()) {
            return null;
        }
        Vec3 a = startedAt[i] != null ? startedAt[i] : (i == 0 ? mob.position() : lockedEnd[i - 1]);
        Vec3 b = endedAt[i] != null ? endedAt[i] : lockedEnd[i];
        if (a == null) {
            return null;
        }
        if (b == null) {
            if (level == null || target == null) {
                return null;
            }
            b = aim(level, i, dashes.get(i), target, nowTick);
        }
        return new Vec3[] {a, b};
    }

    /**
     * Um efeito de trecho a cada {@code spacing} blocos de a até b, virado no sentido da linha, no meio de cada
     * trecho; com {@code delay} > 0, um trecho depois do outro (ticks por trecho), pela fila dos perigos.
     */
    private void playAlong(ServerLevel level, net.minecraft.resources.ResourceLocation id, Vec3 a, Vec3 b,
                           float spacing, float radius, float delay, int age) {
        Vec3 d = b.subtract(a);
        double len = d.horizontalDistance();
        Vec3 dir = len < 1.0E-3 ? facing() : new Vec3(d.x / len, 0, d.z / len);
        int n = Math.max(1, Math.min(com.oldstories.network.FxPlayPayload.MAX_SOURCES, (int) Math.ceil(len / spacing)));
        for (int k = 0; k < n; k++) {
            Vec3 p = a.add(d.scale((k + 0.5) / n));
            int wait = Math.round(k * delay);
            if (wait <= 0) {
                com.oldstories.fx.FxNet.play(level, id, p, dir, radius, null, mob, List.of(), age);
            } else {
                mob.getHazards().playLater(id, p, dir, radius, wait);
            }
        }
    }

    /** Um efeito só para a linha inteira, na ponta {@code a}: vão no pacote os pontos dela, e as malhas com {@code tether} chegam em {@code b}. */
    private void playWhole(ServerLevel level, net.minecraft.resources.ResourceLocation id, Vec3 a, Vec3 b) {
        Vec3 d = b.subtract(a);
        double len = d.horizontalDistance();
        if (len < 0.5) {
            return;
        }
        int n = Mth.clamp((int) Math.ceil(len * 2), 2, com.oldstories.network.FxPlayPayload.MAX_SOURCES) - 1;
        List<Vec3> points = new ArrayList<>(n + 1);
        for (int k = 0; k <= n; k++) {
            points.add(a.add(d.scale(k / (double) n)));
        }
        com.oldstories.fx.FxNet.play(level, id, a, new Vec3(d.x / len, 0, d.z / len), 0F, null, mob, points);
    }

    // --- salto em arco ---

    /** De quanto em quanto (blocos) o ponto de queda recua até achar um lugar livre, e até onde procura o chão embaixo. */
    private static final double LANDING_STEP = 0.5;
    private static final double LANDING_DROP = 8.0;
    /** As alturas de arco que ele tenta, em fração da pedida: embaixo de um teto o salto sai mais rente. */
    private static final double[] ARC_HEIGHTS = {1.0, 0.6, 0.25};

    private Vec3 leapLanding;

    private void tickLeap(ServerLevel level, BossKit.Leap leap, int tick, LivingEntity target) {
        if (tick == leap.lockTick() || (tick == leap.startTick() && leapLanding == null)) {
            // o ponto que a mira pede pode cair dentro de uma parede ou atrás de um pilar: o salto para antes
            leapLanding = clearLanding(level, mob.position(), landingNear(level, target, leap.landTick() - tick), leap.height());
            if (mob.currentAttack() != null) {
                com.oldstories.lab.LabTap.leapAimed(mob, mob.telemetryPrefix() + mob.currentAttack().anim(), leapLanding,
                        leap.landTick() - tick);
            }
        }
        if (tick == leap.startTick() && leapLanding != null) {
            mob.startArc(leapLanding, Math.max(1, leap.landTick() - leap.startTick()),
                    clearHeight(level, mob.position(), leapLanding, leap.height()));
        }
        if (tick == leap.landTick()) {
            leapLanding = null;
            leap.landFx().ifPresent(fx -> {
                float yaw = mob.getYRot() * Mth.DEG_TO_RAD;
                com.oldstories.fx.FxNet.play(level, BossKit.fxId(fx, mob.bossPhaseNumber()), mob.position(),
                        new Vec3(-Mth.sin(yaw), 0, Mth.cos(yaw)));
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

    /**
     * O ponto de queda mais perto de {@code to}, na reta de volta até {@code from}, onde ele cabe de pé e até onde o
     * arco voa sem bater em nada. Sem isto ele atravessava a parede do salão e ficava preso do lado de fora.
     */
    private Vec3 clearLanding(ServerLevel level, Vec3 from, Vec3 to, double height) {
        double len = horizontal(from, to);
        for (double back = 0; back < len; back += LANDING_STEP) {
            double u = 1 - back / len;
            Double y = floorBelow(level, from.x + (to.x - from.x) * u, to.y, from.z + (to.z - from.z) * u);
            if (y == null) {
                continue;
            }
            Vec3 at = new Vec3(from.x + (to.x - from.x) * u, y, from.z + (to.z - from.z) * u);
            if (clearHeight(level, from, at, height) >= 0) {
                return at;
            }
        }
        Double under = floorBelow(level, from.x, from.y, from.z);         // nada serve à frente: cai onde está
        return under == null ? from : new Vec3(from.x, under, from.z);
    }

    /** O chão em (x, z) de {@code y} para baixo (o alvo pode estar no ar ou em cima de um degrau); null = é parede ou abismo. */
    private Double floorBelow(ServerLevel level, double x, double y, double z) {
        EntityDimensions dims = mob.getDimensions(mob.getPose());
        for (double drop = 0; drop <= LANDING_DROP; drop += MAX_DROP) {
            Double floor = groundY(level, x, y - drop, z);
            if (floor != null) {
                return floor;
            }
            if (!level.noCollision(mob, dims.makeBoundingBox(x, y - drop, z))) {
                return null;
            }
        }
        return null;
    }

    /** A altura do arco de {@code from} a {@code to} que passa livre (a pedida, ou mais baixa sob um teto); -1 = nenhuma. */
    private double clearHeight(ServerLevel level, Vec3 from, Vec3 to, double height) {
        for (double part : ARC_HEIGHTS) {
            if (mob.arcClear(from, to, height * part)) {
                return height * part;
            }
        }
        return -1;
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
            Vec3 from = startedAt[i];
            Vec3 to = lockedEnd[i];
            dash.airFx().ifPresent(fx -> playWhole(level, BossKit.fxId(fx, mob.bossPhaseNumber()), from, to));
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
                if (com.oldstories.lab.LabTap.active() && !labMarked[i] && mob.currentAttack() != null) {
                    labMarked[i] = true;
                    tellLab(i, a, b, tick);
                }
                if (marker.fx().isPresent()) {
                    // V2: o risco nasce uma vez, quando a linha trava; o próprio efeito dura até o corte
                    if (!markedFx[i]) {
                        markedFx[i] = true;
                        int age = marker.fxTicks() <= 0 ? 0 : Math.max(0, marker.fxTicks() - (dangerTick(i, dashes.get(i)) - tick));
                        playAlong(level, BossKit.fxId(marker.fx().get(), mob.bossPhaseNumber()), a, b,
                                marker.fxSpacing(), 0F, 0F, age);
                    }
                } else {
                    drawLine(level, marker, a, b);
                }
                drewLocked = true;
            }
        }
        // O primeiro passo ainda não travou: a linha segue o alvo (aviso de que vem um passo, sem dizer onde termina)
        if (!drewLocked && target != null) {
            drawLine(level, marker, mob.position(), aim(level, 0, dashes.get(0), target, tick));
        }
    }

    /** O laboratório: o bot vê o risco no chão como o jogador vê. */
    private void tellLab(int i, Vec3 a, Vec3 b, int tick) {
        for (BossKit.LineHit hit : move.lineHits()) {
            if (hit.dash() == i && hit.tick() > tick) {
                com.oldstories.lab.LabTap.lineMarked(mob, mob.telemetryPrefix() + mob.currentAttack().anim() + "~linha"
                        + (i + 1), a, b, hit.width() * 0.5, hit.tick() - tick);
            }
        }
    }

    private void drawLine(ServerLevel level, BossKit.LineMarker marker, Vec3 a, Vec3 b) {
        if (marker.particle().isEmpty()) {
            return;
        }
        Vec3 d = b.subtract(a);
        double len = d.horizontalDistance();
        int n = Math.max(1, (int) Math.ceil(len / marker.spacing()));
        for (int k = 0; k <= n; k++) {
            Vec3 p = a.add(d.scale(k / (double) n));
            level.sendParticles(marker.particle().get(), p.x, p.y + 0.08, p.z, 1, 0.03, 0, 0.03, 0);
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
            boolean landed = mob.hurtVictim(player, source, damage);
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
            String key = mob.telemetryPrefix() + mob.currentAttack().anim() + "/linha" + (i + 1);
            double miss = target == null ? 0 : Math.max(0, distanceToSegment(target.position(), a, b) - half);
            mob.telemetry().strike(key, outcome, miss);
            com.oldstories.lab.LabTap.impact(mob, key, outcome, miss, target);
        }
        hit.sound().ifPresent(sound -> level.playSound(null, (a.x + b.x) / 2, a.y, (a.z + b.z) / 2,
                sound.sound(), net.minecraft.sounds.SoundSource.HOSTILE, sound.volume(), sound.pitch()));
        // o corte acende na linha inteira
        hit.airFx().ifPresent(fx -> playWhole(level, BossKit.fxId(fx, mob.bossPhaseNumber()), a, b));
        if (hit.fx().isPresent()) {
            playAlong(level, BossKit.fxId(hit.fx().get(), mob.bossPhaseNumber()), a, b, hit.fxSpacing(), 0F,
                    hit.fxDelay(), 0);
            return;
        }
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
