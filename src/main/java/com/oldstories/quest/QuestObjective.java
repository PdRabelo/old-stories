package com.oldstories.quest;

import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerPlayer;

/**
 * Um objetivo de quest. Os tipos ficam em {@link QuestObjectives}.
 *
 * O progresso de "matar" e "falar" é guardado no registro do jogador; o de "coletar"
 * é sempre lido do inventário (se você joga os itens fora, o progresso volta).
 */
public interface QuestObjective {
    /** Id do tipo no JSON (ex.: "kill"). */
    String type();

    /** Quanto precisa (ex.: 5 saqueadores). */
    int required();

    /** Texto do objetivo para a HUD e o diário (ex.: "Derrotar Saqueador"). */
    Component label();

    /** Este abate conta para o objetivo? */
    default boolean countsKill(ResourceLocation mobId) {
        return false;
    }

    /** Conversar com este NPC conta para o objetivo? */
    default boolean countsTalk(ResourceLocation npcId) {
        return false;
    }

    /** O jogador está no lugar do objetivo (objetivos de chegar)? Conferido a cada segundo. */
    default boolean countsPosition(ServerPlayer player) {
        return false;
    }

    /** Entregar itens a este NPC conta para o objetivo (objetivos de entregar)? */
    default boolean deliversTo(ResourceLocation npcId) {
        return false;
    }

    /** Tenta entregar agora (tira os itens do inventário). true = entregou. */
    default boolean tryDeliver(ServerPlayer player) {
        return false;
    }

    /** Progresso lido do inventário em vez do registro (objetivos de coletar). -1 = não é desse tipo. */
    default int inventoryProgress(ServerPlayer player) {
        return -1;
    }

    /** Ao entregar a quest (ex.: tirar os itens coletados). */
    default void onTurnIn(ServerPlayer player) {
    }
}
