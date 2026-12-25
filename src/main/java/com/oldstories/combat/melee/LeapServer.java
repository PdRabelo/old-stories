package com.oldstories.combat.melee;

import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.UUID;
import java.util.concurrent.ConcurrentHashMap;

import com.oldstories.fx.FxNet;
import com.oldstories.network.LeapPayload;
import com.oldstories.network.SkillAnimPayload;
import com.oldstories.skill.SkillManager;

import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.phys.Vec3;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.neoforge.event.entity.living.LivingFallEvent;
import net.neoforged.neoforge.event.entity.player.PlayerEvent;
import net.neoforged.neoforge.event.tick.PlayerTickEvent;
import net.neoforged.neoforge.network.PacketDistributor;

/**
 * O salto das skills no servidor ({@link LeapSpec}): manda o corpo pular ({@link LeapPayload}), tira o dano de queda e, quando
 * ele avisa que caiu, bate em volta de onde o servidor o vê. Cortado no meio (atordoado, morto, fora do jogo), nada sai e a
 * marca do chão some.
 */
public final class LeapServer {
    private LeapServer() {}

    /** O servidor solta as ações antes do fim da recuperação: o clique do cliente chega pela rede. */
    private static final int SLACK = 2;
    /** Ticks além do previsto à espera do aviso da queda. */
    private static final int GRACE = 100;

    private static final class Entry {
        final LeapSpec spec;
        final ResourceLocation skill;
        final ResourceLocation familyId;
        final WeaponFamily family;
        final Vec3 target;
        int ticks;
        /** O corpo avisou que caiu. */
        boolean landed;
        /** Ticks desde o impacto (-1 = no salto). */
        int after = -1;

        Entry(LeapSpec spec, ResourceLocation skill, ResourceLocation familyId, WeaponFamily family, Vec3 target) {
            this.spec = spec;
            this.skill = skill;
            this.familyId = familyId;
            this.family = family;
            this.target = target;
        }
    }

    private static final Map<UUID, Entry> ENTRIES = new ConcurrentHashMap<>();

    public static void start(ServerPlayer player, LeapSpec spec, ResourceLocation skill, Vec3 target) {
        ResourceLocation familyId = WeaponFamilies.current(player);
        WeaponFamily family = WeaponFamilies.get(familyId);
        if (family == null || player.isPassenger()) {
            return;
        }
        cancel(player);
        ENTRIES.put(player.getUUID(), new Entry(spec, skill, familyId, family, target));
        LeapSpec.Body body = spec.body();
        PacketDistributor.sendToPlayersTrackingEntityAndSelf(player, new LeapPayload(player.getId(), body.anim(), target,
                body.crouch(), body.freeze(), body.recover(), spec.height(), spec.path()));
        spec.fx().mark().ifPresent(fx -> FxNet.play(player.serverLevel(), fx, target, facing(player), spec.radius(), null,
                player, List.of()));
    }

    private static Vec3 facing(Player player) {
        return Vec3.directionFromRotation(0F, player.getYRot());
    }

    /** O corpo chegou ao chão. O golpe sai no tick do jogador. */
    public static void landed(ServerPlayer player) {
        Entry e = ENTRIES.get(player.getUUID());
        if (e != null && e.after < 0 && e.ticks > e.spec.body().crouch()) {
            e.landed = true;
        }
    }

    @SubscribeEvent
    public static void onPlayerTick(PlayerTickEvent.Post event) {
        if (!(event.getEntity() instanceof ServerPlayer player)) {
            return;
        }
        Entry e = ENTRIES.get(player.getUUID());
        if (e == null) {
            return;
        }
        if (!player.isAlive() || player.isSpectator() || player.isPassenger() || WeaponEffects.isStunned(player)) {
            cancel(player);
            return;
        }
        player.resetFallDistance();
        if (e.after >= 0) {
            if (++e.after >= e.spec.body().recover()) {
                ENTRIES.remove(player.getUUID(), e);
            }
            return;
        }
        e.ticks++;
        if (e.ticks == e.spec.body().crouch() + 1) {
            LeapSpec.Fxs fx = e.spec.fx();
            fx.jump().ifPresent(id -> FxNet.play(player.serverLevel(), id, player.position(), facing(player), 0F, null, player,
                    List.of()));
            fx.air().ifPresent(id -> FxNet.play(player.serverLevel(), id, player.position(), facing(player), 0F, player,
                    player, List.of()));
        }
        if (e.landed) {
            impact(player, e);
        } else if (e.ticks > e.spec.impact() + GRACE) {
            cancel(player);
        }
    }

    private static void impact(ServerPlayer player, Entry e) {
        e.after = 0;
        clearFx(player, e);
        LeapSpec.Body body = e.spec.body();
        PacketDistributor.sendToPlayersTrackingEntity(player, new SkillAnimPayload(player.getId(),
                Optional.of(new SkillAnim(body.anim(), e.spec.impact() + body.recover(), -1)), 0, 0F, 0F, e.spec.impact()));
        double floor = WindupServer.ground(player.level(), player, player.position(), 0.6, 1.0);
        Vec3 at = Double.isNaN(floor) ? player.position() : new Vec3(player.getX(), floor, player.getZ());
        e.spec.fx().land().ifPresent(fx -> FxNet.play(player.serverLevel(), fx, at, facing(player), e.spec.radius(), null, player,
                List.of()));
        MeleeStrike.skillHit(player, e.familyId, e.family, e.spec.strike(),
                MeleeStrike.findTargets(player, e.spec.strike().shape(), player.getYRot(), 0F, java.util.Set.of()),
                new HashSet<>(), true);
        SkillManager.openRepeat(player, e.skill, e.spec.again());
    }

    /** O que ainda toca do salto: a marca no chão e o vento preso ao corpo. */
    private static void clearFx(ServerPlayer player, Entry e) {
        e.spec.fx().mark().ifPresent(fx -> FxNet.release(player, fx, true));
        e.spec.fx().air().ifPresent(fx -> FxNet.release(player, fx, false));
    }

    // --- Sem dano de queda ---

    @SubscribeEvent
    public static void onFall(LivingFallEvent event) {
        if (event.getEntity() instanceof ServerPlayer player && ENTRIES.containsKey(player.getUUID())) {
            event.setCanceled(true);
        }
    }

    // --- O que os outros sistemas perguntam ---

    public static boolean locked(Player player) {
        Entry e = ENTRIES.get(player.getUUID());
        return e != null && e.after < e.spec.body().recover() - SLACK;
    }

    /** O corpo segura outra skill: tudo, menos o fim da recuperação (docs/BALANCO_COMBATE.md 8). */
    static boolean blocksSkill(Player player) {
        Entry e = ENTRIES.get(player.getUUID());
        return e != null && locked(player) && e.after < e.spec.body().freeze() + MeleeRules.get().cancel().skillFrom();
    }

    /** Outra skill cortou a recuperação: a animação dela troca a daqui, sem aviso de parar. */
    static void yield(ServerPlayer player) {
        Entry e = ENTRIES.get(player.getUUID());
        if (e != null) {
            ENTRIES.remove(player.getUUID(), e);
        }
    }

    public static boolean canDodge(Player player) {
        Entry e = ENTRIES.get(player.getUUID());
        return e == null || e.after >= e.spec.body().freeze() - SLACK && e.after >= 0;
    }

    /** Acaba já; ainda no salto, nada bate. */
    public static void cancel(ServerPlayer player) {
        Entry e = ENTRIES.remove(player.getUUID());
        if (e == null) {
            return;
        }
        if (e.after < 0) {
            clearFx(player, e);
        }
        PacketDistributor.sendToPlayersTrackingEntityAndSelf(player, SkillAnimPayload.stop(player.getId()));
    }

    @SubscribeEvent
    public static void onLogout(PlayerEvent.PlayerLoggedOutEvent event) {
        if (event.getEntity() instanceof ServerPlayer player) {
            cancel(player);
        }
    }

    @SubscribeEvent
    public static void onRespawn(PlayerEvent.PlayerRespawnEvent event) {
        ENTRIES.remove(event.getEntity().getUUID());
    }

    @SubscribeEvent
    public static void onChangeDimension(PlayerEvent.PlayerChangedDimensionEvent event) {
        if (event.getEntity() instanceof ServerPlayer player) {
            cancel(player);
        }
    }
}
