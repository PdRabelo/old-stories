package com.oldstories.player;

import java.util.Collections;
import java.util.List;
import java.util.Set;
import java.util.TreeSet;

import com.mojang.serialization.Codec;

/**
 * Fatos pessoais do jogador (HISTORIA_MODELO.md seção 3.1): marcos ("marco:camp_cleared") e escolhas
 * ("escolha:mina=norte").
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
        // Migração (HISTORIA_MODELO.md seção 8): flags antigas sem prefixo viram marcos ("camp_cleared" ->
        // "marco:camp_cleared"), que é como a história compilada as escreve e lê.
        for (String flag : flags) {
            this.flags.add(normalize(flag));
        }
    }

    /** Flag sem família ("x") é um marco ("marco:x"); "escolha:..." e "marco:..." ficam como estão. */
    public static String normalize(String flag) {
        return flag.indexOf(':') < 0 ? "marco:" + flag : flag;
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
