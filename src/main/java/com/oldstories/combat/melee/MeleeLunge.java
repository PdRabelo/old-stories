package com.oldstories.combat.melee;

import net.minecraft.util.Mth;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;

/**
 * O puxão até o alvo ({@link MeleeRules.Lunge}): quando o golpe começa, o mob mais perto à frente que está um pouco
 * além do alcance da arma puxa o jogador até ele. Roda do lado de quem controla o movimento (o cliente, o jogador falso
 * do laboratório), como o passo do golpe; o servidor só confere o acerto onde o corpo chegou.
 */
public final class MeleeLunge {

    private MeleeLunge() {}

    /** O deslocamento do puxão (horizontal, em blocos), ou zero sem mob à frente ou com ele já no alcance. */
    public static Vec3 offset(Player player, WeaponFamily.Move move) {
        MeleeRules.Lunge rules = MeleeRules.get().lunge();
        if (rules.maxStep() <= 0F || player.isSpectator() || player.getAbilities().flying) {
            return Vec3.ZERO;
        }
        double reach = move.shape().reach();
        double far = reach + rules.reach();
        float yaw = player.getYRot();
        AABB box = player.getBoundingBox().inflate(far + 1.0, 1.5, far + 1.0);
        LivingEntity best = null;
        double bestEdge = Double.MAX_VALUE;
        for (LivingEntity e : player.level().getEntitiesOfClass(LivingEntity.class, box,
                e -> MeleeStrike.isTarget(player, e))) {
            AABB bb = e.getBoundingBox();
            if (bb.maxY < player.getY() - 1.0 || bb.minY > player.getBoundingBox().maxY + 1.0) {
                continue;
            }
            double dx = e.getX() - player.getX();
            double dz = e.getZ() - player.getZ();
            double d = Math.sqrt(dx * dx + dz * dz);
            double halfW = e.getBbWidth() / 2.0;
            double edge = d - halfW;
            if (edge > far || edge >= bestEdge || d < 1.0E-3) {
                continue;
            }
            float toTarget = (float) (Mth.atan2(-dx, dz) * Mth.RAD_TO_DEG);
            float off = Math.abs(Mth.wrapDegrees(toTarget - yaw));
            float allowance = (float) Math.toDegrees(Math.asin(Math.min(1.0, halfW / d)));
            if (off > rules.angle() + allowance || !player.hasLineOfSight(e)) {
                continue;
            }
            best = e;
            bestEdge = edge;
        }
        if (best == null) {
            return Vec3.ZERO;
        }
        double want = Mth.clamp(bestEdge - (reach - rules.margin()), 0.0, rules.maxStep());
        if (want < 0.2) {
            return Vec3.ZERO;
        }
        Vec3 dir = new Vec3(best.getX() - player.getX(), 0, best.getZ() - player.getZ()).normalize();
        return dir.scale(want);
    }

    /** Aplica o puxão como impulso (no chão o atrito come ~45% por tick, então a velocidade é a distância × 0,45). */
    public static void apply(Player player, WeaponFamily.Move move) {
        Vec3 offset = offset(player, move);
        if (offset == Vec3.ZERO) {
            return;
        }
        double k = player.onGround() ? 0.45 : 0.09;
        Vec3 motion = player.getDeltaMovement();
        player.setDeltaMovement(offset.x * k, motion.y, offset.z * k);
    }
}
