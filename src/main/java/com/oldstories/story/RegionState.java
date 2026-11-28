package com.oldstories.story;

import com.mojang.serialization.Codec;

import net.minecraft.util.StringRepresentable;

/**
 * Estado de uma região do mundo (GDD 7.2), em ordem de gravidade. Invisível ao jogador: ele percebe pelas falas,
 * preços e guardas. Hoje muda por comando de GM; depois, pelo diretor.
 */
public enum RegionState implements StringRepresentable {
    PROSPERA("prospera"), INQUIETA("inquieta"), AMEACADA("ameacada"), SITIADA("sitiada"), CORROMPIDA("corrompida");

    public static final Codec<RegionState> CODEC = StringRepresentable.fromEnum(RegionState::values);

    private final String name;

    RegionState(String name) {
        this.name = name;
    }

    @Override
    public String getSerializedName() {
        return name;
    }

    public static RegionState byName(String name) {
        for (RegionState state : values()) {
            if (state.name.equals(name)) {
                return state;
            }
        }
        return null;
    }
}
