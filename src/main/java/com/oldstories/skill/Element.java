package com.oldstories.skill;

import com.mojang.serialization.Codec;

import net.minecraft.util.StringRepresentable;

/**
 * Elemento de uma skill. Decide o visual do projétil e os combos:
 *   - água aplica "Molhado";
 *   - terra num alvo molhado vira lamaçal.
 */
public enum Element implements StringRepresentable {
    ARCANE("arcane"),
    WATER("water"),
    EARTH("earth");

    public static final Codec<Element> CODEC = StringRepresentable.fromEnum(Element::values);

    private final String name;

    Element(String name) {
        this.name = name;
    }

    @Override
    public String getSerializedName() {
        return name;
    }
}
