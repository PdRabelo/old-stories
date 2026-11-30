package com.oldstories.player;

/**
 * Os seis atributos do personagem. O que cada ponto faz está em JSON ({@code attribute/<id>.json}, ver
 * {@link CombatRules} e docs/EQUIPAMENTO.md 3.4): FOR teto do dano físico, DES piso, precisão e conjuração, AGI stamina,
 * velocidade de ataque e esquiva, SOR crítico, VIT vida, defesa e controle, INT magia e resistência mágica.
 */
public enum RpgAttribute {
    STRENGTH("strength", "FOR", true),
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

    /** O atributo pelo id ({@code strength}...), ou null. */
    public static RpgAttribute byId(String id) {
        for (RpgAttribute a : values()) {
            if (a.id.equals(id)) {
                return a;
            }
        }
        return null;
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
