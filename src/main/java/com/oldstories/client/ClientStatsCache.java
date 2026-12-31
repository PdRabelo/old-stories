package com.oldstories.client;

import java.util.Map;

import com.oldstories.network.SyncAttributeRulesPayload;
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
    private static SyncAttributeRulesPayload rules = SyncAttributeRulesPayload.EMPTY;

    public static void update(SyncStatsPayload payload) {
        current = payload;
    }

    public static void updateRules(SyncAttributeRulesPayload payload) {
        rules = payload;
    }

    public static void reset() {
        current = null;
        rules = SyncAttributeRulesPayload.EMPTY;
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

    public static Map<String, Float> stats() {
        return current == null ? Map.of() : current.stats();
    }

    /** O que um ponto do atributo soma em cada número. */
    public static Map<String, Float> perPoint(RpgAttribute attribute) {
        return rules.perPoint().getOrDefault(attribute.id(), Map.of());
    }

    /** O número depois de mais um ponto no atributo, com os tetos ({@code CharacterStats.compute}). */
    public static float statAfter(String key, float perPoint) {
        float now = stat(key);
        float more = key.equals("max_health") ? perPoint * (1F + stat("max_health_percent") / 100F) : perPoint;
        return Math.max(now, Math.min(now + more, rules.caps().getOrDefault(key, Float.MAX_VALUE)));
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
