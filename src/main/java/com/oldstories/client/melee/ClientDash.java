package com.oldstories.client.melee;

import java.util.HashMap;
import java.util.Map;

import javax.annotation.Nullable;

import com.oldstories.combat.melee.DashMotion;
import com.oldstories.combat.melee.MeleeTrails;
import com.oldstories.combat.melee.SkillAnim;
import com.oldstories.combat.melee.WeaponFamilies;
import com.oldstories.combat.melee.WeaponFamily;
import com.oldstories.fx.client.FxClient;
import com.oldstories.network.DashArrivePayload;
import com.oldstories.network.DashPayload;
import com.oldstories.network.DashStopPayload;
import com.oldstories.network.SkillAnimPayload;

import net.minecraft.client.Minecraft;
import net.minecraft.client.player.Input;
import net.minecraft.client.player.LocalPlayer;
import net.neoforged.neoforge.network.PacketDistributor;

/**
 * As skills corporais no cliente (docs/CLASSE_GUERREIRO.md): a corrida do jogador local ({@link DashMotion}; o movimento
 * é do cliente) e as animações de skill de todos ({@link MeleeAnimator} desenha).
 */
public final class ClientDash {
    private ClientDash() {}

    /** Laço sem fim conhecido (o pacote de parar se perdeu com a entidade): some depois disto. */
    private static final int LOOP_LIMIT = 200;

    /** Uma animação de skill em andamento. */
    static final class Playing {
        final SkillAnim anim;
        /** O tick da animação em que o rastro grava (o golpe carregado de dois impactos o muda no segundo). */
        int strikeAt;
        final float range;
        final float angle;
        long start;
        /** Pausa no impacto: até quando, e o ponto em que parou. */
        long pausedUntil;
        float pausedAt;
        /** Golpe carregado: ticks de verdade até o impacto, e os da animação (o preparo estica ou encurta). 0 = não é. */
        int windup;
        int authored;
        /** O golpe que o rastro lê, quando não é o da skill (o pesado da arma). */
        @Nullable WeaponFamily.Move move;

        Playing(SkillAnim anim, int strikeAt, float range, float angle, long start) {
            this.anim = anim;
            this.strikeAt = strikeAt + anim.from();
            this.range = range;
            this.angle = angle;
            this.start = start - anim.from();
        }

        float elapsed(long now, float partial) {
            return now < pausedUntil ? pausedAt : anim.at(stretched(now - start + partial));
        }

        private float stretched(float t) {
            if (authored <= 0) {
                return t;
            }
            return t < windup ? Math.max(0F, t) * authored / windup : t - windup + authored;
        }

        boolean over(long now) {
            return now - start >= (anim.loops() ? LOOP_LIMIT : anim.length() - authored + windup);
        }
    }

    private static final Map<Integer, Playing> PLAYING = new HashMap<>();
    @Nullable
    private static DashMotion motion;

    // --- Do servidor ---

    public static void onDash(DashPayload payload) {
        LocalPlayer player = Minecraft.getInstance().player;
        if (player == null) {
            return;
        }
        ClientWindup.yield();                          // a corrida cortou a recuperação de outra skill
        ClientLeap.yield();
        motion = new DashMotion(payload);
        DashMotion.stepUp(player, true);
        play(player, payload.runAnim(), 0, 0F, 0F);
    }

    public static void onAnim(SkillAnimPayload payload) {
        Minecraft mc = Minecraft.getInstance();
        if (mc.level == null) {
            return;
        }
        if (payload.anim().isEmpty()) {
            PLAYING.remove(payload.entity());
            ClientWindup.stopped(payload.entity());
            ClientLeap.stopped(payload.entity());
        } else {
            PLAYING.put(payload.entity(), new Playing(payload.anim().get(), payload.strikeAt(), payload.range(),
                    payload.angle(), mc.level.getGameTime() - payload.age()));
        }
    }

    /** O servidor parou a corrida: a prensa na parede, ou um mob grande demais. */
    public static void onStop(DashStopPayload payload) {
        LocalPlayer player = Minecraft.getInstance().player;
        DashMotion m = motion;
        if (player == null || m == null) {
            return;
        }
        DashPayload plan = m.plan();
        m.stop(player, payload.freeze());
        DashMotion.stepUp(player, false);
        play(player, payload.anim().orElse(plan.strikeAnim()), plan.strikeDelay(),
                plan.trail().equals("blade") ? plan.range() : 0F, plan.angle());
    }

    /** Outra skill do próprio jogador começou (o Golpe de Escudo do fim do Avanço): a corrida solta o corpo. */
    static void yield(LocalPlayer player) {
        if (motion != null) {
            motion = null;
            DashMotion.stepUp(player, false);
        }
    }

    static void put(int entity, Playing playing) {
        PLAYING.put(entity, playing);
    }

    static void remove(int entity) {
        PLAYING.remove(entity);
    }

    private static void play(LocalPlayer player, SkillAnim anim, int strikeAt, float range, float angle) {
        PLAYING.put(player.getId(), new Playing(anim, strikeAt, range, angle, player.level().getGameTime()));
    }

    // --- O tick (antes da física do jogador) ---

    static void tick(LocalPlayer player) {
        long now = player.level().getGameTime();
        PLAYING.values().removeIf(p -> p.over(now));
        DashMotion m = motion;
        if (m == null || Minecraft.getInstance().isPaused()) {
            return;
        }
        DashPayload plan = m.plan();
        if (m.tick(player)) {
            DashMotion.stepUp(player, false);
            PacketDistributor.sendToServer(new DashArrivePayload(m.target()));
            play(player, plan.strikeAnim(), plan.strikeDelay(), plan.trail().equals("blade") ? plan.range() : 0F,
                    plan.angle());
        }
        if (m.finished()) {
            stop(player);
            return;
        }
        if (plan.trail().equals("sound") ? m.after() < 0 && m.ticks() == Math.max(1, plan.delay())
                : plan.trail().equals("blade") && m.after() == plan.strikeDelay() - 1) {
            WeaponFamily family = WeaponFamilies.get(WeaponFamilies.current(player));
            if (family != null) {
                family.trail().ifPresent(trail -> FxClient.playOnBoneLocal(trail.fx(), player, MeleeTrails.MAIN_HAND,
                        MeleeTrails.tip(family, MeleeTrails.skillMove(family, plan.strikeDelay(), plan.range(),
                                plan.angle())), plan.dir()));
            }
        }
    }

    /** A corrida acabou (a chegada, se já começou, termina de tocar), ou foi cortada no meio. */
    private static void stop(LocalPlayer player) {
        DashMotion m = motion;
        motion = null;
        DashMotion.stepUp(player, false);
        if (m != null && m.after() <= m.plan().strikeDelay()) {
            PLAYING.remove(player.getId());
        }
    }

    /** A esquiva saiu: a recuperação acaba. */
    static void dodged(LocalPlayer player) {
        if (motion != null) {
            motion = null;
            PLAYING.remove(player.getId());
        }
    }

    /** O golpe da chegada acertou: a animação para por uns ticks. */
    static void hitstop(int ticks) {
        Minecraft mc = Minecraft.getInstance();
        Playing p = mc.player == null ? null : PLAYING.get(mc.player.getId());
        if (p == null || p.anim.loops() || mc.level == null || ticks <= 0) {
            return;
        }
        long now = mc.level.getGameTime();
        if (now >= p.pausedUntil) {
            p.pausedAt = p.anim.at(now - p.start);
            p.pausedUntil = now + ticks;
            p.start += ticks;
        }
    }

    // --- O que os outros perguntam ---

    static boolean locked() {
        return motion != null;
    }

    static boolean canDodge() {
        return motion == null || motion.canDodge();
    }

    static void onInput(Input input) {
        DashMotion m = motion;
        if (m == null) {
            return;
        }
        input.forwardImpulse *= m.moveFactor();
        input.leftImpulse *= m.moveFactor();
        if (m.rooted()) {
            input.jumping = false;
            input.shiftKeyDown = false;             // agachado, o jogo seguraria o jogador na beira
        }
    }

    @Nullable
    static Playing playing(int entityId) {
        return PLAYING.get(entityId);
    }

    static void reset() {
        motion = null;
        PLAYING.clear();
    }
}
