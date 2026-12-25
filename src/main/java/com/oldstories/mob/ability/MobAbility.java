package com.oldstories.mob.ability;

import java.util.Optional;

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

    /**
     * Animação do modelo tocada do começo da preparação até {@link #animTicks()} (campo "anim" do
     * JSON). Mobs com modelo próprio telegrafam a habilidade com ela; sem isso o mob só ficaria
     * parado. Mobs sem modelo (humanoides) ignoram.
     */
    default Optional<String> anim() {
        return Optional.empty();
    }

    /** Por quantos ticks a animação da habilidade toca (o padrão cobre a preparação e o impacto). */
    default int animTicks() {
        return windupTicks() + 10;
    }

    boolean canStart(RpgMob mob, LivingEntity target);

    /** Fere quem estiver até {@link #radius()} do ponto quando bate? (O laboratório de combate conta como golpe.) */
    default boolean hurts() {
        return false;
    }

    /** O raio da área, em blocos (0 = sem área). */
    default float radius() {
        return 0F;
    }

    /**
     * Ponto de referência da habilidade, guardado no começo da preparação e passado a {@link #tickWindup} e
     * {@link #execute}. Por padrão é onde o mob está; habilidades de mobs voadores usam o ponto do chão do alvo.
     */
    default Vec3 targetOrigin(RpgMob mob, LivingEntity target) {
        return mob.position();
    }

    /** Começo da preparação. {@code origin} é a posição do mob nesse momento. */
    default void onStart(RpgMob mob, Vec3 origin) {}

    /** A cada tick da preparação (telegrafar o ataque). */
    default void tickWindup(RpgMob mob, int tick, Vec3 origin) {}

    void execute(RpgMob mob, LivingEntity target, Vec3 origin);
}
