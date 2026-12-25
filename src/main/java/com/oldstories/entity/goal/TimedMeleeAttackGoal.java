package com.oldstories.entity.goal;

import com.oldstories.entity.GeoRpgMob;
import com.oldstories.mob.Spacing;

import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.phys.Vec3;

/**
 * Persegue o alvo como o {@link LeashedMeleeAttackGoal}, mas em vez de bater na hora começa um ataque com
 * telegrafia ({@link GeoRpgMob#startAttack}). Enquanto o ataque dura, o mob fica parado; até o
 * golpe ele gira o corpo para o alvo. O ritmo (golpe, duração, recarga, giro) vem do JSON. Com "spacing"
 * ({@link Spacing}), depois de certos golpes ele abre distância antes de voltar; com "next" no golpe ({@link
 * com.oldstories.mob.MobAttack.Link}), ele emenda o seguinte sem a recarga.
 */
public class TimedMeleeAttackGoal extends LeashedMeleeAttackGoal {
    private final GeoRpgMob mob;
    private final double speedModifier;
    /** Andando em linha reta pelos últimos passos (ver closeLastGap). */
    private boolean closingGap;

    private final Spacing spacing;
    private boolean wasAttacking;
    /** Ticks abrindo distância; -1 = não está. */
    private int spacingTicks = -1;
    private float spacingSide = 1F;
    private boolean triedOtherSide;

    public TimedMeleeAttackGoal(GeoRpgMob mob, double speedModifier, Spacing spacing) {
        super(mob, speedModifier);
        this.mob = mob;
        this.speedModifier = speedModifier;
        this.spacing = spacing;
    }

    @Override
    public void start() {
        super.start();
        wasAttacking = false;
        spacingTicks = -1;
    }

    @Override
    public void stop() {
        super.stop();
        spacingTicks = -1;
    }

    @Override
    public boolean canContinueToUse() {
        return mob.isAttacking() || super.canContinueToUse();
    }

    @Override
    public void tick() {
        if (mob.isAttacking()) {
            wasAttacking = true;
            spacingTicks = -1;
            mob.getNavigation().stop();
            LivingEntity target = mob.getTarget();
            // Gira o corpo para o alvo enquanto arma o golpe; depois do hit_tick, a direção fica travada.
            if (target != null && mob.isWindingUp()) {
                mob.faceTarget(target);
            }
            return;
        }
        // Uivando pela alcateia: fica onde está até o uivo acabar.
        if (mob.isHoldingStill()) {
            mob.getNavigation().stop();
            return;
        }
        if (wasAttacking) {
            wasAttacking = false;
            beginSpacing();
        }
        if (spacingTicks >= 0) {
            tickSpacing();
            return;
        }
        super.tick();
        closeLastGap();
    }

    private void beginSpacing() {
        if (spacing == null || mob.getTarget() == null || mob.pendingLink() >= 0 || !spacing.after().contains(mob.lastAttackAnim())
                || spacing.needsNext() && spacing.next().map(mob::readyAttack).orElse(-1) < 0
                || mob.getRandom().nextFloat() >= spacing.chance()) {
            return;
        }
        spacingTicks = 0;
        spacingSide = mob.getRandom().nextBoolean() ? 1F : -1F;
        triedOtherSide = false;
        closingGap = false;
    }

    /** Corre para um ponto à distância pedida (girando em volta do alvo) e, no fim, solta o golpe seguinte. */
    private void tickSpacing() {
        LivingEntity target = mob.getTarget();
        if (target == null) {
            spacingTicks = -1;
            return;
        }
        boolean there = mob.attackGap(target) >= spacing.distance() - 0.4;
        if (spacingTicks >= spacing.maxTicks() || spacingTicks >= spacing.minTicks() && there) {
            endSpacing(target);
            return;
        }
        if (there && mob.getNavigation().isDone()) {
            // Chegou antes da hora: espera encarando o alvo.
            mob.turnTowards(target, 20F);
        } else if (spacingTicks % 5 == 0 && !moveAround(target)) {
            // Sem caminho (parede, precipício): tenta o outro lado; sem saída, volta a lutar.
            if (triedOtherSide) {
                endSpacing(target);
                return;
            }
            triedOtherSide = true;
            spacingSide = -spacingSide;
        }
        mob.getLookControl().setLookAt(target, 30F, 30F);
        spacingTicks++;
    }

    private boolean moveAround(LivingEntity target) {
        Vec3 away = mob.position().subtract(target.position()).multiply(1, 0, 1);
        if (away.lengthSqr() < 1.0E-4) {
            away = new Vec3(1, 0, 0);
        }
        double radius = spacing.distance() + (mob.getBbWidth() + target.getBbWidth()) * 0.5;
        Vec3 offset = away.normalize()
                .yRot((float) Math.toRadians(spacing.circleDegrees() * spacingSide)).scale(radius);
        Vec3 wanted = target.position().add(offset);
        return mob.getNavigation().moveTo(wanted.x, wanted.y, wanted.z, spacing.speed());
    }

    private void endSpacing(LivingEntity target) {
        spacingTicks = -1;
        mob.getNavigation().stop();
        int next = spacing.next().map(mob::readyAttack).orElse(-1);
        if (next >= 0 && mob.getSensing().hasLineOfSight(target)) {
            mob.startAttack(target, next);
        }
    }

    /**
     * O MeleeAttackGoal só recalcula o caminho quando o alvo anda mais de 1 bloco, e o caminho até uma
     * entidade termina a até 1 bloco dela. Com um mob largo (escorpião, lobo) isso deixa o mob parado
     * perto do alvo, mas fora do alcance do golpe: o navegador acha que chegou e o ataque nunca começa.
     * Quando isso acontece, anda em linha reta até o alvo pelos últimos passos.
     */
    private void closeLastGap() {
        LivingEntity target = mob.getTarget();
        if (target != null && mob.getNavigation().isDone() && mob.stepIntoSight(target, speedModifier)) {
            return;
        }
        int link = mob.pendingLink();
        boolean needed = target != null && mob.getNavigation().isDone()
                && (link >= 0 ? !mob.attackAt(link).inRange(mob.attackGap(target)) : !mob.hasAttackInRange(target))
                && mob.getSensing().hasLineOfSight(target);
        if (needed) {
            mob.getMoveControl().setWantedPosition(target.getX(), target.getY(), target.getZ(), speedModifier);
            closingGap = true;
        } else if (closingGap) {
            // Chegou ao alcance: para aqui em vez de continuar empurrando o alvo.
            mob.getMoveControl().setWantedPosition(mob.getX(), mob.getY(), mob.getZ(), 0);
            closingGap = false;
        }
    }

    /**
     * A recarga é a do JSON (no mob), não os 20 ticks fixos do MeleeAttackGoal, e o alcance é o dos
     * ataques dele (um golpe com bote começa de mais longe que uma mordida).
     */
    @Override
    protected void checkAndPerformAttack(LivingEntity target) {
        int link = mob.pendingLink();
        if (link >= 0) {
            // a emenda do último golpe: sai assim que o alcance deixar; enquanto a janela dela dura, nada entra na frente
            if (mob.canStartAttack() && mob.getSensing().hasLineOfSight(target)) {
                mob.startAttack(target, link);
            }
            return;
        }
        if (mob.canStartAttack() && mob.hasAttackInRange(target) && mob.getSensing().hasLineOfSight(target)) {
            mob.startAttack(target);
        }
    }
}
