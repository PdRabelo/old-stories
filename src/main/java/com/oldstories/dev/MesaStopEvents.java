package com.oldstories.dev;

import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.loading.FMLEnvironment;
import net.neoforged.neoforge.event.tick.ServerTickEvent;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;

/**
 * Só em desenvolvimento: o {@code mesa run client} desliga o servidor velho criando o arquivo {@code mesa.parar} na
 * pasta do servidor. O servidor apaga o arquivo e para como no /stop, salvando o mundo (worldgen/mesa/parar.py).
 */
public final class MesaStopEvents {
    private static final String ARQUIVO = "mesa.parar";

    private MesaStopEvents() {}

    @SubscribeEvent
    public static void onServerTick(ServerTickEvent.Post event) {
        if (FMLEnvironment.production || event.getServer().getTickCount() % 20 != 0) return;
        Path pedido = event.getServer().getServerDirectory().resolve(ARQUIVO);
        if (!Files.exists(pedido)) return;
        try {
            Files.delete(pedido);
        } catch (IOException e) {
            return;                                          // ainda sendo escrito: tenta no próximo segundo
        }
        event.getServer().halt(false);
    }
}
