package com.oldstories.client.melee;

import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.Optional;

import javax.annotation.Nullable;

import com.oldstories.combat.melee.BoneFx;
import com.oldstories.combat.melee.MeleeTrails;
import com.oldstories.combat.melee.SkillAnim;
import com.oldstories.combat.melee.WeaponFamilies;
import com.oldstories.combat.melee.WeaponFamily;
import com.oldstories.combat.melee.WindupMotion;
import com.oldstories.fx.client.FxClient;
import com.oldstories.network.WindupPayload;

import net.minecraft.client.Minecraft;
import net.minecraft.client.player.Input;
import net.minecraft.client.player.LocalPlayer;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.phys.Vec3;

/**
 * O golpe carregado no cliente ({@code combat.melee.WindupSpec}): em todo jogador, o brilho que corre pela arma e o rastro
 * do golpe, nos ticks da animação ({@link MeleeAnimator} desenha o corpo); no próprio, o passo e o corpo preso
 * ({@link WindupMotion}).
 */
public final class ClientWindup {
    private ClientWindup() {}

    /** O rastro começa tantos ticks antes do impacto: é a descida da arma. Na estocada ele sai no impacto. */
    private static final int TRAIL_LEAD = 2;
    /** Em quantos ticks o brilho vai do punho à ponta. */
    private static final float GLINT_RUN = 3F;

    /** O que ainda falta tocar num golpe (brilho, rastros). */
    private static final class Cues {
        final WindupPayload plan;
        final ClientDash.Playing playing;
        final WeaponFamily family;
        final boolean thrust;
        boolean prep;
        boolean glint;
        boolean trail;
        boolean off;
        boolean again;

        Cues(WindupPayload plan, ClientDash.Playing playing, WeaponFamily family, boolean thrust) {
            this.plan = plan;
            this.playing = playing;
            this.family = family;
            this.thrust = thrust;
        }
    }

    private static final Map<Integer, Cues> CUES = new HashMap<>();
    @Nullable
    private static WindupMotion motion;

    // --- Do servidor ---

    public static void onWindup(WindupPayload p) {
        Minecraft mc = Minecraft.getInstance();
        if (mc.level == null || !(mc.level.getEntity(p.entity()) instanceof Player player)) {
            return;
        }
        WeaponFamily family = WeaponFamilies.get(WeaponFamilies.current(player));
        boolean thrust = family != null && family.combo().get(0).shape().type().equals("line");
        ClientDash.Playing playing = new ClientDash.Playing(new SkillAnim(p.anim(), p.authored() + p.recover(), -1),
                p.authored() - (p.asHeavy() || thrust ? 0 : TRAIL_LEAD), p.range(), p.angle(),
                mc.level.getGameTime());
        playing.windup = p.windup();
        playing.authored = p.authored();
        if (p.asHeavy() && family != null) {
            playing.move = heavyMove(family, p);
        }
        ClientDash.put(p.entity(), playing);
        if (family == null) {
            CUES.remove(p.entity());
        } else {
            CUES.put(p.entity(), new Cues(p, playing, family, thrust));
        }
        if (player == mc.player) {
            ClientDash.yield(mc.player);
            ClientLeap.yield();
            motion = new WindupMotion(p);
        }
    }

    /** O pesado da arma no alcance da skill, com o preparo da animação dela: o rastro segue os acertos dele. */
    private static WeaponFamily.Move heavyMove(WeaponFamily family, WindupPayload p) {
        WeaponFamily.Move h = family.heavy();
        WeaponFamily.Shape s = h.shape();
        return new WeaponFamily.Move("", p.authored(), h.active(), h.recover(), h.power(),
                new WeaponFamily.Shape(s.type(), s.type().equals("arc") ? p.angle() : s.angle(), p.range(), s.width(),
                        s.radius(), s.offset()), h.maxTargets(), 0F, -1, h.effect(), h.strikes(), h.offhand(),
                h.backstab(), h.interrupt());
    }

    // --- O tick (antes da física do jogador) ---

    static void tick(LocalPlayer player) {
        if (Minecraft.getInstance().isPaused()) {
            return;
        }
        long now = player.level().getGameTime();
        CUES.entrySet().removeIf(entry -> {
            Cues c = entry.getValue();
            if (ClientDash.playing(entry.getKey()) != c.playing
                    || !(player.level().getEntity(entry.getKey()) instanceof Player who)) {
                return true;                            // acabou, ou foi cortado
            }
            cues(who, c, c.playing.elapsed(now, 0F));
            return false;
        });
        WindupMotion m = motion;
        if (m != null) {
            m.tick(player);
            if (m.finished()) {
                motion = null;
            }
        }
    }

    private static void cues(Player who, Cues c, float at) {
        WindupPayload p = c.plan;
        Optional<WeaponFamily.Offhand> off = p.asHeavy() ? c.family.heavy().offhand() : Optional.empty();
        if (!c.prep) {
            c.prep = true;
            java.util.Set<net.minecraft.resources.ResourceLocation> heard = new java.util.HashSet<>();
            p.prepFx().forEach(f -> FxClient.playOnBoneLocal(f.fx(), who, f.bone(), f.at().orElse(Vec3.ZERO),
                    who.getLookAngle(), !heard.add(f.fx())));       // o mesmo nas duas mãos soa uma vez
        }
        if (!c.glint && at >= p.glintAt()) {
            c.glint = true;
            p.glintFx().ifPresent(fx -> {
                double blade = c.family.trail().map(WeaponFamily.Trail::length).orElse(1F) * 16.0;
                FxClient.playOnBoneLocal(fx, who, MeleeTrails.GLINT_MAIN, MeleeTrails.BLADE.scale(blade),
                        who.getLookAngle());
                if (off.isPresent() || c.family.paired()) {
                    FxClient.playOnBoneLocal(fx, who, MeleeTrails.GLINT_OFF, MeleeTrails.BLADE.scale(blade),
                            who.getLookAngle());
                }
            });
        }
        if (!c.trail && p.range() > 0F && at >= c.playing.strikeAt) {   // alcance 0 = gesto sem golpe
            c.trail = true;
            trail(who, c, MeleeTrails.MAIN_HAND, false);
        }
        if (!c.off && off.isPresent() && at >= p.authored() + off.get().delay()) {
            c.off = true;
            trail(who, c, MeleeTrails.OFF_HAND, false);
        }
        if (!c.again && p.again() > 0 && at >= p.authored() + p.again() - 1) {
            c.again = true;
            c.playing.strikeAt = p.authored() + p.again() - 1;
            trail(who, c, MeleeTrails.MAIN_HAND, true);     // a arrancada tem o som dela
        }
    }

    private static void trail(Player who, Cues c, String bone, boolean mute) {
        WeaponFamily.Move move = c.playing.move != null ? c.playing.move
                : MeleeTrails.skillMove(c.family, c.playing.strikeAt, c.plan.range(), c.plan.angle());
        c.family.trail().ifPresent(t -> FxClient.playOnBoneLocal(t.fx(), who, bone, MeleeTrails.tip(c.family, move),
                who.getLookAngle(), mute));
        for (BoneFx f : mute ? List.<BoneFx>of() : c.plan.swingFx()) {
            boolean off = bone.equals(MeleeTrails.OFF_HAND);
            FxClient.playOnBoneLocal(f.fx(), who, f.bone().equals(MeleeTrails.MAIN_HAND) ? bone
                            : off && f.bone().equals(BoneFx.BLADE) ? BoneFx.BLADE_OFF
                            : off && f.bone().equals(BoneFx.EDGE) ? BoneFx.EDGE_OFF : f.bone(),
                    f.bone().equals(MeleeTrails.MAIN_HAND) ? MeleeTrails.tip(c.family, move) : f.at().orElse(Vec3.ZERO),
                    who.getLookAngle());
        }
    }

    /** Onde o brilho está na lâmina: 0 no punho, 1 na ponta; negativo = não há brilho agora. */
    static float glint(Player player, float partial) {
        Cues c = CUES.get(player.getId());
        if (c == null || c.plan.glintFx().isEmpty()) {
            return -1F;
        }
        float at = c.playing.elapsed(player.level().getGameTime(), partial) - c.plan.glintAt();
        return at < -1F ? -1F : Math.min(1F, Math.max(0F, at) / GLINT_RUN);
    }

    // --- O próprio jogador ---

    /** Outra skill do próprio jogador cortou a recuperação desta. */
    static void yield() {
        motion = null;
    }

    static boolean locked() {
        return motion != null;
    }

    static boolean canDodge() {
        return motion == null || motion.canDodge();
    }

    /** O servidor cortou o golpe, ou a esquiva saiu. */
    static void stopped(int entity) {
        CUES.remove(entity);
        LocalPlayer player = Minecraft.getInstance().player;
        if (player != null && player.getId() == entity) {
            motion = null;
        }
    }

    static void dodged(LocalPlayer player) {
        if (motion != null) {
            stopped(player.getId());
            ClientDash.remove(player.getId());
        }
    }

    static void onInput(Input input) {
        WindupMotion m = motion;
        if (m == null) {
            return;
        }
        input.forwardImpulse *= m.moveFactor();
        input.leftImpulse *= m.moveFactor();
        if (m.rooted()) {
            input.jumping = false;
        }
    }

    static void reset() {
        motion = null;
        CUES.clear();
    }
}
