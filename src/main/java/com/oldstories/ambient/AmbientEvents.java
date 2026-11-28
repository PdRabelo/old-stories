package com.oldstories.ambient;

import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.phys.Vec3;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.neoforge.event.tick.ServerTickEvent;

/**
 * Ambiente dos biomas: de tempos em tempos, procura perto de cada jogador um efeito que combine
 * com o bioma onde ele está e toca uma rajada.
 *
 * O trabalho por tick é mínimo: só nos ticks múltiplos do intervalo de cada efeito é que o bioma
 * de cada jogador é consultado. Com nenhum arquivo em `ambient/`, não faz nada.
 */
public final class AmbientEvents {
    private AmbientEvents() {}

    @SubscribeEvent
    public static void onServerTick(ServerTickEvent.Post event) {
        if (AmbientEffect.DEFINITIONS.all().isEmpty()) {
            return;
        }
        for (ServerLevel level : event.getServer().getAllLevels()) {
            long time = level.getGameTime();
            Vec3 wind = null;
            for (AmbientEffect effect : AmbientEffect.DEFINITIONS.all()) {
                if (time % effect.intervalTicks() != 0) {
                    continue;
                }
                for (ServerPlayer player : level.players()) {
                    if (player.isSpectator() || !effect.appliesTo(level, player.blockPosition())) {
                        continue;
                    }
                    if (effect.chance() < 1F && level.getRandom().nextFloat() > effect.chance()) {
                        continue;
                    }
                    if (wind == null) {
                        wind = AmbientEffect.windDirection(level);
                    }
                    effect.playNear(level, player, wind);
                }
            }
        }
    }
}
