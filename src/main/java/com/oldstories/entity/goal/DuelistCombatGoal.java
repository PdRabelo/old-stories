package com.oldstories.entity.goal;

import java.util.EnumSet;

import com.oldstories.entity.GeoRpgMob;
import com.oldstories.entity.control.DuelMoveControl;
import com.oldstories.mob.BossKit;

import net.minecraft.util.Mth;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.level.pathfinder.Path;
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
    /** Rodeio: a cada quantos ticks escolhe o próximo ponto, e quantos blocos de arco ele fica adiante. */
    private static final int REPATH_TICKS = 10;
    private static final double ORBIT_ARC = 2.5;
    /** Preso: andou menos que isto (blocos) por tick durante STUCK_TICKS ticks (1 s). */
    private static final double STUCK_STEP = 0.02;
    private static final int STUCK_TICKS = 20;
    /** Preso de novo dentro disto (ticks) depois de trocar de lado: pula. */
    private static final int STUCK_MEMORY = 60;
    /** O pulo para sair de onde prendeu: para cima e para o lado (blocos/tick). */
    private static final double HOP_UP = 0.5;
    private static final double HOP_SIDE = 0.25;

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
    private boolean orbiting;
    private int repathTicks;
    private int stillTicks;
    private Vec3 lastPos;
    private int stuckCount;
    private long lastStuckAt;
    private int hopTicks;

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
        if (--strafeLeft <= 0) {
            strafeSide = mob.getRandom().nextBoolean() ? 1F : -1F;
            strafeLeft = duel.strafeTicksMin()
                    + mob.getRandom().nextInt(Math.max(1, duel.strafeTicksMax() - duel.strafeTicksMin() + 1));
            repathTicks = 0;
        }
        if (mob.getMoveControl() instanceof DuelMoveControl duelMove && mob.hasSideGaits()) {
            orbit(target, dist, duelMove);
            return;
        }
        // modelo sem marchas de lado: o passo lateral cego do vanilla, com a animação tocada como ação
        mob.getNavigation().stop();
        float forward = dist > duel.maxDistance() ? 0.6F : dist < duel.minDistance() ? -0.6F : 0F;
        if (mob.getMoveControl() instanceof DuelMoveControl duelMove) {
            duelMove.strafe(forward, strafeSide * 0.8F, duel.strafeSpeed());
        } else {
            mob.getMoveControl().strafe(forward, strafeSide * 0.8F);
        }
        mob.turnTowards(target, 20F);
        String anim = strafeSide > 0 ? duel.strafeRight() : duel.strafeLeft();
        if (!anim.equals(strafeAnim) || --strafeAnimTicks <= 0) {
            strafeAnim = anim;
            strafeAnimTicks = 20;
            mob.playAction(anim, 22);
        }
    }

    /**
     * O rodeio por pontos de navegação: a cada {@link #REPATH_TICKS} (ou ao chegar) escolhe um ponto num círculo em
     * volta do alvo, um arco de {@link #ORBIT_ARC} blocos adiante no lado da vez, no raio que devolve a distância à
     * faixa min..max, e segue o caminho até lá encarando o alvo (DuelMoveControl em modo de encarar). Contorna
     * obstáculos e sobe degrau como qualquer caminho; a marcha (lado, frente, trás) vem da velocidade real no cliente.
     * Preso {@link #STUCK_TICKS} ticks: troca de lado; preso de novo logo depois: pula ("hop_anim").
     */
    private void orbit(LivingEntity target, double dist, DuelMoveControl duelMove) {
        duelMove.faceWhileMoving(target);
        orbiting = true;
        mob.turnTowards(target, 20F);
        trackStuck();
        if (hopTicks > 0) {
            hopTicks--;
            return;
        }
        if (--repathTicks > 0 && !mob.getNavigation().isDone()) {
            return;
        }
        repathTicks = REPATH_TICKS;
        double band = Math.max(0.5, (duel.maxDistance() - duel.minDistance()) * 0.25);
        double radius = Mth.clamp(dist, duel.minDistance() + band, duel.maxDistance() - band);
        double bearing = Math.atan2(mob.getZ() - target.getZ(), mob.getX() - target.getX());
        double next = bearing + strafeSide * ORBIT_ARC / Math.max(1.5, radius);
        double x = target.getX() + Math.cos(next) * radius;
        double z = target.getZ() + Math.sin(next) * radius;
        Path path = mob.getNavigation().createPath(x, target.getY(), z, 0);
        if (path == null || !mob.getNavigation().moveTo(path, duel.strafeSpeed())) {
            stuck();
        }
    }

    /** Conta os ticks parado enquanto rodeia (andou menos que {@link #STUCK_STEP} desde o tick anterior). */
    private void trackStuck() {
        Vec3 now = mob.position();
        if (lastPos != null && now.subtract(lastPos).horizontalDistanceSqr() < STUCK_STEP * STUCK_STEP) {
            if (++stillTicks >= STUCK_TICKS) {
                stillTicks = 0;
                stuck();
            }
        } else {
            stillTicks = Math.max(0, stillTicks - 2);
        }
        lastPos = now;
        if (stuckCount > 0 && mob.level().getGameTime() - lastStuckAt > STUCK_MEMORY) {
            stuckCount = 0;
        }
    }

    /** Preso: a primeira vez troca de lado; de novo logo depois, pula para sair (o degrau alto, a quina). */
    private void stuck() {
        stuckCount++;
        lastStuckAt = mob.level().getGameTime();
        repathTicks = 0;
        if (stuckCount == 1) {
            strafeSide = -strafeSide;
            mob.telemetry().note("rodeio preso: troca de lado");
            return;
        }
        stuckCount = 0;
        mob.telemetry().note("rodeio preso de novo: pulo");
        if (mob.onGround()) {
            float yaw = mob.getYRot() * Mth.DEG_TO_RAD;
            // pula de lado, para onde rodeava (a direita de quem olha é (-cos, -sin); o lado -1 é a esquerda)
            double sx = -Mth.cos(yaw) * strafeSide;
            double sz = -Mth.sin(yaw) * strafeSide;
            mob.setDeltaMovement(sx * HOP_SIDE, HOP_UP, sz * HOP_SIDE);
            mob.hasImpulse = true;
            if (!duel.hopAnim().isEmpty()) {
                mob.playAction(duel.hopAnim(), duel.hopTicks());
            }
            hopTicks = duel.hopTicks();
            mob.getNavigation().stop();
        }
    }

    private void stopStrafe() {
        if (orbiting) {
            orbiting = false;
            if (mob.getMoveControl() instanceof DuelMoveControl duelMove) {
                duelMove.faceWhileMoving(null);
            }
            mob.getNavigation().stop();
            stillTicks = 0;
            lastPos = null;
        }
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
        if (!mob.hasRootMotion(duel.backstepAnim())) {
            // sem root motion na animação: o empurrão do JSON e um pulinho
            Vec3 away = mob.position().subtract(target.position()).multiply(1, 0, 1);
            away = away.lengthSqr() < 1.0E-4 ? new Vec3(1, 0, 0) : away.normalize();
            mob.setDeltaMovement(away.x * duel.backstepPush(), 0.28, away.z * duel.backstepPush());
            mob.hasImpulse = true;
        } else {
            // a animação leva o corpo para trás: de frente para o alvo, o "trás" dela é para longe dele
            mob.faceTarget(target);
        }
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
