package com.oldstories.player;

import java.util.Collections;
import java.util.List;
import java.util.Set;
import java.util.TreeSet;

import com.mojang.serialization.Codec;

/**
 * Marcadores de progresso do jogador ("ouviu falar dos bandidos", "ajudou o guarda"...).
 * Usados por diálogos (e, no M7, por quests) para lembrar o que o jogador já fez.
 * Salvos com o jogador e mantidos após a morte.
 */
public class PlayerFlags {
    public static final Codec<PlayerFlags> CODEC = Codec.STRING.listOf()
            .xmap(PlayerFlags::new, flags -> List.copyOf(flags.flags));

    private final Set<String> flags = new TreeSet<>();

    public PlayerFlags() {
    }

    private PlayerFlags(List<String> flags) {
        this.flags.addAll(flags);
    }

    public boolean has(String flag) {
        return flags.contains(flag);
    }

    /** Retorna true se a flag não existia. */
    public boolean set(String flag) {
        return flags.add(flag);
    }

    /** Retorna true se a flag existia. */
    public boolean clear(String flag) {
        return flags.remove(flag);
    }

    public Set<String> all() {
        return Collections.unmodifiableSet(flags);
    }
}
