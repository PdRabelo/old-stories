package com.oldstories.combat.melee;

import com.oldstories.network.WindupPayload;

import net.minecraft.world.entity.player.Player;

/**
 * O corpo num golpe carregado, do lado de quem controla o movimento (o cliente; no laboratório, o jogador falso): o passo
 * que termina no impacto, o corpo cravado e a recuperação devagar. A lentidão do preparo é a da conjuração, do servidor.
 */
public final class WindupMotion {
    /** O passo sai tantos ticks antes do impacto: é o tempo de o impulso levar o corpo. */
    private static final int STEP_LEAD = 2;

    private final WindupPayload plan;
    private int ticks;

    public WindupMotion(WindupPayload plan) {
        this.plan = plan;
    }

    /** Um tick, antes da física do jogador. */
    public void tick(Player player) {
        ticks++;
        if (ticks == (plan.stepAt() >= 0 ? Math.max(1, plan.stepAt()) : Math.max(1, plan.windup() - STEP_LEAD))) {
            MeleeMachine.applyStep(player, plan.step());
        }
    }

    public boolean finished() {
        return ticks >= plan.windup() + plan.recover();
    }

    /** No preparo ela sai de graça (nada foi pago); depois do impacto corta a recuperação. Só o impacto segura. */
    public boolean canDodge() {
        return ticks != plan.windup() && !(plan.rootAt() >= 0 && ticks < plan.windup());
    }

    public boolean rooted() {
        return ticks >= (plan.rootAt() >= 0 ? plan.rootAt() : plan.windup()) && ticks < plan.windup() + plan.freeze();
    }

    public float moveFactor() {
        return rooted() ? 0F : ticks < plan.windup() ? 1F : MeleeRules.get().cancel().recoverMove();
    }
}
