package com.oldstories.entity.goal;

import java.util.EnumSet;

import com.oldstories.entity.GeoRpgMob;
import com.oldstories.mob.Temperament;

import net.minecraft.world.entity.ai.goal.Goal;
import net.minecraft.world.entity.player.Player;

/**
 * O aviso do mob neutro ({@link Temperament}): para, encara o jogador que chegou perto e rosna. Se ele
 * insiste (fica tempo demais ou encosta), o mob passa a tê-lo como alvo; se ele se afasta, o mob relaxa.
 */
public class NeutralWarnGoal extends Goal {
    private final GeoRpgMob mob;
    private final Temperament config;
    private Player watched;
    private int warnedTicks;
    private int awayTicks;
    private int soundTicks;

    public NeutralWarnGoal(GeoRpgMob mob, Temperament config) {
        this.mob = mob;
        this.config = config;
        setFlags(EnumSet.of(Flag.MOVE, Flag.LOOK));
    }

    @Override
    public boolean canUse() {
        if (mob.getTarget() != null || mob.isReturningHome() || !mob.isAlive()) {
            return false;
        }
        Player near = mob.level().getNearestPlayer(mob.getX(), mob.getY(), mob.getZ(), config.warnRange(),
                entity -> entity instanceof Player player && isThreat(player) && mob.getSensing().hasLineOfSight(player));
        watched = near;
        return near != null;
    }

    @Override
    public boolean canContinueToUse() {
        return mob.getTarget() == null && !mob.isReturningHome() && watched != null && isThreat(watched)
                && awayTicks <= config.calmTicks() && mob.distanceTo(watched) <= config.warnRange() * 2;
    }

    @Override
    public void start() {
        warnedTicks = 0;
        awayTicks = 0;
        soundTicks = 0;
        mob.getNavigation().stop();
        // A animação do aviso é um loop: dura o que o aviso durar; stop() a encerra.
        mob.playAction(config.warnAnim(), config.warnTicks() + config.calmTicks() + 200);
    }

    @Override
    public void stop() {
        mob.clearActionIf(config.warnAnim());
        watched = null;
    }

    @Override
    public boolean requiresUpdateEveryTick() {
        return true;
    }

    @Override
    public void tick() {
        if (watched == null) {
            return;
        }
        mob.getNavigation().stop();
        mob.getLookControl().setLookAt(watched, 30F, 30F);
        mob.turnTowards(watched, 8F);
        double distance = mob.distanceTo(watched);
        if (distance > config.warnRange() || !mob.getSensing().hasLineOfSight(watched)) {
            awayTicks++;
            return;
        }
        awayTicks = 0;
        if (soundTicks-- <= 0) {
            config.warnSound().ifPresent(sound -> sound.play(mob.level(), mob));
            soundTicks = config.warnSoundTicks();
        }
        warnedTicks++;
        if (distance <= config.provokeRange() || warnedTicks >= config.warnTicks()) {
            mob.setTarget(watched);
        }
    }

    private static boolean isThreat(Player player) {
        return player.isAlive() && !player.isCreative() && !player.isSpectator();
    }
}
