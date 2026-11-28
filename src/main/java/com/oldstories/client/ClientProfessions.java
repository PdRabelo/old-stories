package com.oldstories.client;

import java.util.List;

import com.oldstories.network.SyncProfessionsPayload;

/**
 * Cópia no cliente das profissões do jogador (aba Ofícios do diário). Só dados, como o {@link ClientStatsCache}:
 * seguro de citar no registro de pacotes, que também roda no servidor.
 */
public final class ClientProfessions {
    private ClientProfessions() {}

    private static List<SyncProfessionsPayload.Entry> entries = List.of();

    public static void update(SyncProfessionsPayload payload) {
        entries = List.copyOf(payload.entries());
    }

    public static void reset() {
        entries = List.of();
    }

    /** A profissão no slot de coleta ({@code gathering}) ou de ofício, ou null. */
    public static SyncProfessionsPayload.Entry slot(boolean gathering) {
        for (SyncProfessionsPayload.Entry e : entries) {
            if (e.gathering() == gathering) {
                return e;
            }
        }
        return null;
    }
}
