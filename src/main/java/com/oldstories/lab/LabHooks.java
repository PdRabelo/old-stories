package com.oldstories.lab;

import net.minecraft.server.level.ServerPlayer;

/**
 * Ganchos do laboratório dentro do código do mod. Sem um rastro ativo para o jogador, não fazem nada (D12).
 */
public final class LabHooks {
    private LabHooks() {}

    /** O servidor recebeu o pedido de usar a skill do slot (antes de validar): mira do jeito que o servidor a vê. */
    public static void skillRequested(ServerPlayer player, int slot) {
        LabRunner.onSkillRequested(player, slot);
    }
}
