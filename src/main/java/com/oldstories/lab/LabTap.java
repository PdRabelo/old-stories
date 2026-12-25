package com.oldstories.lab;

import javax.annotation.Nullable;

import com.oldstories.entity.BossTelemetry;
import com.oldstories.entity.GeoRpgMob;
import com.oldstories.entity.RpgMob;

import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;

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

        /** Uma habilidade telegrafada começou: bate daqui a {@code windup} ticks a até {@code radius} de {@code origin}. */
        void abilityStarted(RpgMob mob, String name, Vec3 origin, float radius, int windup, @Nullable LivingEntity target);

        /** A habilidade bateu (o dano, se houve, já saiu). */
        void abilityLanded(RpgMob mob, String name, Vec3 origin, float radius, @Nullable LivingEntity target);

        /** Um fio de raio no alvo: trava em {@code lockIn} ticks (0 = travou agora) e dispara em {@code fireIn}. */
        default void rayAimed(GeoRpgMob mob, float lead, int lockIn, int fireIn) {}

        /** O raio saiu, de {@code from} a {@code to}. */
        default void rayFired(GeoRpgMob mob, Vec3 from, Vec3 to, boolean struck, @Nullable LivingEntity target) {}

        /** O feixe apareceu: liga em {@code startIn}, apaga em {@code endIn} e gira a {@code turn} graus por segundo. */
        default void beamAimed(GeoRpgMob mob, float turn, int startIn, int endIn) {}

        /** O feixe ligado machuca neste tick, de {@code from} a {@code to}. */
        default void beamTick(GeoRpgMob mob, Vec3 from, Vec3 to, boolean struck, @Nullable LivingEntity target) {}

        /** O elemento de {@code attacker} encontrou o estado do alvo: saiu a reação {@code cast}. */
        default void reaction(LivingEntity attacker, LivingEntity target, Object cast) {}

        /** O golpe em curso travou no meio da armação por {@code ticks}: os impactos dele atrasam tudo isso. */
        default void held(GeoRpgMob mob, String anim, int ticks) {}

        /** Uma onda saiu de {@code from} para {@code dir}, a {@code step} blocos por tick, até {@code range} blocos. */
        default void waveLaunched(GeoRpgMob mob, String name, Vec3 from, Vec3 dir, double step, double range, double half) {}

        /** O salto travou o pouso: bate daqui a {@code ticks} em volta de {@code at}. */
        default void leapAimed(GeoRpgMob mob, String name, Vec3 at, int ticks) {}

        /** Golpe de arena: em {@code ticks} pega todos, menos quem estiver a até {@code safe} blocos do mob. */
        default void arenaBlow(GeoRpgMob mob, String name, double safe, int ticks) {}

        /** O risco do golpe em linha apareceu no chão: fere a até {@code half} blocos do segmento daqui a {@code ticks}. */
        default void lineMarked(GeoRpgMob mob, String name, Vec3 a, Vec3 b, double half, int ticks) {}

        /** O golpe de quem não tem linha do tempo (humanoide): sem aviso, bate na hora ({@code ranged}: soltou a flecha). */
        void swing(RpgMob mob, LivingEntity target, boolean landed, boolean ranged);
    }

    @Nullable
    private static Listener listener;

    // --- De que skill veio o dano (docs/BALANCO_COMBATE.md) ---

    /** A skill cujo efeito está acontecendo agora (só a thread do servidor mexe aqui), ou null. */
    @Nullable
    private static String skill;

    /**
     * Começa um trecho em que todo dano é da skill {@code id}; devolve o que valia antes, para o {@link #leave}. Sem
     * laboratório ligado não guarda nada.
     */
    @Nullable
    public static String enter(@Nullable Object id) {
        String before = skill;
        if (listener != null && id != null) {
            skill = id.toString();
        }
        return before;
    }

    public static void leave(@Nullable String before) {
        skill = before;
    }

    /** A skill do trecho em curso, ou null. */
    @Nullable
    public static String skill() {
        return skill;
    }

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

    public static void abilityStarted(RpgMob mob, String name, Vec3 origin, float radius, int windup,
                                      @Nullable LivingEntity target) {
        if (listener != null) listener.abilityStarted(mob, name, origin, radius, windup, target);
    }

    public static void abilityLanded(RpgMob mob, String name, Vec3 origin, float radius,
                                     @Nullable LivingEntity target) {
        if (listener != null) listener.abilityLanded(mob, name, origin, radius, target);
    }

    public static void rayAimed(GeoRpgMob mob, float lead, int lockIn, int fireIn) {
        if (listener != null) listener.rayAimed(mob, lead, lockIn, fireIn);
    }

    public static void rayFired(GeoRpgMob mob, Vec3 from, Vec3 to, boolean struck, @Nullable LivingEntity target) {
        if (listener != null) listener.rayFired(mob, from, to, struck, target);
    }

    public static void beamTick(GeoRpgMob mob, Vec3 from, Vec3 to, boolean struck, @Nullable LivingEntity target) {
        if (listener != null) listener.beamTick(mob, from, to, struck, target);
    }

    public static void beamAimed(GeoRpgMob mob, float turn, int startIn, int endIn) {
        if (listener != null) listener.beamAimed(mob, turn, startIn, endIn);
    }

    public static void reaction(LivingEntity attacker, LivingEntity target, Object cast) {
        if (listener != null) listener.reaction(attacker, target, cast);
    }

    public static void held(GeoRpgMob mob, String anim, int ticks) {
        if (listener != null) listener.held(mob, anim, ticks);
    }

    public static void waveLaunched(GeoRpgMob mob, String name, Vec3 from, Vec3 dir, double step, double range,
                                    double half) {
        if (listener != null) listener.waveLaunched(mob, name, from, dir, step, range, half);
    }

    public static void leapAimed(GeoRpgMob mob, String name, Vec3 at, int ticks) {
        if (listener != null) listener.leapAimed(mob, name, at, ticks);
    }

    public static void arenaBlow(GeoRpgMob mob, String name, double safe, int ticks) {
        if (listener != null) listener.arenaBlow(mob, name, safe, ticks);
    }

    public static void lineMarked(GeoRpgMob mob, String name, Vec3 a, Vec3 b, double half, int ticks) {
        if (listener != null) listener.lineMarked(mob, name, a, b, half, ticks);
    }

    public static void swing(RpgMob mob, LivingEntity target, boolean landed, boolean ranged) {
        if (listener != null) listener.swing(mob, target, landed, ranged);
    }
}
