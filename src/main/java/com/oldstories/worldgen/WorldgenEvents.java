package com.oldstories.worldgen;

import net.minecraft.world.level.storage.LevelResource;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.neoforge.event.server.ServerAboutToStartEvent;
import net.neoforged.neoforge.event.server.ServerStoppedEvent;

/** Abre o pacote de mundo antes de qualquer chunk ser gerado e fecha quando o servidor para. */
public final class WorldgenEvents {
    private WorldgenEvents() {}

    @SubscribeEvent
    public static void onAboutToStart(ServerAboutToStartEvent event) {
        WorldData.open(event.getServer().getWorldPath(LevelResource.ROOT).resolve("oldstories").resolve("worldgen"));
    }

    @SubscribeEvent
    public static void onStopped(ServerStoppedEvent event) {
        WorldData.close();
    }
}
