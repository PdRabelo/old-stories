package com.oldstories.mob;

import com.mojang.serialization.Codec;

import net.minecraft.util.StringRepresentable;

/** Comportamento de combate de um mob. O resto (números, aparência) vem do JSON. */
public enum MobBehavior implements StringRepresentable {
    /** Avança e bate corpo a corpo. */
    MELEE("melee"),
    /** Mantém distância e atira flechas (precisa de arco na mão). */
    RANGED("ranged"),
    /** Corpo a corpo, mais forte; normalmente com habilidades (campo "abilities"). */
    ELITE("elite");

    public static final Codec<MobBehavior> CODEC = StringRepresentable.fromEnum(MobBehavior::values);

    private final String id;

    MobBehavior(String id) {
        this.id = id;
    }

    @Override
    public String getSerializedName() {
        return id;
    }
}
