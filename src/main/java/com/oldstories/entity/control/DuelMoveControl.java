package com.oldstories.entity.control;

import net.minecraft.util.Mth;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.ai.control.MoveControl;

/**
 * O controle de movimento vanilla, com dois extras do duelista:
 * <ul>
 * <li>passo lateral numa velocidade escolhida ({@link #strafe}; o vanilla fixa 1/4 da velocidade, o do esqueleto);</li>
 * <li>modo de encarar ({@link #faceWhileMoving}): seguindo um caminho da navegação (MOVE_TO), ele anda até o ponto
 * pedido SEM virar o corpo para lá: o corpo continua de frente para o alvo e o deslocamento vira frente/trás e
 * lado contra essa direção. É o rodeio por pontos de navegação: contorna obstáculos e degraus como qualquer
 * caminho, e a marcha (frente, lado, trás) vem da velocidade real no cliente.</li>
 * </ul>
 * O degrau que ele sobe andando é o atributo STEP_HEIGHT (boss.duel.step_height); a navegação pede pulo só para
 * o que for mais alto que isso.
 */
public class DuelMoveControl extends MoveControl {
    /** Graus por tick que o corpo gira para o alvo no modo de encarar. */
    private static final float FACE_TURN = 25F;

    private LivingEntity faceTarget;

    public DuelMoveControl(Mob mob) {
        super(mob);
    }

    /** Passo lateral: forward/right em -1..1, speed = fração da velocidade do mob. */
    public void strafe(float forward, float right, double speed) {
        super.strafe(forward, right);
        this.speedModifier = speed;
    }

    /** Liga (alvo) ou desliga (null) o modo de encarar enquanto segue o caminho. */
    public void faceWhileMoving(LivingEntity target) {
        this.faceTarget = target;
    }

    public boolean isFacing() {
        return faceTarget != null;
    }

    @Override
    public void tick() {
        if (faceTarget == null || !faceTarget.isAlive() || operation != Operation.MOVE_TO) {
            if (faceTarget != null && !faceTarget.isAlive()) {
                faceTarget = null;
            }
            super.tick();
            return;
        }
        operation = Operation.WAIT;
        double dx = wantedX - mob.getX();
        double dz = wantedZ - mob.getZ();
        double dy = wantedY - mob.getY();
        double flat = dx * dx + dz * dz;
        // o corpo encara o alvo, não o ponto do caminho
        double tx = faceTarget.getX() - mob.getX();
        double tz = faceTarget.getZ() - mob.getZ();
        if (tx * tx + tz * tz > 1.0E-4) {
            float yaw = (float) (Mth.atan2(tz, tx) * Mth.RAD_TO_DEG) - 90F;
            mob.setYRot(rotlerp(mob.getYRot(), yaw, FACE_TURN));
            mob.setYBodyRot(mob.getYRot());
        }
        if (flat < 2.5E-7) {
            mob.setZza(0F);
            mob.setXxa(0F);
            return;
        }
        float speed = (float) (speedModifier * mob.getAttributeValue(Attributes.MOVEMENT_SPEED));
        mob.setSpeed(speed);
        // o rumo até o ponto, em frente/esquerda de quem olha para o alvo (o xxa do vanilla é para a ESQUERDA)
        float rad = mob.getYRot() * Mth.DEG_TO_RAD;
        double fx = -Mth.sin(rad);
        double fz = Mth.cos(rad);
        double len = Math.sqrt(flat);
        double mx = dx / len;
        double mz = dz / len;
        // a entrada vai na escala da velocidade, como no MOVE_TO e no strafe do vanilla (Mob.setSpeed faz zza = speed)
        float forward = (float) (mx * fx + mz * fz) * speed;
        float left = (float) (mx * fz - mz * fx) * speed;
        mob.setZza(forward);
        mob.setXxa(left);
        // degrau mais alto que o que ele sobe andando: pula (como no MOVE_TO do vanilla)
        if (dy > mob.maxUpStep() && flat < Math.max(1.0F, mob.getBbWidth()) * Math.max(1.0F, mob.getBbWidth())) {
            mob.getJumpControl().jump();
            operation = Operation.JUMPING;
        }
    }
}
