package com.oldstories.entity.goal;

import java.util.EnumSet;

import com.oldstories.entity.RpgMob;

import net.minecraft.core.BlockPos;
import net.minecraft.world.entity.ai.goal.Goal;

/** Enquanto o mob está "voltando para casa", ele só anda até ela e ignora o resto. */
public final class ReturnHomeGoal extends Goal {
    private final RpgMob mob;
    private final double speed;

    public ReturnHomeGoal(RpgMob mob, double speed) {
        this.mob = mob;
        this.speed = speed;
        setFlags(EnumSet.of(Flag.MOVE, Flag.LOOK));
    }

    @Override
    public boolean canUse() {
        return mob.isReturningHome() && mob.getHome() != null;
    }

    @Override
    public void start() {
        moveHome();
    }

    @Override
    public void tick() {
        if (mob.getNavigation().isDone()) {
            moveHome();
        }
    }

    private void moveHome() {
        BlockPos home = mob.getHome();
        mob.getNavigation().moveTo(home.getX() + 0.5, home.getY(), home.getZ() + 0.5, speed);
    }
}
