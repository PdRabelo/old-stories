package com.oldstories.lab;

import javax.annotation.Nullable;

import com.oldstories.entity.BossTelemetry;
import com.oldstories.entity.GeoRpgMob;

import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.phys.AABB;

/**
 * A escuta do laboratório dentro dos golpes dos mobs (docs/LAB_COMBATE.md 5.5). Sem uma luta de laboratório ativa,
 * {@link #listener} é nulo e cada gancho custa uma comparação (D12): no jogo normal nada é gravado.
 *
 * <p>Os ganchos ficam ao lado dos da {@code BossTelemetry} (que continua só para chefe), mas valem para todo mob da
 * forja: começo de golpe, a geometria de cada tick de impacto (para a ameaça contrafactual, 5.6), o desfecho de cada
 * impacto contra o alvo e as notas da IA (desistiu, voltou ao começo).
 */
public final class LabTap {
    private LabTap() {}

    /**
     * A geometria de um tick de impacto: a caixa de alcance, a fatia do arco válida neste tick ({@code lo}..{@code hi},
     * graus a partir de {@code baseYaw}) e se o arco é a volta inteira.
     */
    public record Geometry(AABB reach, float lo, float hi, float baseYaw, boolean fullCircle) {}

    public interface Listener {
        void attackStarted(GeoRpgMob mob, String anim, int index, @Nullable LivingEntity target);

        /** Um tick de impacto contra o alvo do golpe (pode haver vários numa janela). */
        void impactTick(GeoRpgMob mob, String key, Geometry geometry, @Nullable LivingEntity target);

        /** O desfecho do impacto (uma vez por impacto, como na telemetria de chefe). */
        void impact(GeoRpgMob mob, String key, BossTelemetry.Outcome outcome, double excess,
                    @Nullable LivingEntity target);

        void note(GeoRpgMob mob, String text);
    }

    @Nullable
    private static Listener listener;

    public static void set(@Nullable Listener l) {
        listener = l;
    }

    public static boolean active() {
        return listener != null;
    }

    public static void attackStarted(GeoRpgMob mob, String anim, int index, @Nullable LivingEntity target) {
        if (listener != null) listener.attackStarted(mob, anim, index, target);
    }

    public static void impactTick(GeoRpgMob mob, String key, Geometry geometry, @Nullable LivingEntity target) {
        if (listener != null) listener.impactTick(mob, key, geometry, target);
    }

    public static void impact(GeoRpgMob mob, String key, BossTelemetry.Outcome outcome, double excess,
                              @Nullable LivingEntity target) {
        if (listener != null) listener.impact(mob, key, outcome, excess, target);
    }

    public static void note(GeoRpgMob mob, String text) {
        if (listener != null) listener.note(mob, text);
    }
}
