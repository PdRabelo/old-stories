package com.oldstories.client;

import java.util.List;

import com.oldstories.network.SyncQuestLogPayload;

/** Registro de quests do jogador local, como o servidor mandou (para a HUD e o diário). */
public final class ClientQuestLog {
    private ClientQuestLog() {}

    private static List<SyncQuestLogPayload.Entry> active = List.of();
    private static List<String> completed = List.of();
    private static List<String> factions = List.of();

    public static void update(SyncQuestLogPayload payload) {
        active = List.copyOf(payload.active());
        completed = List.copyOf(payload.completed());
        factions = List.copyOf(payload.factions());
    }

    public static List<SyncQuestLogPayload.Entry> active() {
        return active;
    }

    public static List<String> completed() {
        return completed;
    }

    /** Facções conhecidas, já em palavras. */
    public static List<String> factions() {
        return factions;
    }

    public static void reset() {
        active = List.of();
        completed = List.of();
        factions = List.of();
    }
}
