package com.oldstories.entity.control;

import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.ai.control.MoveControl;

/**
 * O controle de movimento vanilla, com o passo lateral numa velocidade escolhida. O {@code strafe} do vanilla
 * fixa a velocidade em 1/4 da do mob (o esqueleto); o duelista anda de lado mais depressa, sem deixar de encarar
 * o alvo (no modo de passo lateral o controle não gira o corpo para onde anda).
 */
public class DuelMoveControl extends MoveControl {
    public DuelMoveControl(Mob mob) {
        super(mob);
    }

    /** Passo lateral: forward/right em -1..1, speed = fração da velocidade do mob. */
    public void strafe(float forward, float right, double speed) {
        super.strafe(forward, right);
        this.speedModifier = speed;
    }
}
