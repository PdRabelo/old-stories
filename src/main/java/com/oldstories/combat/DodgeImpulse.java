package com.oldstories.combat;

import com.oldstories.player.CombatRules;

import net.minecraft.world.entity.player.Player;

/**
 * O impulso da esquiva, do lado de quem controla o movimento do jogador (D10 do docs/LAB_COMBATE.md).
 * O movimento do jogador é do cliente: o impulso sai aqui, e o servidor só cobra a stamina e abre a janela de
 * invulnerabilidade ({@code SkillManager.tryDodge}). Código comum: o cliente ({@code ClientKeys}) e o jogador falso
 * do laboratório ({@code BotPlayer}) chamam o mesmo método, para os dois esquivarem igual.
 */
public final class DodgeImpulse {
    private DodgeImpulse() {}

    /** O lado do cliente guarda o último tick em que esquivou, para respeitar a recarga sem esperar o servidor. */
    public static final class Gate {
        private long lastDodgeGameTime = Long.MIN_VALUE / 2;
    }

    /**
     * Tenta esquivar com a visão que o cliente tem (stamina, {@code dodge_distance} e {@code dodge_cost_reduction} da
     * última sincronia).
     *
     * @param forward impulso para a frente do tick anterior ({@code input.forwardImpulse})
     * @param strafe  impulso para a esquerda do tick anterior ({@code input.leftImpulse})
     * @param yaw     para onde "para a frente" aponta: o olhar, ou a câmera de ombro solta dele
     * @return verdadeiro se o impulso saiu (aí o cliente manda o pedido ao servidor)
     */
    public static boolean tryApply(Player player, Gate gate, float forward, float strafe, float yaw,
                                   float stamina, float dodgeDistance, float costReduction) {
        if (player.isSpectator() || player.getAbilities().flying
                || com.oldstories.combat.melee.WeaponEffects.isStunned(player)) {
            return false;                     // atordoado (guarda quebrada) não esquiva
        }
        long now = player.level().getGameTime();
        CombatRules.Dodge dodge = CombatRules.rules().dodge();      // no cliente dedicado, os valores padrão
        if (now - gate.lastDodgeGameTime < dodge.cooldownTicks() || stamina < dodge.costFor(costReduction)) {
            return false;
        }
        gate.lastDodgeGameTime = now;
        apply(player, forward, strafe, yaw, dodge.speed() * (1.0 + dodgeDistance / 100.0));   // AGI: mais longe
        return true;
    }

    /** Impulso na direção em que o jogador está andando (para trás, se estiver parado). */
    public static void apply(Player player, float forward, float strafe, float facing, double speed) {
        if (Math.abs(forward) < 0.01F && Math.abs(strafe) < 0.01F) {
            forward = -1F;
        }
        double length = Math.sqrt(forward * forward + strafe * strafe);
        double localX = strafe / length;
        double localZ = forward / length;
        double yaw = Math.toRadians(facing);
        double sin = Math.sin(yaw);
        double cos = Math.cos(yaw);
        double worldX = localX * cos - localZ * sin;
        double worldZ = localZ * cos + localX * sin;
        double up = player.onGround() ? 0.15 : player.getDeltaMovement().y;
        player.setDeltaMovement(worldX * speed, up, worldZ * speed);
    }
}
