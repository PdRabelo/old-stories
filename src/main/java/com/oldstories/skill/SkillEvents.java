package com.oldstories.skill;

import net.minecraft.server.level.ServerPlayer;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.neoforge.event.OnDatapackSyncEvent;
import net.neoforged.neoforge.event.entity.player.PlayerEvent;
import net.neoforged.neoforge.event.tick.PlayerTickEvent;

/** Liga os eventos do jogo ao sistema de skills. Lado do servidor. */
public final class SkillEvents {
    private SkillEvents() {}

    @SubscribeEvent
    public static void onPlayerTick(PlayerTickEvent.Post event) {
        if (event.getEntity() instanceof ServerPlayer player) {
            SkillManager.tick(player);
        }
    }

    // Esquiva, escudo e interrupção por dano ficam no DamagePipeline.

    @SubscribeEvent
    public static void onLogin(PlayerEvent.PlayerLoggedInEvent event) {
        if (event.getEntity() instanceof ServerPlayer player) {
            SkillManager.sync(player);
        }
    }

    /** Ao entrar e a cada /reload: as skills, classes e árvores podem ter mudado, então reenvia a barra e a árvore. */
    @SubscribeEvent
    public static void onDatapackSync(OnDatapackSyncEvent event) {
        event.getRelevantPlayers().forEach(player -> {
            SkillManager.sync(player);
            SkillTrees.syncTree(player);
        });
    }

    @SubscribeEvent
    public static void onRespawn(PlayerEvent.PlayerRespawnEvent event) {
        if (event.getEntity() instanceof ServerPlayer player) {
            SkillManager.sync(player);
        }
    }
}
