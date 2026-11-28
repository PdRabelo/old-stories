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
        REGISTRY.register(RallyCryAbility.TYPE, RallyCryAbility.CODEC);
        REGISTRY.register(FrostHowlAbility.TYPE, FrostHowlAbility.CODEC);
    }

    public static final Codec<MobAbility> CODEC = REGISTRY.codec();
}
