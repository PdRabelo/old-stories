package com.oldstories.skill;

import com.mojang.serialization.Codec;

import net.minecraft.util.StringRepresentable;

/**
 * Elemento de uma skill. Decide o visual do projétil e os combos:
 *   - água aplica "Molhado";
 *   - terra num alvo molhado vira lamaçal.
 * Vento e fogo entram com as skills V2 (furacão, Ira de Thor); ainda sem combo próprio.
 */
public enum Element implements StringRepresentable {
    ARCANE("arcane"),
    WATER("water"),
    EARTH("earth"),
    WIND("wind"),
    FIRE("fire");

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
