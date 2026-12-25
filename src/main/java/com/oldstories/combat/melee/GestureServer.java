package com.oldstories.combat.melee;

import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.UUID;
import java.util.concurrent.ConcurrentHashMap;

import com.oldstories.fx.FxNet;
import com.oldstories.network.SkillAnimPayload;
import com.oldstories.network.WindupPayload;
import com.oldstories.skill.SkillManager;
import com.oldstories.spell.SkillRun;

import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.phys.Vec3;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.neoforge.event.entity.player.PlayerEvent;
import net.neoforged.neoforge.event.tick.PlayerTickEvent;
import net.neoforged.neoforge.network.PacketDistributor;

/**
 * O gesto sem golpe no servidor ({@link GestureSpec}): manda animar, toca as batidas, corta o preparo de quem foi atordoado
 * ou empurrado com força e prende as outras ações até o fim. No cliente é um {@link WindupPayload} sem rastro de lâmina.
 */
public final class GestureServer {
    private GestureServer() {}

    /** O servidor solta as ações antes do fim da recuperação: o clique do cliente chega pela rede. */
    private static final int SLACK = 2;

    private static final class Entry {
        final SkillRun run;
        final GestureSpec spec;
        final ResourceLocation family;
        final int cast;
        int ticks;
        /** Ticks desde o fim do preparo (-1 = preparo). */
        int after = -1;

        Entry(SkillRun run, GestureSpec spec, ResourceLocation family, int cast) {
            this.run = run;
            this.spec = spec;
            this.family = family;
            this.cast = cast;
        }
    }

    private static final Map<UUID, Entry> ENTRIES = new ConcurrentHashMap<>();

    /** A conjuração começou: anima. */
    public static void prepare(ServerPlayer player, GestureSpec spec, SkillRun run, int castTicks) {
        ResourceLocation family = WeaponFamilies.current(player);
        WeaponFamily weapon = WeaponFamilies.get(family);
        if (weapon == null || player.isPassenger()) {
            return;
        }
        ENTRIES.put(player.getUUID(), new Entry(run, spec, family, castTicks));
        PacketDistributor.sendToPlayersTrackingEntityAndSelf(player, new WindupPayload(player.getId(), spec.anim(),
                castTicks, spec.windup(), spec.freeze(), spec.recover(), 0F, Optional.empty(), 0, 0, false, 0F, 0F, -1, -1,
                BoneFx.resolve(spec.prepFx(), weapon, null), List.of()));
    }

    /** A conjuração foi cortada (esquiva, atordoamento, falta de stamina). */
    public static void canceled(ServerPlayer player, SkillRun run) {
        Entry e = ENTRIES.get(player.getUUID());
        if (e != null && e.run == run) {
            end(player, e, true);
        }
    }

    /** A skill saiu (já paga): começa a recuperação. */
    public static void release(ServerPlayer player, SkillRun run) {
        Entry e = ENTRIES.get(player.getUUID());
        if (e != null && e.run == run && e.after < 0) {
            e.after = 0;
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
        if (e.after >= 0) {
            boolean broken = !player.isAlive() || player.isSpectator() || player.isPassenger()
                    || WeaponEffects.isStunned(player);
            if (broken || ++e.after >= e.spec.recover()) {
                end(player, e, broken);
            }
            return;
        }
        if (e.run.finished()) {
            end(player, e, true);
            return;
        }
        if (WeaponEffects.isStunned(player) || player.isPassenger() || shoved(player, e)
                || !e.family.equals(WeaponFamilies.current(player))) {
            SkillManager.breakCast(player, e.run);
            return;
        }
        e.ticks++;
        e.spec.beatFx().ifPresent(fx -> {
            for (int beat : e.spec.beats()) {
                if (e.spec.beatAt(beat, e.cast) == e.ticks) {
                    FxNet.play(player.serverLevel(), fx, player.position(),
                            Vec3.directionFromRotation(0F, player.getYRot()), 0F, null, player, List.of());
                }
            }
        });
    }

    private static boolean shoved(ServerPlayer player, Entry e) {
        return player.hurtMarked && !WarriorStates.unshakable(player) && player.getDeltaMovement().length() >= e.spec.breakPush();
    }

    private static void end(ServerPlayer player, Entry e, boolean canceled) {
        ENTRIES.remove(player.getUUID(), e);
        if (canceled) {
            PacketDistributor.sendToPlayersTrackingEntityAndSelf(player, SkillAnimPayload.stop(player.getId()));
        }
    }

    // --- O que os outros sistemas perguntam ---

    /** No gesto ou se recuperando: nem golpe comum nem outra skill. */
    public static boolean locked(Player player) {
        Entry e = ENTRIES.get(player.getUUID());
        return e != null && e.after < e.spec.recover() - SLACK;
    }

    /** O corpo segura outra skill: tudo, menos o fim da recuperação (docs/BALANCO_COMBATE.md 8). */
    static boolean blocksSkill(Player player) {
        Entry e = ENTRIES.get(player.getUUID());
        return e != null && locked(player) && e.after < e.spec.freeze() + MeleeRules.get().cancel().skillFrom();
    }

    /** Outra skill cortou a recuperação: a animação dela troca a daqui, sem aviso de parar. */
    static void yield(ServerPlayer player) {
        Entry e = ENTRIES.get(player.getUUID());
        if (e != null) {
            end(player, e, false);
        }
    }

    /** A esquiva cancela o preparo e corta a recuperação; só o tick em que a skill sai a segura. */
    public static boolean canDodge(Player player) {
        Entry e = ENTRIES.get(player.getUUID());
        return e == null || e.after != 0;
    }

    /** A esquiva saiu. O preparo quem cancela é o {@code SkillManager}. */
    public static void cancel(ServerPlayer player) {
        Entry e = ENTRIES.get(player.getUUID());
        if (e != null) {
            end(player, e, true);
        }
    }

    @SubscribeEvent
    public static void onLogout(PlayerEvent.PlayerLoggedOutEvent event) {
        ENTRIES.remove(event.getEntity().getUUID());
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
