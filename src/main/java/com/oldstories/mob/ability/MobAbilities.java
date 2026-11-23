package com.oldstories.mob.ability;

import com.mojang.serialization.Codec;
import com.oldstories.data.TypedRegistry;

/** Os tipos de habilidade disponíveis para o JSON dos mobs. */
public final class MobAbilities {
    private MobAbilities() {}

    public static final TypedRegistry<MobAbility> REGISTRY = new TypedRegistry<>("Habilidade", MobAbility::type);

    static {
        REGISTRY.register(GroundSlamAbility.TYPE, GroundSlamAbility.CODEC);
        REGISTRY.register(WarCryAbility.TYPE, WarCryAbility.CODEC);
    }

    public static final Codec<MobAbility> CODEC = REGISTRY.codec();
}
