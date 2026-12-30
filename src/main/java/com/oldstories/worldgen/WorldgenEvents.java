package com.oldstories.worldgen;

import net.minecraft.core.BlockPos;
import net.minecraft.world.level.GameRules;
import net.minecraft.world.level.storage.LevelResource;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.neoforge.event.server.ServerAboutToStartEvent;
import net.neoforged.neoforge.event.server.ServerStartedEvent;
import net.neoforged.neoforge.event.server.ServerStoppedEvent;

/** Abre o pacote de mundo antes de qualquer chunk ser gerado e fecha quando o servidor para. */
public final class WorldgenEvents {
    private WorldgenEvents() {}

    @SubscribeEvent
    public static void onAboutToStart(ServerAboutToStartEvent event) {
        WorldData.open(event.getServer().getWorldPath(LevelResource.ROOT).resolve("oldstories").resolve("worldgen"));
    }

    @SubscribeEvent
    public static void onStarted(ServerStartedEvent event) {
        String entry = System.getProperty("oldstories.entry");
        if (entry == null) {
            return;
        }
        String[] coordinates = entry.split(",");
        BlockPos pos = new BlockPos(Integer.parseInt(coordinates[0]), Integer.parseInt(coordinates[1]),
                Integer.parseInt(coordinates[2]));
        var server = event.getServer();
        server.overworld().setDefaultSpawnPos(pos, Float.parseFloat(coordinates[3]));
        server.getGameRules().getRule(GameRules.RULE_SPAWN_RADIUS).set(0, server);
    }

    @SubscribeEvent
    public static void onStopped(ServerStoppedEvent event) {
        WorldData.close();
    }
}
