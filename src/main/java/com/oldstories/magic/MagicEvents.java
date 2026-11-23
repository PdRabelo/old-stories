package com.oldstories.magic;

import net.minecraft.server.MinecraftServer;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.neoforge.event.entity.EntityJoinLevelEvent;
import net.neoforged.neoforge.event.server.ServerStoppingEvent;
import net.neoforged.neoforge.event.tick.ServerTickEvent;

/** Anima tremores e lamaçais e limpa os blocos falsos que sobrarem. */
public final class MagicEvents {
    private MagicEvents() {}

    @SubscribeEvent
    public static void onServerTick(ServerTickEvent.Post event) {
        MinecraftServer server = event.getServer();
        Tremors.tick();
        MudPools.tick(server.overworld().getGameTime());
    }

    @SubscribeEvent
    public static void onServerStopping(ServerStoppingEvent event) {
        Tremors.clear();
        MudPools.clear();
    }

    /** Bloco falso salvo no mundo (o servidor caiu no meio de um efeito): some ao carregar. */
    @SubscribeEvent
    public static void onEntityJoin(EntityJoinLevelEvent event) {
        if (event.loadedFromDisk() && event.getEntity().getTags().contains(BlockDisplays.TAG)) {
            event.setCanceled(true);
        }
    }
}
