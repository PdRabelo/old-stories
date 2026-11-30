package com.oldstories.client;

import com.oldstories.network.SyncStatsPayload;
import com.oldstories.player.RpgAttribute;

/**
 * Cópia no cliente dos dados do personagem, recebida do servidor.
 * Só guarda dados (sem nenhuma classe exclusiva do cliente), então é seguro
 * ser referenciada pelo registro de pacotes, que também roda no servidor.
 */
public final class ClientStatsCache {
    private ClientStatsCache() {}

    private static SyncStatsPayload current;

    public static void update(SyncStatsPayload payload) {
        current = payload;
    }

    public static void reset() {
        current = null;
    }

    public static boolean hasData() {
        return current != null;
    }

    public static int level() {
        return current == null ? 1 : current.level();
    }

    public static int xp() {
        return current == null ? 0 : current.xp();
    }

    public static int xpToNextLevel() {
        return current == null ? 0 : current.xpToNextLevel();
    }

    public static int unspentPoints() {
        return current == null ? 0 : current.unspentPoints();
    }

    public static int attribute(RpgAttribute attribute) {
        return current == null ? 0 : current.attribute(attribute);
    }

    public static int coins() {
        return current == null ? 0 : current.coins();
    }

    /** Um número do personagem ({@code CharacterStats}: physical_max, crit_chance, defense...). */
    public static float stat(String key) {
        return current == null ? 0F : current.stats().getOrDefault(key, 0F);
    }

    /** A classe do jogador ({@code oldstories:mage}...), ou null antes do primeiro pacote. */
    public static net.minecraft.resources.ResourceLocation classId() {
        return current == null ? null : net.minecraft.resources.ResourceLocation.tryParse(current.classId());
    }

    public static float mana() {
        return current == null ? 0 : current.mana();
    }

    public static float maxMana() {
        return current == null ? 0 : current.maxMana();
    }

    public static float stamina() {
        return current == null ? 0 : current.stamina();
    }

    public static float maxStamina() {
        return current == null ? 0 : current.maxStamina();
    }
}
