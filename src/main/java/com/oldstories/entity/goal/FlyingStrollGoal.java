package com.oldstories.entity.goal;

import java.util.EnumSet;

import com.oldstories.entity.GeoRpgMob;
import com.oldstories.mob.MobDefinition;

import net.minecraft.core.BlockPos;
import net.minecraft.world.entity.ai.goal.Goal;
import net.minecraft.world.level.levelgen.Heightmap;

/**
 * Passeio de um mob voador: escolhe um ponto a poucos blocos dali, na altura de pairo acima do chão daquele
 * ponto, e voa até lá. Só passeia sem alvo e dentro do território do mob (se tiver um). O ponto vem da
 * altura do terreno; se houver teto ou ilha logo acima do mob, a opção é descartada.
 */
public class FlyingStrollGoal extends Goal {
    private static final int RADIUS = 8;
    private static final int ATTEMPTS = 10;

    private final GeoRpgMob mob;
    private final double speed;
    private final MobDefinition.Flight flight;
    private final int interval;
    private double tx;
    private double ty;
    private double tz;

    public FlyingStrollGoal(GeoRpgMob mob, double speed, MobDefinition.Flight flight, int interval) {
        this.mob = mob;
        this.speed = speed;
        this.flight = flight;
        this.interval = interval;
        setFlags(EnumSet.of(Flag.MOVE));
    }

    @Override
    public boolean canUse() {
        if (mob.getTarget() != null || mob.isVehicle() || mob.isReturningToPerch() || mob.getRandom().nextInt(reducedTickDelay(interval)) != 0) {
            return false;
        }
        for (int i = 0; i < ATTEMPTS; i++) {
            double x = mob.getX() + (mob.getRandom().nextDouble() * 2 - 1) * RADIUS;
            double z = mob.getZ() + (mob.getRandom().nextDouble() * 2 - 1) * RADIUS;
            int ground = mob.level().getHeight(Heightmap.Types.MOTION_BLOCKING, (int) Math.floor(x), (int) Math.floor(z));
            if (ground > mob.getY() + 2) {
                continue;
            }
            double y = ground + flight.hoverHeight() + (mob.getRandom().nextDouble() - 0.5) * 0.8;
            y = Math.min(y, ground + flight.maxHeight());
            if (!mob.isWithinRestriction(BlockPos.containing(x, y, z))) {
                continue;
            }
            tx = x;
            ty = y;
            tz = z;
            return true;
        }
        return false;
    }

    @Override
    public boolean canContinueToUse() {
        return mob.getTarget() == null && !mob.isReturningToPerch() && !mob.getNavigation().isDone();
    }

    @Override
    public void start() {
        mob.getNavigation().moveTo(tx, ty, tz, speed);
    }

    @Override
    public void stop() {
        mob.getNavigation().stop();
    }
}
