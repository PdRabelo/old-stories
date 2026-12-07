package com.oldstories.client;

import java.util.List;

import org.jetbrains.annotations.Nullable;

import com.oldstories.network.SyncSmithKnowledgePayload;
import com.oldstories.smithing.SmithSketch;

import net.minecraft.resources.ResourceLocation;

/** As receitas e ligas da ferraria como o servidor mandou ({@link SyncSmithKnowledgePayload}). */
public final class ClientSmithKnowledge {
    private ClientSmithKnowledge() {}

    private static volatile List<SyncSmithKnowledgePayload.Entry> entries = List.of();

    public static void update(SyncSmithKnowledgePayload payload) {
        entries = List.copyOf(payload.entries());
    }

    public static List<SyncSmithKnowledgePayload.Entry> entries() {
        return entries;
    }

    @Nullable
    public static SyncSmithKnowledgePayload.Entry entry(SmithSketch.Kind kind, ResourceLocation id) {
        boolean alloy = kind == SmithSketch.Kind.ALLOY;
        for (SyncSmithKnowledgePayload.Entry e : entries) {
            if (e.alloy() == alloy && e.id().equals(id)) {
                return e;
            }
        }
        return null;
    }

    public static void clear() {
        entries = List.of();
    }
}
