package com.oldstories.client;

import com.oldstories.network.SyncWorkshopPayload;

/** O modo oficina do jogador local, como o servidor mandou ({@link SyncWorkshopPayload}). */
public final class ClientWorkshop {
    private ClientWorkshop() {}

    private static volatile SyncWorkshopPayload state = SyncWorkshopPayload.INACTIVE;

    public static void update(SyncWorkshopPayload payload) {
        state = payload;
    }

    public static SyncWorkshopPayload state() {
        return state;
    }

    public static boolean isActive() {
        return state.active();
    }

    public static void reset() {
        state = SyncWorkshopPayload.INACTIVE;
    }
}
