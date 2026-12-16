package com.oldstories.entity.control;

import com.oldstories.entity.GeoRpgMob;
import com.oldstories.mob.MobSwim;

import net.minecraft.core.BlockPos;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.ai.control.MoveControl;
import net.minecraft.world.phys.Vec3;

/**
 * Nado por velocidade direta ("swim" do JSON): o mesmo jeito do {@link FlyerMoveControl}, com o atrito da água
 * (o nado do mob, {@link GeoRpgMob#travel}, perde 1/5 da velocidade por tick) e preso na coluna d'água: o
 * destino nunca fica acima de "surface_gap" da lâmina nem abaixo do fundo. Sem destino, freia até parar no
 * lugar (e, se boiou acima da faixa, afunda devagar de volta).
 *
 * Fora d'água (no salto, ou jogado na margem) não faz nada: a gravidade e o debater do mob cuidam do corpo.
 * Durante um golpe ou habilidade que mexe no corpo ({@link GeoRpgMob#isMovementScripted}) não toca na
 * velocidade: o bote segue a física.
 */
public class SwimMoveControl extends MoveControl {
    /** Atrito da água por tick (o do {@link GeoRpgMob#travel} de quem nada). */
    public static final double WATER_DRAG = 0.8;
    /** Velocidade horizontal mínima (blocos/tick) para o corpo virar para onde nada. */
    private static final double TURN_MIN_SPEED_SQR = 0.02 * 0.02;
    /** Afundar de volta para a faixa (blocos/tick), parado. */
    private static final double SINK_SPEED = 0.03;

    private final GeoRpgMob swimmer;
    private final MobSwim swim;
    /** Blocos por tick. */
    private final double maxSpeed;
    /** Blocos por tick, por tick. */
    private final double accel;

    public SwimMoveControl(GeoRpgMob mob, MobSwim swim) {
        super(mob);
        this.swimmer = mob;
        this.swim = swim;
        this.maxSpeed = swim.cruiseSpeed() / 20.0;
        this.accel = swim.accel() / 400.0;
    }

    /**
     * O Y mais alto e o mais baixo em que os pés do mob podem ficar no ponto (x, y, z), dentro d'água; null fora
     * dela. O topo deixa o corpo inteiro a "surface_gap" abaixo da lâmina (em água rasa demais, fica no fundo).
     */
    public double[] band(double x, double y, double z) {
        BlockPos pos = BlockPos.containing(x, y + mob.getBbHeight() * 0.5, z);
        double top = WaterColumn.surface(mob.level(), pos);
        if (Double.isNaN(top)) {
            pos = BlockPos.containing(x, y, z);
            top = WaterColumn.surface(mob.level(), pos);
            if (Double.isNaN(top)) {
                return null;
            }
        }
        double bottom = WaterColumn.floor(mob.level(), pos) + 0.05;
        double high = top - swim.surfaceGap() - mob.getBbHeight();
        return new double[] {bottom, Math.max(bottom, high)};
    }

    /** Prende um Y dentro da faixa d'água do ponto (o mesmo Y se ali não tem água). */
    public double clampY(double x, double y, double z) {
        double[] band = band(x, y, z);
        return band == null ? y : Mth.clamp(y, band[0], band[1]);
    }

    @Override
    public void tick() {
        mob.setXxa(0);
        mob.setYya(0);
        mob.setZza(0);
        boolean wet = mob.isInWater();
        mob.setNoGravity(wet);
        if (!wet || swimmer.isLeaping()) {
            operation = Operation.WAIT;
            return;
        }
        if (swimmer.isMovementScripted()) {
            operation = Operation.WAIT;
            return;
        }
        Vec3 moved = mob.getDeltaMovement();
        Vec3 current = moved.scale(1 / WATER_DRAG);

        Vec3 desired = Vec3.ZERO;
        if (operation == Operation.MOVE_TO) {
            operation = Operation.WAIT;
            Vec3 goal = inWater(new Vec3(wantedX, wantedY, wantedZ));
            Vec3 toward = goal.subtract(mob.position());
            double distance = toward.length();
            if (distance > 1.0E-3) {
                desired = toward.scale(arrive(maxSpeed * speedModifier, distance) / distance);
            }
        } else {
            double[] band = band(mob.getX(), mob.getY(), mob.getZ());
            if (band != null && mob.getY() > band[1] + 0.1) {
                desired = new Vec3(0, -SINK_SPEED, 0);
            }
        }

        Vec3 change = desired.subtract(current);
        double length = change.length();
        if (length > accel) {
            change = change.scale(accel / length);
        }
        Vec3 next = current.add(change);
        mob.setDeltaMovement(next);

        if (!swimmer.isAttacking() && !swimmer.isFacingLocked() && next.horizontalDistanceSqr() > TURN_MIN_SPEED_SQR) {
            float yaw = (float) (Mth.atan2(next.z, next.x) * Mth.RAD_TO_DEG) - 90F;
            mob.setYRot(rotlerp(mob.getYRot(), yaw, swim.turnRate()));
        }
    }

    /**
     * O destino trazido para dentro d'água: com o Y preso na faixa do ponto; se o ponto é terra (o giro em volta de
     * quem está na margem), o último ponto com água na reta do mob até ele.
     */
    private Vec3 inWater(Vec3 wanted) {
        double[] band = band(wanted.x, wanted.y, wanted.z);
        if (band != null) {
            return new Vec3(wanted.x, Mth.clamp(wanted.y, band[0], band[1]), wanted.z);
        }
        Vec3 from = mob.position();
        Vec3 line = wanted.subtract(from);
        int steps = Mth.ceil(line.horizontalDistance() / 0.5);
        Vec3 last = new Vec3(from.x, mob.getY(), from.z);
        for (int i = 1; i <= steps; i++) {
            Vec3 at = from.add(line.scale(i / (double) steps));
            double[] here = band(at.x, mob.getY(), at.z);
            if (here == null) {
                break;
            }
            last = new Vec3(at.x, Mth.clamp(at.y, here[0], here[1]), at.z);
        }
        return last;
    }

    /** Velocidade para chegar a {@code distance} sem passar: no máximo {@code top}, e a que ainda dá para frear. */
    private double arrive(double top, double distance) {
        return Math.min(top, Math.sqrt(2 * accel * distance));
    }
}
