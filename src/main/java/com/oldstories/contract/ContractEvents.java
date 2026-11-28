package com.oldstories.contract;

import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.neoforge.event.tick.ServerTickEvent;

/** Os quadros de contratos conferem a troca de janela a cada 10 s ({@link ContractBoards#tick}). */
public final class ContractEvents {
    private ContractEvents() {}

    @SubscribeEvent
    public static void onServerTick(ServerTickEvent.Post event) {
        ContractBoards.tick(event.getServer());
    }
}
