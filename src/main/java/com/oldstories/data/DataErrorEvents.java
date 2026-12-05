package com.oldstories.data;

import java.util.Map;

import net.minecraft.ChatFormatting;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerPlayer;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.neoforge.event.OnDatapackSyncEvent;

/**
 * Conteúdo em JSON com erro não fica só no log: quem tem op recebe a lista no chat ao entrar no mundo e depois de cada
 * /reload. Sem isso o Campeão Caído foi testado sem o Iai (leitura parcial, 2026-12-05) e ninguém viu.
 */
public final class DataErrorEvents {
    /** Permissão de quem recebe o aviso (a mesma dos comandos de mestre). */
    private static final int OP_PERMISSION = 2;
    /** Mensagem longa é cortada no chat (inteira no log). */
    private static final int MAX_CHARS = 400;

    private DataErrorEvents() {}

    @SubscribeEvent
    public static void onDatapackSync(OnDatapackSyncEvent event) {
        event.getRelevantPlayers().filter(p -> p.hasPermissions(OP_PERMISSION)).forEach(DataErrorEvents::tell);
    }

    private static void tell(ServerPlayer player) {
        for (DataDefinitions<?> type : DataDefinitions.types()) {
            for (Map.Entry<ResourceLocation, String> e : type.errors().entrySet()) {
                player.sendSystemMessage(message(type, e.getKey(), e.getValue()));
            }
        }
    }

    /** "[Old Stories] mob oldstories:x recusado: ..." (ou "lido em parte", sem modo estrito). */
    public static Component message(DataDefinitions<?> type, ResourceLocation id, String error) {
        String text = error.length() > MAX_CHARS ? error.substring(0, MAX_CHARS) + "…" : error;
        return Component.translatable(type.strict() ? "message.oldstories.data_rejected" : "message.oldstories.data_partial",
                type.label(), id.toString(), text).withStyle(ChatFormatting.RED);
    }
}
