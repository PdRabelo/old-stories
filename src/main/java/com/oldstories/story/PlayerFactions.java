package com.oldstories.story;

import java.util.Collections;
import java.util.Map;
import java.util.TreeMap;

import com.mojang.serialization.Codec;

/**
 * Reputação do jogador com cada facção (HISTORIA_MODELO.md seção 8). Salva com o jogador e mantida após a morte.
 * Facção sem registro = 0 e ainda desconhecida (não aparece no diário).
 */
public class PlayerFactions {
    public static final Codec<PlayerFactions> CODEC = Codec.unboundedMap(Codec.STRING, Codec.INT)
            .xmap(PlayerFactions::new, factions -> Map.copyOf(factions.values));

    private final Map<String, Integer> values = new TreeMap<>();

    public PlayerFactions() {
    }

    private PlayerFactions(Map<String, Integer> values) {
        this.values.putAll(values);
    }

    public int get(String faction) {
        return values.getOrDefault(faction, 0);
    }

    public boolean knows(String faction) {
        return values.containsKey(faction);
    }

    public void add(String faction, int amount) {
        values.merge(faction, amount, Integer::sum);
    }

    public void set(String faction, int value) {
        values.put(faction, value);
    }

    public void forget(String faction) {
        values.remove(faction);
    }

    public Map<String, Integer> all() {
        return Collections.unmodifiableMap(values);
    }
}
