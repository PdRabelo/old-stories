package com.oldstories.entity.goal;

import com.oldstories.entity.GeoRpgMob;
import com.oldstories.mob.MobSwim;

import net.minecraft.world.entity.LivingEntity;

/**
 * Luta de quem nada: a mesma do voador ({@link FlyerCombatGoal}: circular, investir com fichas, recuar), com os
 * pontos trazidos para dentro d'água pelo controle de nado. Diferenças:
 * <ul>
 * <li>Só golpeia alvo com o corpo na água; na margem, fica circulando por perto até desistir
 * ("give_up_ticks", contado pelo mob).</li>
 * <li>Circulando, às vezes salta por cima do alvo e cai do outro lado ("leap.combat_chance" por volta): não
 * fere, distrai e troca o lado do ataque.</li>
 * </ul>
 */
public class SwimmerCombatGoal extends FlyerCombatGoal {
    /** Chance por tick do salto por cima do alvo (a "combat_chance" é por volta do giro). */
    private final float leapChancePerTick;

    public SwimmerCombatGoal(GeoRpgMob mob, MobSwim swim) {
        super(mob, swim.combat());
        float chance = swim.leap().map(MobSwim.Leap::combatChance).orElse(0F);
        double perTick = swim.cruiseSpeed() / 20.0 * swim.combat().orbitSpeed();
        double lapTicks = 2 * Math.PI * swim.combat().orbitRadius() / Math.max(perTick, 1.0E-3);
        this.leapChancePerTick = (float) (chance / lapTicks);
    }

    @Override
    protected boolean mayStrike(LivingEntity target) {
        return target.isInWater() && mob.isInWater() && !mob.isLeaping();
    }

    @Override
    public void tick() {
        super.tick();
        LivingEntity target = mob.getTarget();
        if (target == null || leapChancePerTick <= 0 || !isOrbiting() || mob.isLeaping() || !target.isInWater()) {
            return;
        }
        if (mob.getRandom().nextFloat() < leapChancePerTick) {
            mob.tryLeapOver(target);
        }
    }
}
