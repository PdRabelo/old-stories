package com.oldstories.entity.goal;

import com.oldstories.entity.RpgMob;

import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.goal.MeleeAttackGoal;
import net.minecraft.world.entity.player.Player;

/**
 * MeleeAttackGoal que persegue até onde a coleira do mob deixar.
 *
 * O vanilla desiste da perseguição assim que o alvo sai da área de passeio (restrictTo). Nos mobs
 * do mod essa área é só para o passeio; quem decide até onde ele persegue é a coleira do
 * {@link RpgMob}. Com a regra vanilla, fora da área o objetivo parava e só voltava a valer até um
 * segundo depois, e o mob andava aos trancos.
 */
public class LeashedMeleeAttackGoal extends MeleeAttackGoal {
    protected final RpgMob rpgMob;

    public LeashedMeleeAttackGoal(RpgMob mob, double speedModifier) {
        super(mob, speedModifier, true);
        this.rpgMob = mob;
    }

    @Override
    public boolean canContinueToUse() {
        LivingEntity target = rpgMob.getTarget();
        if (target == null || !target.isAlive() || rpgMob.isReturningHome()) {
            return false;
        }
        return !(target instanceof Player player) || (!player.isSpectator() && !player.isCreative());
    }
}
