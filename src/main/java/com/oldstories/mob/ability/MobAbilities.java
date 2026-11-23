package com.oldstories.mob.ability;

import java.util.Map;

import com.mojang.serialization.DataResult;
import com.mojang.serialization.MapCodec;

/** Os tipos de habilidade disponíveis para o JSON dos mobs. */
public final class MobAbilities {
    private MobAbilities() {}

    private static final Map<String, MapCodec<? extends MobAbility>> TYPES = Map.of(
            GroundSlamAbility.TYPE, GroundSlamAbility.CODEC,
            WarCryAbility.TYPE, WarCryAbility.CODEC);

    static DataResult<MapCodec<? extends MobAbility>> codecFor(String type) {
        MapCodec<? extends MobAbility> codec = TYPES.get(type);
        if (codec == null) {
            return DataResult.error(() -> "Habilidade desconhecida: " + type + " (tipos: " + TYPES.keySet() + ")");
        }
        return DataResult.success(codec);
    }
}
