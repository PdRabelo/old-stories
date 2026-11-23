package com.oldstories.mob.ability;

import com.oldstories.entity.RpgMob;

import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.phys.Vec3;

/**
 * Uma habilidade de mob declarada no JSON (campo "abilities" da definição).
 * Cada tipo é programado uma vez; o JSON escolhe quais usar e com quais números.
 *
 * Ciclo: quando pronta e {@link #canStart} é verdadeiro, o mob para e entra em preparação
 * ({@link #windupTicks}) — é aí que o ataque é telegrafado. No fim da preparação, {@link #execute}.
 */
public interface MobAbility {
    /** Id do tipo no JSON (ex.: "ground_slam"). Os tipos ficam registrados em {@link MobAbilities}. */
    String type();

    int cooldownTicks();

    int windupTicks();

    boolean canStart(RpgMob mob, LivingEntity target);

    /** Começo da preparação. {@code origin} é a posição do mob nesse momento. */
    default void onStart(RpgMob mob, Vec3 origin) {}

    /** A cada tick da preparação (telegrafar o ataque). */
    default void tickWindup(RpgMob mob, int tick, Vec3 origin) {}

    void execute(RpgMob mob, LivingEntity target, Vec3 origin);
}
