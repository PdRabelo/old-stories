package com.oldstories.lab;

import java.nio.file.Path;

import net.neoforged.fml.loading.FMLPaths;

/**
 * Configuração do laboratório de combate (docs/LAB_COMBATE.md). O servidor de laboratório (run {@code labServer})
 * liga {@code -Doldstories.lab=true} e aponta {@code -Doldstories.lab.dir} para {@code art/forge/out/lab}; no jogo
 * normal, nada do laboratório roda sem um comando {@code /lab} de operador (D12).
 */
public final class Lab {
    private Lab() {}

    /** Servidor (ou cliente) de laboratório: comandos sem exigir operador, regras do mundo de teste. */
    public static boolean enabled() {
        return Boolean.getBoolean("oldstories.lab");
    }

    /** Pasta dos roteiros e dos rastros. */
    public static Path dir() {
        String dir = System.getProperty("oldstories.lab.dir");
        if (dir != null && !dir.isBlank()) {
            return Path.of(dir);
        }
        // o cliente de desenvolvimento roda em run/: os roteiros ficam no repositório, em art/forge/out/lab
        Path repo = FMLPaths.GAMEDIR.get().toAbsolutePath().getParent().resolve("art/forge/out/lab");
        return java.nio.file.Files.isDirectory(repo) ? repo : FMLPaths.GAMEDIR.get().resolve("oldstories/lab");
    }

    public static Path corpoDir() {
        return dir().resolve("corpo");
    }
}
