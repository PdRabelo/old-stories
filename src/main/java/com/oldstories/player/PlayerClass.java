package com.oldstories.player;

import java.util.List;

/**
 * Classes jogáveis. No protótipo 1 todo jogador é Mago; o Elementalista entra no M8.
 * A barra de skills é fixa por classe por enquanto (posição = tecla 1 a 9 no modo de combate).
 */
public enum PlayerClass {
    MAGE("mage", List.of("arcane_bolt", "arcane_blast", "arcane_barrier"));

    public static final int SKILL_BAR_SIZE = 9;

    private final String id;
    private final List<String> skillBar;

    PlayerClass(String id, List<String> skillBar) {
        this.id = id;
        this.skillBar = skillBar;
    }

    public String id() {
        return id;
    }

    public String translationKey() {
        return "class.oldstories." + id;
    }

    /** Id da skill no slot (0 a 8), ou null se o slot estiver vazio. */
    public String skillInSlot(int slot) {
        if (slot < 0 || slot >= skillBar.size()) {
            return null;
        }
        return skillBar.get(slot);
    }

    public static PlayerClass byId(String id) {
        for (PlayerClass value : values()) {
            if (value.id.equals(id)) {
                return value;
            }
        }
        return MAGE;
    }
}
