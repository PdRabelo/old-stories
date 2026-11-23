package com.oldstories.mob;

import com.mojang.serialization.Codec;
import com.mojang.serialization.DataResult;

/** Comportamento de combate de um mob. O resto (números, aparência) vem do JSON. */
public enum MobBehavior {
    /** Avança e bate corpo a corpo. */
    MELEE("melee"),
    /** Mantém distância e atira flechas (precisa de arco na mão). */
    RANGED("ranged"),
    /** Corpo a corpo, mais forte. O ataque telegrafado entra no M4. */
    ELITE("elite");

    public static final Codec<MobBehavior> CODEC = Codec.STRING.comapFlatMap(MobBehavior::parse, MobBehavior::id);

    private final String id;

    MobBehavior(String id) {
        this.id = id;
    }

    public String id() {
        return id;
    }

    private static DataResult<MobBehavior> parse(String id) {
        for (MobBehavior behavior : values()) {
            if (behavior.id.equals(id)) {
                return DataResult.success(behavior);
            }
        }
        return DataResult.error(() -> "Comportamento desconhecido: " + id + " (use melee, ranged ou elite)");
    }
}
