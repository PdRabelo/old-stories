package com.oldstories.equipment;

import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import com.oldstories.registry.ModDataComponents;

import net.minecraft.world.item.ItemStack;

/**
 * O que muda numa peça de equipamento ao longo da vida dela (componente {@code oldstories:equipment_state},
 * docs/EQUIPAMENTO.md): o desgaste (quanto da durabilidade já foi), o refino (+1, +2...; o sistema vem depois) e a
 * qualidade ({@code common}, {@code fine}, {@code excellent}, {@code masterwork}).
 *
 * <p>A qualidade traz os números dela gravados na peça (docs/EQUIPAMENTO.md seção 9: o componente guarda o que foi
 * rolado): {@code stat_bonus} multiplica os números do {@code equipment/<item>.json} e {@code durability_bonus} a
 * durabilidade. A forja da ferraria (O6) escreve pela nota da técnica; o drop, quando vier, rola. Item sem o
 * componente: novo, sem refino, qualidade comum, multiplicadores 1.
 */
public record EquipmentState(int wear, int refine, String quality, float statBonus, float durabilityBonus) {

    public static final EquipmentState NEW = new EquipmentState(0, 0, "common", 1F, 1F);

    public static final Codec<EquipmentState> CODEC = RecordCodecBuilder.create(i -> i.group(
            Codec.INT.optionalFieldOf("wear", 0).forGetter(EquipmentState::wear),
            Codec.INT.optionalFieldOf("refine", 0).forGetter(EquipmentState::refine),
            Codec.STRING.optionalFieldOf("quality", "common").forGetter(EquipmentState::quality),
            Codec.FLOAT.optionalFieldOf("stat_bonus", 1F).forGetter(EquipmentState::statBonus),
            Codec.FLOAT.optionalFieldOf("durability_bonus", 1F).forGetter(EquipmentState::durabilityBonus)
    ).apply(i, EquipmentState::new));

    public static EquipmentState of(ItemStack stack) {
        EquipmentState state = stack.get(ModDataComponents.EQUIPMENT_STATE.get());
        return state == null ? NEW : state;
    }

    public EquipmentState withWear(int newWear) {
        return new EquipmentState(Math.max(0, newWear), refine, quality, statBonus, durabilityBonus);
    }

    /** Um número do equipamento com a qualidade da peça. */
    public float stat(float base) {
        return base * statBonus;
    }
}
