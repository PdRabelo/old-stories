package com.oldstories.client.melee;

import java.util.HashSet;
import java.util.Set;

import javax.annotation.Nullable;

import com.oldstories.combat.melee.LeapMotion;
import com.oldstories.combat.melee.MeleeTrails;
import com.oldstories.combat.melee.SkillAnim;
import com.oldstories.combat.melee.WeaponFamilies;
import com.oldstories.combat.melee.WeaponFamily;
import com.oldstories.fx.client.FxClient;
import com.oldstories.network.LeapLandPayload;
import com.oldstories.network.LeapPayload;

import net.minecraft.client.Minecraft;
import net.minecraft.client.player.Input;
import net.minecraft.client.player.LocalPlayer;
import net.minecraft.world.entity.player.Player;
import net.neoforged.neoforge.network.PacketDistributor;

/** O salto das skills no cliente ({@link LeapPayload}): a animação de todos, e o corpo do jogador local ({@link LeapMotion}). */
public final class ClientLeap {
    private ClientLeap() {}

    /** O rastro da arma grava daqui até o impacto. */
    private static final int TRAIL_LEAD = 2;

    private record Falling(LeapPayload plan, ClientDash.Playing playing) {}

    /** Quem está caindo e ainda não tocou o rastro. */
    private static final Set<Falling> TRAILS = new HashSet<>();
    @Nullable
    private static LeapMotion motion;

    public static void onLeap(LeapPayload p) {
        Minecraft mc = Minecraft.getInstance();
        if (mc.level == null || !(mc.level.getEntity(p.entity()) instanceof Player who)) {
            return;
        }
        WeaponFamily family = WeaponFamilies.get(WeaponFamilies.current(who));
        WeaponFamily.Shape shape = family == null ? null : family.heavy().shape();
        // antes de cair ele espera no fim da queda, por mais fundo que seja o chão
        ClientDash.Playing playing = new ClientDash.Playing(new SkillAnim(p.anim(), p.impact(), p.impact() - 1),
                p.impact() - TRAIL_LEAD, shape == null ? 0F : shape.reach(), shape == null ? 0F : shape.angle(),
                mc.level.getGameTime());
        ClientDash.put(p.entity(), playing);
        if (family != null) {
            TRAILS.add(new Falling(p, playing));
        }
        if (who == mc.player) {
            ClientDash.yield(mc.player);
            ClientWindup.yield();
            motion = new LeapMotion(p, who.position());
        }
    }

    static void tick(LocalPlayer player) {
        if (Minecraft.getInstance().isPaused()) {
            return;
        }
        long now = player.level().getGameTime();
        TRAILS.removeIf(f -> {
            if (ClientDash.playing(f.plan.entity()) != f.playing
                    || !(player.level().getEntity(f.plan.entity()) instanceof Player who)) {
                return true;
            }
            if (f.playing.elapsed(now, 0F) < f.playing.strikeAt) {
                return false;
            }
            WeaponFamily family = WeaponFamilies.get(WeaponFamilies.current(who));
            if (family != null) {
                family.trail().ifPresent(t -> FxClient.playOnBoneLocal(t.fx(), who, MeleeTrails.MAIN_HAND,
                        MeleeTrails.tip(family, MeleeTrails.skillMove(family, f.playing.strikeAt, f.playing.range,
                                f.playing.angle)), who.getLookAngle(), true));
            }
            return true;
        });
        LeapMotion m = motion;
        if (m == null) {
            return;
        }
        if (m.tick(player)) {
            LeapPayload p = m.plan();
            PacketDistributor.sendToServer(LeapLandPayload.INSTANCE);
            ClientDash.put(player.getId(), new ClientDash.Playing(new SkillAnim(p.anim(), p.impact() + p.recover(), -1), 0, 0F,
                    0F, now - p.impact()));
        }
        if (m.finished()) {
            motion = null;
        }
    }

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

    /** O servidor cortou o salto. */
    static void stopped(int entity) {
        LocalPlayer player = Minecraft.getInstance().player;
        if (player != null && player.getId() == entity) {
            motion = null;
        }
    }

    static void dodged(LocalPlayer player) {
        if (motion != null) {
            motion = null;
            ClientDash.remove(player.getId());
        }
    }

    static void onInput(Input input) {
        LeapMotion m = motion;
        if (m == null) {
            return;
        }
        input.forwardImpulse *= m.moveFactor();
        input.leftImpulse *= m.moveFactor();
        if (m.rooted()) {
            input.jumping = false;
            input.shiftKeyDown = false;
        }
    }

    static void reset() {
        motion = null;
        TRAILS.clear();
    }
}
