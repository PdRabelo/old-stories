package com.oldstories.dialogue;

import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerPlayer;

/**
 * Condição para mostrar uma opção de diálogo (ou escolher um ponto de entrada).
 * Os tipos ficam em {@link DialogueConditions}.
 */
public interface DialogueCondition {
    /** Id do tipo no JSON (ex.: "has_flag"). */
    String type();

    boolean test(ServerPlayer player);

    /**
     * Valor sem jogador, para condições do mundo (evento global, estado de região) e combinações delas: usado
     * pelo {@code visible_when} dos NPCs. {@code null} = esta condição depende de um jogador.
     */
    default Boolean testWorld(MinecraftServer server) {
        return null;
    }

    /** Todas as condições da lista são verdadeiras (lista vazia = sempre verdadeiro). */
    static boolean all(Iterable<DialogueCondition> conditions, ServerPlayer player) {
        for (DialogueCondition condition : conditions) {
            if (!condition.test(player)) {
                return false;
            }
        }
        return true;
    }
}
