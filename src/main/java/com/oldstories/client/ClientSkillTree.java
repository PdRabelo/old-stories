package com.oldstories.client;

import java.util.List;

import javax.annotation.Nullable;

import com.oldstories.network.SyncSkillTreePayload;
import com.oldstories.player.ClassDefinition;

import net.minecraft.resources.ResourceLocation;

/**
 * Cópia no cliente da árvore de skills do jogador (docs/CLASSES_MAGO.md seção 8), recebida do servidor.
 * Só guarda dados (sem classes exclusivas do cliente), então é seguro ser referenciada pelo registro de pacotes.
 */
public final class ClientSkillTree {
    private ClientSkillTree() {}

    private static SyncSkillTreePayload current = SyncSkillTreePayload.EMPTY;
    /** Muda a cada pacote: a tela refaz o que guardou dos nós. */
    private static int version;

    public static void update(SyncSkillTreePayload payload) {
        current = payload;
        version++;
    }

    public static void reset() {
        current = SyncSkillTreePayload.EMPTY;
        version++;
    }

    public static SyncSkillTreePayload get() {
        return current;
    }

    public static int version() {
        return version;
    }

    public static boolean hasTree() {
        return !current.tabs().isEmpty();
    }

    public static int freePoints() {
        return current.freePoints();
    }

    /** A skill no slot da barra do jogador, ou null. */
    @Nullable
    public static ResourceLocation barSlot(int slot) {
        List<ResourceLocation> bar = current.bar();
        return slot >= 0 && slot < bar.size() && slot < ClassDefinition.SKILL_BAR_SIZE ? bar.get(slot) : null;
    }

    /** O nó da skill em qualquer aba, ou null. */
    @Nullable
    public static SyncSkillTreePayload.NodeView node(@Nullable ResourceLocation skill) {
        if (skill == null) {
            return null;
        }
        for (SyncSkillTreePayload.Tab tab : current.tabs()) {
            for (SyncSkillTreePayload.NodeView node : tab.nodes()) {
                if (node.skill().equals(skill)) {
                    return node;
                }
            }
        }
        return null;
    }
}
