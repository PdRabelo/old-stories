package com.oldstories.entity.goal;

import java.util.ArrayList;
import java.util.List;

import com.oldstories.entity.GeoRpgMob;
import com.oldstories.entity.PillarFinder;
import com.oldstories.mob.BossKit;

import net.minecraft.server.level.ServerLevel;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.phys.Vec3;

/**
 * A preparação de um golpe de pilar do duelista (kit de chefe, "moves.&lt;golpe&gt;.pillar"), antes do golpe em si.
 * <ul>
 * <li>"leap" com pilar fino de topo livre: corre até ele, sobe com um salto e pula de pilar em pilar (para confundir)
 *     antes do mergulho.</li>
 * <li>"leap" sem topo livre (R3): qualquer parede ou coluna até o teto serve. Corre até ela, salta para a pedra
 *     ("hop_anim"), fica encostado nela no alto, vira para o alvo e mergulha de lá.</li>
 * <li>"ricochet": encosta de costas numa face de pedra (parede, coluna, pilar) virada para o alvo e dispara de lá. Na
 *     fase com "ricochet_hops" (a curva da IA), antes do corte ele quica de face em face: 0,35 s encostado em cada,
 *     um salto rasante até a próxima.</li>
 * </ul>
 * Sem pedra por perto, {@link #plan} devolve null e o golpe sai do chão, como está.
 */
final class PillarRoutine {
    private static final int RUN_TIMEOUT = 80;
    /** Pausa no alto, agachado, antes de cada pulo e do mergulho. */
    private static final int PERCH_TICKS = 5;
    private static final double HOP_REACH = 9.0;
    /** Altura (blocos acima do chão) em que ele encosta na parede antes do mergulho. */
    private static final double WALL_UP = 2.2;
    /** Encostado na parede: quanto tempo fica parado no ar esperando o salto do golpe (o arco solta antes). */
    private static final int WALL_HOLD = 30;
    /** Ricochete: ticks encostado em cada face e do salto rasante até a próxima. */
    private static final int BOUNCE_WALL_TICKS = 7;
    private static final int BOUNCE_FLIGHT_TICKS = 6;
    private static final double BOUNCE_HEIGHT = 0.4;
    private static final double BOUNCE_MIN = 3.0;
    private static final double BOUNCE_MAX = 9.0;
    /** Faces da mesma parede contam como uma a cada tantos blocos. */
    private static final double FACE_SPACING = 2.5;
    /** A face serve ao ricochete se aponta para o alvo pelo menos isto (cosseno). */
    private static final double FACE_TOWARD = 0.25;

    private enum Stage { RUN, CLIMB, PERCH, WALL_HOP, WALL_CLING, BOUNCE, DONE }

    private final GeoRpgMob mob;
    private final int attackIndex;
    private final BossKit.Pillar spec;
    private final List<PillarFinder.Pillar> pillars;
    private final List<PillarFinder.Face> faces;
    private final List<PillarFinder.Pillar> visited = new ArrayList<>();
    private final List<PillarFinder.Face> visitedFaces = new ArrayList<>();
    private PillarFinder.Pillar current;
    private PillarFinder.Face face;
    private int hopsLeft;
    private Stage stage = Stage.RUN;
    private int ticks;

    private PillarRoutine(GeoRpgMob mob, int attackIndex, BossKit.Pillar spec, List<PillarFinder.Pillar> pillars,
                          List<PillarFinder.Face> faces, int hops) {
        this.mob = mob;
        this.attackIndex = attackIndex;
        this.spec = spec;
        this.pillars = pillars;
        this.faces = faces;
        if (!pillars.isEmpty()) {
            this.current = pillars.get(0);
            int max = Math.min(spec.maxHops(), pillars.size() - 1);
            this.hopsLeft = max <= 0 ? 0 : mob.getRandom().nextInt(max + 1);
        } else {
            this.face = faces.get(0);
            this.hopsLeft = Math.min(hops, faces.size() - 1);
        }
    }

    static PillarRoutine plan(GeoRpgMob mob, int attackIndex, LivingEntity target) {
        BossKit kit = mob.getBossKit();
        if (kit == null || !(mob.level() instanceof ServerLevel level)) {
            return null;
        }
        String anim = mob.attackAt(attackIndex).anim();
        BossKit.Move move = kit.moves().get(anim);
        if (move == null || move.pillar().isEmpty()) {
            return null;
        }
        BossKit.Pillar spec = move.pillar().get();
        boolean ricochet = "ricochet".equals(spec.mode());
        List<PillarFinder.Pillar> found = new ArrayList<>();
        if (!ricochet) {
            found.addAll(PillarFinder.find(level, mob.position(), spec.searchRadius(), spec.minHeight()));
            found.removeIf(p -> p.center().distanceTo(target.position()) > spec.searchRadius() + 4);
        }
        List<PillarFinder.Face> faces = List.of();
        if (found.isEmpty()) {
            faces = new ArrayList<>(PillarFinder.faces(level, mob.position(), spec.searchRadius(), spec.minHeight(),
                    FACE_SPACING));
            faces.removeIf(f -> f.stand().distanceTo(target.position()) > spec.searchRadius() + 4
                    || f.stand().distanceTo(target.position()) < 2.0);
            if (ricochet) {
                // de costas para a pedra e de frente para o alvo
                faces.removeIf(f -> towardTarget(f, target.position()) < FACE_TOWARD);
            }
        }
        if (found.isEmpty() && faces.isEmpty()) {
            mob.telemetry().note(anim + ": nenhum pilar nem parede achados");
            return null;
        }
        int hops = ricochet ? mob.aiCurve().ricochetHops() : 0;
        PillarRoutine routine = new PillarRoutine(mob, attackIndex, spec, found, faces, hops);
        mob.telemetry().note(anim + (found.isEmpty() ? (ricochet ? ": ricochete em parede" : ": salto pela parede")
                : ": pilar achado") + (routine.hopsLeft > 0 ? " (+" + routine.hopsLeft + ")" : ""));
        return routine;
    }

    /** O quanto a face aponta para o alvo (cosseno entre a saída da pedra e a direção dele). */
    private static double towardTarget(PillarFinder.Face f, Vec3 target) {
        Vec3 to = target.subtract(f.stand()).multiply(1, 0, 1);
        return to.lengthSqr() < 1.0E-4 ? 1 : to.normalize().dot(f.out());
    }

    /** false = acabou (o golpe começou, ou desistiu). */
    boolean tick(LivingEntity target) {
        ticks++;
        switch (stage) {
            case RUN -> {
                Vec3 spot = approachSpot(target);
                double dx = spot.x - mob.getX();
                double dz = spot.z - mob.getZ();
                if (dx * dx + dz * dz < 1.6) {
                    mob.getNavigation().stop();
                    if (face != null) {
                        return arriveAtFace(target);
                    }
                    if ("ricochet".equals(spec.mode())) {
                        mob.turnTowards(target, 180F);
                        mob.forceAttack(target, attackIndex);
                        return false;
                    }
                    hop(current.top(), 1.2);
                    stage = Stage.CLIMB;
                    return true;
                }
                if (ticks > RUN_TIMEOUT) {
                    return false;
                }
                if (ticks % 5 == 1) {
                    mob.getNavigation().moveTo(spot.x, spot.y, spot.z, 1.3);
                }
                return true;
            }
            case CLIMB -> {
                if (mob.isArcing()) {
                    return true;
                }
                visited.add(current);
                stage = Stage.PERCH;
                ticks = 0;
                return true;
            }
            case PERCH -> {
                mob.turnTowards(target, 30F);
                if (ticks < PERCH_TICKS) {
                    return true;
                }
                PillarFinder.Pillar next = hopsLeft > 0 ? nextPillar() : null;
                if (next != null) {
                    hopsLeft--;
                    current = next;
                    hop(next.top(), 2.0);
                    stage = Stage.CLIMB;
                    return true;
                }
                mob.forceAttack(target, attackIndex);
                stage = Stage.DONE;
                return false;
            }
            case WALL_HOP -> {
                if (mob.isArcing()) {
                    return true;
                }
                // encostado na pedra, no alto: segura no ar, vira para o alvo e mergulha (o arco do golpe solta)
                mob.holdAir(WALL_HOLD);
                mob.turnTowards(target, 180F);
                stage = Stage.WALL_CLING;
                ticks = 0;
                return true;
            }
            case WALL_CLING -> {
                mob.turnTowards(target, 40F);
                if (ticks < PERCH_TICKS) {
                    return true;
                }
                mob.forceAttack(target, attackIndex);
                stage = Stage.DONE;
                return false;
            }
            case BOUNCE -> {
                if (mob.isArcing()) {
                    return true;
                }
                if (ticks == 1) {
                    // chegou a uma face: encosta (o começo do ricochete é a pose na pedra) e olha para a próxima
                    mob.playAction(mob.attackAt(attackIndex).anim(), BOUNCE_WALL_TICKS + BOUNCE_FLIGHT_TICKS);
                }
                PillarFinder.Face next = hopsLeft > 0 ? nextFace(target) : null;
                if (next == null) {
                    mob.turnTowards(target, 180F);
                    mob.forceAttack(target, attackIndex);
                    stage = Stage.DONE;
                    return false;
                }
                face(next.stand());
                if (ticks < BOUNCE_WALL_TICKS) {
                    return true;
                }
                hopsLeft--;
                visitedFaces.add(face);
                face = next;
                mob.startArc(next.stand(), BOUNCE_FLIGHT_TICKS, BOUNCE_HEIGHT);
                ticks = 0;
                return true;
            }
            default -> {
                return false;
            }
        }
    }

    /** Chegou ao pé da face: no salto, pula para a pedra; no ricochete, encosta e quica (ou já dispara). */
    private boolean arriveAtFace(LivingEntity target) {
        if ("ricochet".equals(spec.mode())) {
            if (hopsLeft <= 0) {
                mob.turnTowards(target, 180F);
                mob.forceAttack(target, attackIndex);
                return false;
            }
            stage = Stage.BOUNCE;
            ticks = 0;
            return true;
        }
        // de frente para a pedra, salta para o alto dela
        face(face.stand().subtract(face.out()));
        mob.playAction(spec.hopAnim(), spec.hopTicks());
        spec.hopSound().ifPresent(sound -> sound.play(mob.level(), mob));
        mob.startArc(face.onWall(WALL_UP, mob.getBbWidth() * 0.5), spec.hopTicks(), 0.6);
        stage = Stage.WALL_HOP;
        ticks = 0;
        return true;
    }

    /**
     * Ao pé do pilar: no "leap", do lado de onde ele vem; no "ricochet", do lado do alvo (de costas para a pedra). Numa
     * face de parede: o ponto encostado nela.
     */
    private Vec3 approachSpot(LivingEntity target) {
        if (face != null) {
            return face.stand();
        }
        Vec3 c = new Vec3(current.center().x, current.base().getY(), current.center().z);
        Vec3 toward = ("ricochet".equals(spec.mode()) ? target.position() : mob.position()).subtract(c).multiply(1, 0, 1);
        toward = toward.lengthSqr() < 1.0E-4 ? new Vec3(1, 0, 0) : toward.normalize();
        return c.add(toward.scale(1.0 + mob.getBbWidth() * 0.5));
    }

    private void hop(Vec3 to, double height) {
        mob.playAction(spec.hopAnim(), spec.hopTicks());
        spec.hopSound().ifPresent(sound -> sound.play(mob.level(), mob));
        mob.startArc(to, spec.hopTicks(), height);
    }

    /** Vira o corpo inteiro para o ponto (sem limite de giro). */
    private void face(Vec3 at) {
        double dx = at.x - mob.getX();
        double dz = at.z - mob.getZ();
        if (dx * dx + dz * dz < 1.0E-4) {
            return;
        }
        float yaw = (float) (Mth.atan2(dz, dx) * Mth.RAD_TO_DEG) - 90F;
        mob.setYRot(yaw);
        mob.setYBodyRot(yaw);
        mob.setYHeadRot(yaw);
    }

    private PillarFinder.Pillar nextPillar() {
        PillarFinder.Pillar best = null;
        for (PillarFinder.Pillar p : pillars) {
            if (visited.contains(p) || p.center().distanceTo(current.center()) > HOP_REACH) {
                continue;
            }
            if (best == null || mob.getRandom().nextBoolean()) {
                best = p;
            }
        }
        return best;
    }

    /**
     * A próxima face do ricochete: a {@link #BOUNCE_MIN}..{@link #BOUNCE_MAX} blocos desta, virada para o alvo, não
     * visitada; de preferência do outro lado do alvo (o salto cruza a frente dele).
     */
    private PillarFinder.Face nextFace(LivingEntity target) {
        Vec3 t = target.position();
        Vec3 side = face.stand().subtract(t).multiply(1, 0, 1);
        PillarFinder.Face best = null;
        double bestScore = -1;
        for (PillarFinder.Face f : faces) {
            if (f == face || visitedFaces.contains(f)) {
                continue;
            }
            double d = f.stand().distanceTo(face.stand());
            if (d < BOUNCE_MIN || d > BOUNCE_MAX || towardTarget(f, t) < FACE_TOWARD
                    || !mob.arcClear(mob.position(), f.stand(), BOUNCE_HEIGHT)) {
                continue;
            }
            Vec3 other = f.stand().subtract(t).multiply(1, 0, 1);
            double cross = side.lengthSqr() < 1.0E-4 || other.lengthSqr() < 1.0E-4 ? 0
                    : -side.normalize().dot(other.normalize());           // 1 = do lado oposto do alvo
            double score = cross + mob.getRandom().nextDouble() * 0.5;
            if (score > bestScore) {
                bestScore = score;
                best = f;
            }
        }
        return best;
    }
}
