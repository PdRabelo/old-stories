package com.oldstories.equipment;

import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import com.oldstories.registry.ModDataComponents;

import net.minecraft.world.item.ItemStack;

/**
 * O que muda numa peça de equipamento ao longo da vida dela (componente {@code oldstories:equipment_state},
 * docs/EQUIPAMENTO.md): o desgaste (quanto da durabilidade já foi), o refino (+1, +2...; o sistema vem depois) e a
 * qualidade ({@code common}, {@code fine}, {@code excellent}, {@code masterwork}; a forja da O6 e o drop escrevem).
 * Item sem o componente: novo, sem refino, qualidade comum.
 */
public record EquipmentState(int wear, int refine, String quality) {

    public static final EquipmentState NEW = new EquipmentState(0, 0, "common");

    public static final Codec<EquipmentState> CODEC = RecordCodecBuilder.create(i -> i.group(
            Codec.INT.optionalFieldOf("wear", 0).forGetter(EquipmentState::wear),
            Codec.INT.optionalFieldOf("refine", 0).forGetter(EquipmentState::refine),
            Codec.STRING.optionalFieldOf("quality", "common").forGetter(EquipmentState::quality)
    ).apply(i, EquipmentState::new));

    public static EquipmentState of(ItemStack stack) {
        EquipmentState state = stack.get(ModDataComponents.EQUIPMENT_STATE.get());
        return state == null ? NEW : state;
    }

    public EquipmentState withWear(int newWear) {
        return new EquipmentState(Math.max(0, newWear), refine, quality);
    }
}
