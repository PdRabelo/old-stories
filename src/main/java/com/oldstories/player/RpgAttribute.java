package com.oldstories.player;

/**
 * Os seis atributos do personagem. No protótipo 1 só INT, VIT e AGI têm efeito em combate; DES e SOR valem nos
 * ofícios e na coleta (docs/OFICIOS_FERRARIA.md 4.4). FOR ainda não aceita pontos.
 */
public enum RpgAttribute {
    STRENGTH("strength", "FOR", false),
    AGILITY("agility", "AGI", true),
    INTELLIGENCE("intelligence", "INT", true),
    VITALITY("vitality", "VIT", true),
    DEXTERITY("dexterity", "DES", true),
    LUCK("luck", "SOR", true);

    private final String id;
    private final String shortName;
    private final boolean activeInPrototype;

    RpgAttribute(String id, String shortName, boolean activeInPrototype) {
        this.id = id;
        this.shortName = shortName;
        this.activeInPrototype = activeInPrototype;
    }

    public String id() {
        return id;
    }

    public String shortName() {
        return shortName;
    }

    /** Atributos sem efeito ainda não aceitam pontos, para o jogador não desperdiçar. */
    public boolean isActiveInPrototype() {
        return activeInPrototype;
    }

    public String translationKey() {
        return "attribute.oldstories." + id;
    }

    public String descriptionKey() {
        return "attribute.oldstories." + id + ".desc";
    }

    public static RpgAttribute byOrdinal(int ordinal) {
        RpgAttribute[] values = values();
        if (ordinal < 0 || ordinal >= values.length) {
            return null;
        }
        return values[ordinal];
    }
}
