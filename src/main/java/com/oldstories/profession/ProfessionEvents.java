package com.oldstories.profession;

import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.neoforge.event.OnDatapackSyncEvent;

/** Liga as profissões aos eventos do jogo. Lado do servidor. */
public final class ProfessionEvents {
    private ProfessionEvents() {}

    /** Ao entrar e a cada /reload: nomes, curvas e desbloqueios vêm do JSON e podem ter mudado. */
    @SubscribeEvent
    public static void onDatapackSync(OnDatapackSyncEvent event) {
        event.getRelevantPlayers().forEach(ProfessionManager::sync);
    }
}
