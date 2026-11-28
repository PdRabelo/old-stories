package com.oldstories.poster;

import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.neoforge.event.OnDatapackSyncEvent;
import net.neoforged.neoforge.event.server.ServerStoppedEvent;

/** Cartazes no servidor: depois de um /reload, os que estão carregados são reenviados com a quest atualizada. */
public final class PosterEvents {
    private PosterEvents() {}

    @SubscribeEvent
    public static void onDatapackSync(OnDatapackSyncEvent event) {
        if (event.getPlayer() == null) {         // null = /reload (com jogador, é alguém entrando)
            PosterBlockEntity.resendAll();
        }
    }

    @SubscribeEvent
    public static void onServerStopped(ServerStoppedEvent event) {
        PosterBlockEntity.forgetAll();
    }
}
