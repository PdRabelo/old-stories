package com.oldstories.client;

import java.util.ArrayList;
import java.util.Iterator;
import java.util.List;
import java.util.concurrent.ThreadLocalRandom;

import com.oldstories.combat.DamageNumbers;
import com.oldstories.network.DamageNumberPayload;

/**
 * Números de dano ativos no cliente. Só dados (sem classes exclusivas do cliente),
 * para poder ser referenciada pelo registro de pacotes.
 */
public final class ClientDamageNumbers {
    private ClientDamageNumbers() {}

    /** Quanto tempo cada número fica na tela, em ticks. */
    public static final int LIFETIME_TICKS = 24;
    private static final int MAX_ENTRIES = 64;

    public static final class Entry {
        public final double x;
        public final double y;
        public final double z;
        public final float amount;
        public final DamageNumbers.Kind kind;
        public int age;

        Entry(double x, double y, double z, float amount, DamageNumbers.Kind kind) {
            this.x = x;
            this.y = y;
            this.z = z;
            this.amount = amount;
            this.kind = kind;
        }
    }

    private static final List<Entry> ENTRIES = new ArrayList<>();

    /** O último em quem o jogador acertou (ou errou o golpe), e há quantos ticks. */
    private static int lastHit = -1;
    private static int lastHitAge = Integer.MAX_VALUE;

    public static int lastHit() {
        return lastHit;
    }

    public static int lastHitAge() {
        return lastHitAge;
    }

    public static void add(DamageNumberPayload payload) {
        switch (DamageNumbers.Kind.byOrdinal(payload.kind())) {
            case DEALT, CRIT, FINISH, MISS -> {
                lastHit = payload.entity();
                lastHitAge = 0;
            }
            default -> { }
        }
        if (ENTRIES.size() >= MAX_ENTRIES) {
            ENTRIES.remove(0);
        }
        // Pequeno deslocamento aleatório para números seguidos não ficarem um em cima do outro.
        ThreadLocalRandom random = ThreadLocalRandom.current();
        ENTRIES.add(new Entry(payload.x() + random.nextDouble(-0.3, 0.3), payload.y(),
                payload.z() + random.nextDouble(-0.3, 0.3), payload.amount(),
                DamageNumbers.Kind.byOrdinal(payload.kind())));
    }

    public static void tick() {
        if (lastHitAge < Integer.MAX_VALUE) {
            lastHitAge++;
        }
        Iterator<Entry> it = ENTRIES.iterator();
        while (it.hasNext()) {
            Entry entry = it.next();
            entry.age++;
            if (entry.age >= LIFETIME_TICKS) {
                it.remove();
            }
        }
    }

    public static List<Entry> entries() {
        return ENTRIES;
    }

    public static void reset() {
        ENTRIES.clear();
        lastHit = -1;
        lastHitAge = Integer.MAX_VALUE;
    }
}
