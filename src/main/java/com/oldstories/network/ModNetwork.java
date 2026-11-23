package com.oldstories.network;

import com.oldstories.client.ClientStatsCache;
import com.oldstories.player.PlayerStatsManager;

import net.minecraft.server.level.ServerPlayer;
import net.neoforged.neoforge.network.event.RegisterPayloadHandlersEvent;
import net.neoforged.neoforge.network.registration.PayloadRegistrar;

/** Registra os pacotes trocados entre cliente e servidor. */
public final class ModNetwork {
    private ModNetwork() {}

    /** Mude quando o formato dos pacotes mudar, para clientes desatualizados não conectarem. */
    private static final String PROTOCOL_VERSION = "1";

    public static void register(RegisterPayloadHandlersEvent event) {
        PayloadRegistrar registrar = event.registrar(PROTOCOL_VERSION);

        registrar.playToClient(SyncStatsPayload.TYPE, SyncStatsPayload.STREAM_CODEC,
                (payload, context) -> context.enqueueWork(() -> ClientStatsCache.update(payload)));

        registrar.playToServer(SpendAttributePointPayload.TYPE, SpendAttributePointPayload.STREAM_CODEC,
                (payload, context) -> context.enqueueWork(() -> {
                    if (context.player() instanceof ServerPlayer player) {
                        PlayerStatsManager.spendPoint(player, payload.attribute());
                    }
                }));
    }
}
