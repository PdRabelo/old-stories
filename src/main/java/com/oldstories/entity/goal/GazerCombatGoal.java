package com.oldstories.entity.goal;

import java.util.EnumSet;

import com.oldstories.entity.GeoRpgMob;
import com.oldstories.mob.MobDefinition;

import net.minecraft.util.Mth;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.goal.Goal;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.phys.Vec3;

/**
 * Luta de um voador que atira de longe ("flight.combat.ranged"; ver {@link MobDefinition.Standoff}). Em vez de
 * investir, mantém distância: recua se o alvo chega perto, aproxima-se se ele foge e, no meio, circula devagar,
 * sempre olhando para ele. Quando o intervalo entre golpes acaba, ataca com o que alcançar daqui (de perto, os
 * golpes corpo a corpo; de longe, os raios). Sem linha de visão, vai até o alvo pelo navegador.
 */
public class GazerCombatGoal extends Goal {
    private static final int PATH_RECALC_TICKS = 10;
    /** Graus por tick para virar o corpo para o alvo entre um golpe e outro. */
    private static final float IDLE_TURN_SPEED = 9F;
    /** Quanto além da distância mínima ele vai ao recuar, para não ficar na borda. */
    private static final double RETREAT_MARGIN = 1.5;

    private final GeoRpgMob mob;
    private final MobDefinition.Flight.Combat combat;
    private final MobDefinition.Standoff standoff;
    private int direction = 1;
    private int ticks;

    public GazerCombatGoal(GeoRpgMob mob, MobDefinition.Flight.Combat combat, MobDefinition.Standoff standoff) {
        this.mob = mob;
        this.combat = combat;
        this.standoff = standoff;
        setFlags(EnumSet.of(Flag.MOVE, Flag.LOOK));
    }

    @Override
    public boolean canUse() {
        LivingEntity target = mob.getTarget();
        if (target == null || !target.isAlive() || mob.isReturningHome() || mob.isReturningToPerch()) {
            return false;
        }
        return !(target instanceof Player player) || (!player.isCreative() && !player.isSpectator());
    }

    @Override
    public boolean canContinueToUse() {
        return mob.isAttacking() || canUse();
    }

    @Override
    public boolean requiresUpdateEveryTick() {
        return true;
    }

    @Override
    public void start() {
        direction = mob.getRandom().nextBoolean() ? 1 : -1;
        mob.setAggressive(true);
        mob.setFacingLocked(true);
    }

    @Override
    public void stop() {
        mob.getNavigation().stop();
        mob.setAggressive(false);
        mob.setFacingLocked(false);
    }

    @Override
    public void tick() {
        LivingEntity target = mob.getTarget();
        if (target == null) {
            return;
        }
        ticks++;
        // Com o feixe ligado (ou com a mira já travada) a cabeça segue o corpo: no cliente o corpo copia a cabeça
        // durante um ataque, então olhar para o alvo aqui desviaria o olho do feixe.
        if (!mob.isAttacking() || mob.isWindingUp()) {
            mob.getLookControl().setLookAt(target, 30F, 30F);
        }
        if (mob.isTransitioning()) {
            mob.getNavigation().stop();
            mob.turnTowards(target, IDLE_TURN_SPEED);
            return;
        }
        if (mob.isAttacking()) {
            if (mob.isWindingUp()) {
                mob.faceTarget(target);
            }
            return;
        }
        mob.turnTowards(target, IDLE_TURN_SPEED);
        boolean sees = mob.getSensing().hasLineOfSight(target);
        if (sees && mob.canStartAttack() && mob.startAttackOrFollowUp(target)) {
            mob.getNavigation().stop();
            return;
        }
        if (!sees) {
            if (ticks % PATH_RECALC_TICKS == 0 || mob.getNavigation().isDone()) {
                mob.getNavigation().moveTo(target, combat.engageSpeed());
            }
            return;
        }
        keepDistance(target);
    }

    private void keepDistance(LivingEntity target) {
        double dx = mob.getX() - target.getX();
        double dz = mob.getZ() - target.getZ();
        double distance = Math.sqrt(dx * dx + dz * dz);
        double angle = distance < 1.0E-3 ? mob.getRandom().nextDouble() * Math.PI * 2 : Math.atan2(dz, dx);
        // Encostou numa parede (ou sorteou a troca): inverte o sentido do giro.
        if (mob.horizontalCollision && ticks % PATH_RECALC_TICKS == 0
                || mob.getRandom().nextInt(standoff.strafeTicks()) == 0) {
            direction = -direction;
        }
        double radius;
        double speed;
        if (distance < standoff.minDistance()) {
            // recua em diagonal: em linha reta encalharia na primeira parede
            radius = standoff.minDistance() + RETREAT_MARGIN;
            speed = combat.engageSpeed();
            angle += direction * 0.35;
        } else if (distance > standoff.maxDistance()) {
            radius = standoff.maxDistance() - 1;
            speed = combat.engageSpeed();
        } else {
            radius = Mth.clamp(distance, standoff.minDistance(), standoff.maxDistance());
            speed = combat.orbitSpeed();
            angle += direction * 0.5;
        }
        Vec3 point = new Vec3(target.getX() + Math.cos(angle) * radius,
                target.getY() + mob.getFlight().combatHeight(), target.getZ() + Math.sin(angle) * radius);
        mob.getNavigation().stop();
        mob.getMoveControl().setWantedPosition(point.x, point.y, point.z, speed);
    }
}
