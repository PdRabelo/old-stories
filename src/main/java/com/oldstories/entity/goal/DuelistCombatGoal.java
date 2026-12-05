package com.oldstories.entity.goal;

import java.util.EnumSet;

import com.oldstories.entity.GeoRpgMob;
import com.oldstories.entity.control.DuelMoveControl;
import com.oldstories.mob.BossKit;

import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.phys.Vec3;

/**
 * Luta de duelista no chão (kit de chefe, "boss.duel"). Fora do golpe ele não vem em linha reta: mantém de
 * min_distance a max_distance blocos do alvo andando de lado, sempre de frente para ele, e troca de lado de tempos
 * em tempos. Quando a recarga acaba, escolhe o golpe (o primeiro da fase nova vem antes do sorteio) e fecha a
 * distância até ele alcançar. Apanhou várias vezes seguidas: salta para trás.
 *
 * O golpe em si (telegrafia, passos-relâmpago, cortes) é do {@link GeoRpgMob}; aqui só se decide quando e onde.
 */
public class DuelistCombatGoal extends LeashedMeleeAttackGoal {
    /** Muito longe: corre até o alvo em vez de rodear. */
    private static final double CHASE_EXTRA = 4.0;
    /** Desiste de fechar a distância para um golpe depois disto (o alvo fugiu, o caminho não existe). */
    private static final int APPROACH_TIMEOUT = 80;

    private final GeoRpgMob mob;
    private final BossKit.Duel duel;
    private final double chaseSpeed;
    private int planned = -1;
    private int approachTicks;
    private int strafeTicks;
    private int strafeLeft;
    private float strafeSide = 1F;
    private int backstepTicks;
    private int strafeAnimTicks;
    private String strafeAnim = "";
    private PillarRoutine routine;

    public DuelistCombatGoal(GeoRpgMob mob, double chaseSpeed, BossKit.Duel duel) {
        super(mob, chaseSpeed);
        this.mob = mob;
        this.duel = duel;
        this.chaseSpeed = chaseSpeed;
        setFlags(EnumSet.of(Flag.MOVE, Flag.LOOK));
    }

    @Override
    public void start() {
        super.start();
        planned = -1;
        strafeLeft = 0;
        backstepTicks = 0;
    }

    @Override
    public void stop() {
        super.stop();
        stopStrafe();
        routine = null;
    }

    @Override
    public boolean canContinueToUse() {
        return mob.isAttacking() || super.canContinueToUse();
    }

    @Override
    public boolean requiresUpdateEveryTick() {
        return true;
    }

    @Override
    public void tick() {
        LivingEntity target = mob.getTarget();
        if (target == null) {
            return;
        }
        if (mob.isAttacking()) {
            stopStrafe();
            mob.getNavigation().stop();
            if (mob.isWindingUp() && !mob.isDashing()) {
                mob.faceTarget(target);
            }
            return;
        }
        if (mob.isTransitioning() || mob.isHoldingStill() || mob.isArcing() || mob.isGuardBroken()) {
            stopStrafe();
            mob.getNavigation().stop();
            return;
        }
        mob.getLookControl().setLookAt(target, 30F, 30F);
        if (mob.isGuarding()) {
            stopStrafe();
            mob.getNavigation().stop();
            mob.turnTowards(target, 25F);
            return;
        }
        if (routine != null) {
            mob.setAiState("rotina de pilar");
            if (!routine.tick(target)) {
                routine = null;
                planned = -1;
            }
            return;
        }
        if (backstepTicks > 0) {
            backstepTicks--;
            mob.setAiState("salto para trás");
            return;
        }
        double dist = horizontalDistance(target);
        if (dist < duel.minDistance() + 1.5 && mob.consumeBackstep(duel)) {
            mob.telemetry().note("salto para trás");
            backstep(target);
            return;
        }
        // entre um golpe e outro, perto: às vezes entra na guarda
        if (!mob.canStartAttack() && dist < guardRange() && mob.canGuard()
                && mob.getRandom().nextFloat() < guardChance() / 20F) {
            stopStrafe();
            mob.startGuard();
            return;
        }
        if (mob.canStartAttack()) {
            if (planned < 0) {
                planned = mob.planAttack();
                approachTicks = 0;
                if (planned >= 0) {
                    routine = PillarRoutine.plan(mob, planned, target);
                    if (routine != null) {
                        stopStrafe();
                        return;
                    }
                }
            }
            if (planned >= 0) {
                if (mob.attackAt(planned).inRange(mob.attackGap(target)) && mob.getSensing().hasLineOfSight(target)) {
                    stopStrafe();
                    mob.getNavigation().stop();
                    mob.startAttack(target, planned);
                    planned = -1;
                    return;
                }
                if (++approachTicks > APPROACH_TIMEOUT) {
                    mob.telemetry().note("desistiu de fechar para " + mob.attackAt(planned).anim());
                    planned = -1;
                } else if (mob.attackGap(target) > mob.attackAt(planned).maxRange()) {
                    // longe demais para este golpe: fecha a distância correndo
                    stopStrafe();
                    mob.setAiState("fechando para " + mob.attackAt(planned).anim());
                    mob.getNavigation().moveTo(target, chaseSpeed);
                    return;
                }
            }
        }
        if (dist > duel.maxDistance() + CHASE_EXTRA || !mob.getSensing().hasLineOfSight(target)) {
            stopStrafe();
            mob.setAiState(mob.getSensing().hasLineOfSight(target) ? "perseguindo" : "perseguindo (sem visão)");
            mob.getNavigation().moveTo(target, chaseSpeed);
            return;
        }
        mob.setAiState(planned >= 0 ? "rodeando, quer " + mob.attackAt(planned).anim() : "rodeando");
        strafe(target, dist);
    }

    /** Rodeia o alvo de lado, corrigindo a distância. */
    private void strafe(LivingEntity target, double dist) {
        mob.getNavigation().stop();
        if (--strafeLeft <= 0) {
            strafeSide = mob.getRandom().nextBoolean() ? 1F : -1F;
            strafeLeft = duel.strafeTicksMin()
                    + mob.getRandom().nextInt(Math.max(1, duel.strafeTicksMax() - duel.strafeTicksMin() + 1));
        }
        float forward = dist > duel.maxDistance() ? 0.6F : dist < duel.minDistance() ? -0.6F : 0F;
        if (mob.getMoveControl() instanceof DuelMoveControl duelMove) {
            duelMove.strafe(forward, strafeSide * 0.8F, duel.strafeSpeed());
        } else {
            mob.getMoveControl().strafe(forward, strafeSide * 0.8F);
        }
        mob.turnTowards(target, 20F);
        // a animação de lado (laço) é tocada como ação e renovada a cada ciclo
        String anim = strafeSide > 0 ? duel.strafeRight() : duel.strafeLeft();
        if (!anim.equals(strafeAnim) || --strafeAnimTicks <= 0) {
            strafeAnim = anim;
            strafeAnimTicks = 20;
            mob.playAction(anim, 22);
        }
    }

    private void stopStrafe() {
        if (!strafeAnim.isEmpty()) {
            mob.clearActionIf(strafeAnim);
            strafeAnim = "";
            mob.getMoveControl().strafe(0F, 0F);
            mob.setZza(0F);
            mob.setXxa(0F);
        }
    }

    private void backstep(LivingEntity target) {
        stopStrafe();
        mob.getNavigation().stop();
        Vec3 away = mob.position().subtract(target.position()).multiply(1, 0, 1);
        away = away.lengthSqr() < 1.0E-4 ? new Vec3(1, 0, 0) : away.normalize();
        mob.setDeltaMovement(away.x * duel.backstepPush(), 0.28, away.z * duel.backstepPush());
        mob.hasImpulse = true;
        mob.playAction(duel.backstepAnim(), duel.backstepTicks());
        backstepTicks = duel.backstepTicks();
        planned = -1;
    }

    private float guardRange() {
        return mob.getBossKit() == null ? 0F : mob.getBossKit().guard().map(g -> g.range()).orElse(0F);
    }

    private float guardChance() {
        return mob.getBossKit() == null ? 0F : mob.getBossKit().guard().map(g -> g.chance()).orElse(0F);
    }

    private double horizontalDistance(LivingEntity target) {
        double dx = target.getX() - mob.getX();
        double dz = target.getZ() - mob.getZ();
        return Math.sqrt(dx * dx + dz * dz);
    }
}
