package com.oldstories.entity.control;

import com.oldstories.entity.GeoRpgMob;
import com.oldstories.mob.MobDefinition;

import net.minecraft.util.Mth;
import net.minecraft.world.entity.ai.control.MoveControl;
import net.minecraft.world.phys.Vec3;

/**
 * Voo por velocidade direta ("cruise_speed" do model.flight). O FlyingMoveControl vanilla empurra o mob pela
 * entrada de movimento, que no ar vale só 0,02 × atributo por tick: com o atributo 0,3 o mob não passa de
 * ~1,3 bloco/s. Aqui o controle diz a velocidade que quer e o mob acelera até ela, a até "accel" blocos/s²,
 * e freia ao chegar (a velocidade cai com a raiz da distância, então chega sem passar do ponto).
 *
 * Parado (sem destino), freia até pairar e, se o mob pediu ({@link #holdAltitude}), sobe ou desce até a altura
 * de pairo. Durante um golpe ou uma habilidade que mexe no corpo ({@link GeoRpgMob#isMovementScripted}),
 * não toca na velocidade: investidas e mergulhos seguem a física.
 *
 * Nunca usa xxa/yya/zza (zera os três a cada tick): nada fica preso quando a IA desliga.
 */
public class FlyerMoveControl extends MoveControl {
    /** Atrito do ar aplicado pelo vanilla depois de mover (horizontal e vertical, mob sem gravidade). */
    private static final double DRAG_HORIZONTAL = 0.91;
    private static final double DRAG_VERTICAL = 0.98;
    /** Subida e descida para a altura de pairo: fração da velocidade de cruzeiro. */
    private static final double HOLD_SPEED_FRACTION = 0.5;
    /**
     * Encostado no chão (o topo do pilar do poleiro, o chão depois de um mergulho), o vanilla troca o atrito do ar
     * pelo do bloco (0,6 × 0,91 na pedra): a velocidade cai à metade por tick e o mob se arrasta. Com um destino,
     * ele sobe pelo menos isto (blocos/tick) até sair do chão.
     */
    private static final double TAKEOFF_LIFT = 0.18;
    /** Velocidade horizontal mínima (blocos/tick) para o corpo virar para onde voa. */
    private static final double TURN_MIN_SPEED_SQR = 0.03 * 0.03;

    private final GeoRpgMob flyer;
    /** Blocos por tick. */
    private final double maxSpeed;
    /** Blocos por tick, por tick. */
    private final double accel;
    private final float turnRate;
    /** Altura (Y) a manter quando parado; NaN = manter a atual. Vale só para o tick em que foi pedida. */
    private double holdY = Double.NaN;

    public FlyerMoveControl(GeoRpgMob mob, MobDefinition.Flight flight) {
        super(mob);
        this.flyer = mob;
        this.maxSpeed = flight.cruiseSpeed() / 20.0;
        this.accel = flight.accel() / 400.0;
        this.turnRate = flight.turnRate();
    }

    /** Pede para pairar na altura Y neste tick (chamado a cada tick pelo pairo do mob). */
    public void holdAltitude(double y) {
        holdY = y;
    }

    @Override
    public void tick() {
        mob.setXxa(0);
        mob.setYya(0);
        mob.setZza(0);
        mob.setNoGravity(true);
        double hold = holdY;
        holdY = Double.NaN;
        if (flyer.isMovementScripted()) {
            operation = Operation.WAIT;
            return;
        }
        // Velocidade que o mob tinha antes do atrito do tick anterior (a que este controle deixou). No chão o
        // atrito horizontal foi o do bloco, não o do ar.
        Vec3 moved = mob.getDeltaMovement();
        double dragH = DRAG_HORIZONTAL;
        if (mob.onGround()) {
            var below = mob.getBlockPosBelowThatAffectsMyMovement();
            dragH = mob.level().getBlockState(below).getFriction(mob.level(), below, mob) * DRAG_HORIZONTAL;
        }
        Vec3 current = new Vec3(moved.x / dragH, moved.y / DRAG_VERTICAL, moved.z / dragH);

        Vec3 desired = Vec3.ZERO;
        if (operation == Operation.MOVE_TO) {
            operation = Operation.WAIT;
            Vec3 toward = new Vec3(wantedX - mob.getX(), wantedY - mob.getY(), wantedZ - mob.getZ());
            double distance = toward.length();
            if (distance > 1.0E-3) {
                desired = toward.scale(arrive(maxSpeed * speedModifier, distance) / distance);
            }
            if (mob.onGround() && desired.y < TAKEOFF_LIFT) {
                desired = new Vec3(desired.x, TAKEOFF_LIFT, desired.z);
            }
        } else if (!Double.isNaN(hold)) {
            double dy = hold - mob.getY();
            desired = new Vec3(0, Math.copySign(arrive(maxSpeed * HOLD_SPEED_FRACTION, Math.abs(dy)), dy), 0);
        }

        Vec3 change = desired.subtract(current);
        double length = change.length();
        if (length > accel) {
            change = change.scale(accel / length);
        }
        Vec3 next = current.add(change);
        mob.setDeltaMovement(next);

        // Armando um golpe, o corpo fica virado para o alvo (GeoRpgMob.faceTarget), não para onde voa.
        if (!flyer.isAttacking() && !flyer.isFacingLocked() && next.horizontalDistanceSqr() > TURN_MIN_SPEED_SQR) {
            float yaw = (float) (Mth.atan2(next.z, next.x) * Mth.RAD_TO_DEG) - 90F;
            mob.setYRot(rotlerp(mob.getYRot(), yaw, turnRate));
        }
    }

    /** Velocidade para chegar a {@code distance} sem passar: no máximo {@code top}, e a que ainda dá para frear. */
    private double arrive(double top, double distance) {
        return Math.min(top, Math.sqrt(2 * accel * distance));
    }
}
