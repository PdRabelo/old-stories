package com.oldstories.dialogue;

import com.oldstories.entity.NpcEntity;

import net.minecraft.server.level.ServerPlayer;

/**
 * Efeito de escolher uma opção de diálogo. Roda sempre no servidor.
 * Os tipos ficam em {@link DialogueActions}.
 */
public interface DialogueAction {
    /** Id do tipo no JSON (ex.: "give_item"). */
    String type();

    void apply(ServerPlayer player, NpcEntity npc);

    /**
     * A ação pode acontecer agora? Conferido para todas as ações da opção antes de aplicar qualquer uma:
     * se alguma não puder (ex.: entregar uma quest que deixou de estar pronta), nada é aplicado e a
     * conversa não avança.
     */
    default boolean canApply(ServerPlayer player) {
        return true;
    }
}
