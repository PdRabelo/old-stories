package com.oldstories.entity.goal;

import com.oldstories.entity.GeoRpgMob;

import net.minecraft.world.entity.LivingEntity;

/**
 * Persegue o alvo como o {@link LeashedMeleeAttackGoal}, mas em vez de bater na hora começa um ataque com
 * telegrafia ({@link GeoRpgMob#startAttack}). Enquanto o ataque dura, o mob fica parado; até o
 * golpe ele gira o corpo para o alvo. O ritmo (golpe, duração, recarga, giro) vem do JSON.
 */
public class TimedMeleeAttackGoal extends LeashedMeleeAttackGoal {
    private final GeoRpgMob mob;
    private final double speedModifier;
    /** Andando em linha reta pelos últimos passos (ver closeLastGap). */
    private boolean closingGap;

    public TimedMeleeAttackGoal(GeoRpgMob mob, double speedModifier) {
        super(mob, speedModifier);
        this.mob = mob;
        this.speedModifier = speedModifier;
    }

    @Override
    public boolean canContinueToUse() {
        return mob.isAttacking() || super.canContinueToUse();
    }

    @Override
    public void tick() {
        if (mob.isAttacking()) {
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
        super.tick();
        closeLastGap();
    }

    /**
     * O MeleeAttackGoal só recalcula o caminho quando o alvo anda mais de 1 bloco, e o caminho até uma
     * entidade termina a até 1 bloco dela. Com um mob largo (escorpião, lobo) isso deixa o mob parado
     * perto do alvo, mas fora do alcance do golpe: o navegador acha que chegou e o ataque nunca começa.
     * Quando isso acontece, anda em linha reta até o alvo pelos últimos passos.
     */
    private void closeLastGap() {
        LivingEntity target = mob.getTarget();
        boolean needed = target != null && !mob.hasAttackInRange(target) && mob.getNavigation().isDone()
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
        if (mob.canStartAttack() && mob.hasAttackInRange(target) && mob.getSensing().hasLineOfSight(target)) {
            mob.startAttack(target);
        }
    }
}
