package com.oldstories.combat.melee;

import com.oldstories.network.LeapPayload;

import net.minecraft.world.entity.player.Player;
import net.minecraft.world.phys.Vec3;

/**
 * O salto de uma skill ({@link LeapSpec}) do lado de quem controla o movimento (o cliente; no laboratório, o jogador falso).
 * A cada tick o corpo vai para o ponto da tabela com a colisão do jogo: teto e parede o seguram e ele cai ali. Chegou ao chão
 * antes da hora (terreno alto), bate antes; passou da hora e não há chão (borda, buraco), segue caindo reto.
 */
public final class LeapMotion {
    /** Mais que isto por tick, não: quem ficou preso numa parede não é puxado de uma vez. */
    private static final double MAX_STEP = 1.2;
    /** A queda depois do fim da tabela (blocos por tick). */
    private static final double FALL = 1.0;
    private static final double PRESS = 0.2;
    /** Sem chão por tanto tempo depois da hora, desiste. */
    private static final int LIMIT = 60;

    private final LeapPayload plan;
    private final Vec3 from;
    private int ticks;
    /** Ticks desde a queda (-1 = ainda não caiu). */
    private int after = -1;
    private boolean canceled;

    public LeapMotion(LeapPayload plan, Vec3 from) {
        this.plan = plan;
        this.from = from;
    }

    /** O lugar dos pés no tick {@code t} da tabela. */
    public static Vec3 at(Vec3 from, Vec3 to, float height, float path) {
        return from.lerp(to, path).add(0, height, 0);
    }

    /**
     * Um tick, antes da física do corpo.
     *
     * @return verdadeiro no tick em que ele caiu (o cliente avisa o servidor)
     */
    public boolean tick(Player player) {
        if (finished()) {
            return false;
        }
        if (!player.isAlive() || player.isPassenger() || WeaponEffects.isStunned(player)) {
            canceled = true;
            return false;
        }
        if (after >= 0) {
            after++;
            return false;
        }
        player.resetFallDistance();
        ticks++;
        int impact = plan.impact();
        if (ticks <= plan.crouch()) {
            player.setDeltaMovement(0, player.getDeltaMovement().y, 0);
            return false;
        }
        boolean falling = ticks > impact || plan.height().get(ticks - 1) < plan.height().get(ticks - 2);
        if (falling && player.onGround() || ticks > impact + LIMIT) {
            after = 0;
            player.setDeltaMovement(Vec3.ZERO);
            return true;
        }
        if (ticks > impact) {
            player.setDeltaMovement(0, -FALL, 0);
            return false;
        }
        Vec3 step = at(from, plan.target(), plan.height().get(ticks), plan.path().get(ticks)).subtract(player.position());
        if (ticks == impact) {
            step = step.add(0, -PRESS, 0);              // passa do chão, para encostar nele neste tick
        }
        player.setDeltaMovement(step.length() > MAX_STEP ? step.normalize().scale(MAX_STEP) : step);
        player.setOnGround(false);
        return false;
    }

    public LeapPayload plan() {
        return plan;
    }

    public int ticks() {
        return ticks;
    }

    public boolean finished() {
        return canceled || after >= plan.recover();
    }

    /** Agachado, no ar ou cravado: não anda, não pula. */
    public boolean rooted() {
        return !finished() && after < plan.freeze();
    }

    /** A esquiva só corta a recuperação. */
    public boolean canDodge() {
        return finished() || after >= plan.freeze();
    }

    public float moveFactor() {
        return finished() ? 1F : rooted() ? 0F : MeleeRules.get().cancel().recoverMove();
    }
}
