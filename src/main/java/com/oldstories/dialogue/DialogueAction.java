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
}
