package com.oldstories.client;

import com.oldstories.network.SyncRentalPayload;

/** O contrato de aluguel de oficina do jogador local: quando acaba, no relógio deste computador. */
public final class ClientRental {
    private ClientRental() {}

    private static volatile long endsAt;

    public static void update(SyncRentalPayload payload) {
        endsAt = payload.remainingMs() <= 0L ? 0L : System.currentTimeMillis() + payload.remainingMs();
    }

    /** Milissegundos que faltam, ou 0 sem contrato. */
    public static long remainingMs() {
        return endsAt == 0L ? 0L : Math.max(0L, endsAt - System.currentTimeMillis());
    }

    public static boolean active() {
        return endsAt != 0L;
    }

    public static void reset() {
        endsAt = 0L;
    }
}
