package com.oldstories.entity.goal;

import java.util.ArrayList;
import java.util.List;

import com.oldstories.entity.GeoRpgMob;
import com.oldstories.entity.PillarFinder;
import com.oldstories.mob.BossKit;

import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.phys.Vec3;

/**
 * A preparação de um golpe de pilar do duelista (kit de chefe, "moves.&lt;golpe&gt;.pillar"), antes do golpe em si:
 * corre até o pilar; no "leap" sobe nele com um salto e pula de pilar em pilar (para confundir) antes do mergulho; no
 * "ricochet" encosta de costas no pilar, do lado do alvo. Então começa o golpe (que mergulha ou dispara de lá).
 * Sem pilar por perto, {@link #plan} devolve null e o golpe sai do chão, como está.
 */
final class PillarRoutine {
    private static final int RUN_TIMEOUT = 80;
    /** Pausa no alto, agachado, antes de cada pulo e do mergulho. */
    private static final int PERCH_TICKS = 5;
    private static final double HOP_REACH = 9.0;

    private enum Stage { RUN, CLIMB, PERCH, DONE }

    private final GeoRpgMob mob;
    private final int attackIndex;
    private final BossKit.Pillar spec;
    private final List<PillarFinder.Pillar> pillars;
    private final List<PillarFinder.Pillar> visited = new ArrayList<>();
    private PillarFinder.Pillar current;
    private int hopsLeft;
    private Stage stage = Stage.RUN;
    private int ticks;

    private PillarRoutine(GeoRpgMob mob, int attackIndex, BossKit.Pillar spec, List<PillarFinder.Pillar> pillars) {
        this.mob = mob;
        this.attackIndex = attackIndex;
        this.spec = spec;
        this.pillars = pillars;
        this.current = pillars.get(0);
        int max = Math.min(spec.maxHops(), pillars.size() - 1);
        this.hopsLeft = max <= 0 ? 0 : mob.getRandom().nextInt(max + 1);
    }

    static PillarRoutine plan(GeoRpgMob mob, int attackIndex, LivingEntity target) {
        BossKit kit = mob.getBossKit();
        if (kit == null || !(mob.level() instanceof ServerLevel level)) {
            return null;
        }
        BossKit.Move move = kit.moves().get(mob.attackAt(attackIndex).anim());
        if (move == null || move.pillar().isEmpty()) {
            return null;
        }
        BossKit.Pillar spec = move.pillar().get();
        List<PillarFinder.Pillar> found = new ArrayList<>(PillarFinder.find(level, mob.position(), spec.searchRadius(),
                spec.minHeight()));
        found.removeIf(p -> p.center().distanceTo(target.position()) > spec.searchRadius() + 4);
        if (found.isEmpty()) {
            // telemetria: o golpe sai do chão (o caso do primeiro teste: pilar de salão vai até o teto)
            mob.telemetry().note(mob.attackAt(attackIndex).anim() + ": nenhum pilar achado");
        }
        return found.isEmpty() ? null : new PillarRoutine(mob, attackIndex, spec, found);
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
                    if ("ricochet".equals(spec.mode())) {
                        mob.turnTowards(target, 180F);
                        mob.forceAttack(target, attackIndex);
                        return false;
                    }
                    hop(current, 1.2);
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
                    hop(next, 2.0);
                    stage = Stage.CLIMB;
                    return true;
                }
                mob.forceAttack(target, attackIndex);
                stage = Stage.DONE;
                return false;
            }
            default -> {
                return false;
            }
        }
    }

    /** Ao pé do pilar: no "leap", do lado de onde ele vem; no "ricochet", do lado do alvo (de costas para a pedra). */
    private Vec3 approachSpot(LivingEntity target) {
        Vec3 c = new Vec3(current.center().x, current.base().getY(), current.center().z);
        Vec3 toward = ("ricochet".equals(spec.mode()) ? target.position() : mob.position()).subtract(c).multiply(1, 0, 1);
        toward = toward.lengthSqr() < 1.0E-4 ? new Vec3(1, 0, 0) : toward.normalize();
        return c.add(toward.scale(1.0 + mob.getBbWidth() * 0.5));
    }

    private void hop(PillarFinder.Pillar to, double height) {
        mob.playAction(spec.hopAnim(), spec.hopTicks());
        spec.hopSound().ifPresent(sound -> sound.play(mob.level(), mob));
        mob.startArc(to.top(), spec.hopTicks(), height);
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
}
