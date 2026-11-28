package com.oldstories.spell;

import com.mojang.serialization.Codec;

import net.minecraft.util.StringRepresentable;

/**
 * Fases de uma skill V2: conjuração (o conjurador prepara; pode ser interrompida), ativa (o efeito de jogo) e
 * recuperação (cauda; eventos ainda podem tocar).
 */
public enum SpellPhase implements StringRepresentable {
    CAST("cast"),
    ACTIVE("active"),
    RECOVER("recover");

    public static final Codec<SpellPhase> CODEC = StringRepresentable.fromEnum(SpellPhase::values);

    private final String name;

    SpellPhase(String name) {
        this.name = name;
    }

    @Override
    public String getSerializedName() {
        return name;
    }
}
