package com.oldstories.equipment;

import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import com.oldstories.registry.ModDataComponents;

import net.minecraft.world.item.ItemStack;

/**
 * O que muda numa peça de equipamento ao longo da vida dela (componente {@code oldstories:equipment_state},
 * docs/EQUIPAMENTO.md): o desgaste (quanto da durabilidade já foi), o refino (+1, +2...; docs/REFINO.md), se quebrou no refino e a
 * qualidade ({@code common}, {@code fine}, {@code excellent}, {@code masterwork}).
 *
 * <p>A qualidade traz os números dela gravados na peça (docs/EQUIPAMENTO.md seção 9: o componente guarda o que foi
 * rolado): {@code stat_bonus} multiplica os números do {@code equipment/<item>.json} e {@code durability_bonus} a
 * durabilidade. A forja da ferraria (O6) escreve pela nota da técnica; o drop, quando vier, rola. O refino guarda só o nível: quanto
 * ele vale mora em {@link RefineRules}, para o balanço valer também para as peças que já existem. Item sem o
 * componente: novo, sem refino, inteiro, qualidade comum, multiplicadores 1.
 */
public record EquipmentState(int wear, int refine, boolean broken, String quality, float statBonus, float durabilityBonus) {

    public static final EquipmentState NEW = new EquipmentState(0, 0, false, "common", 1F, 1F);

    public static final Codec<EquipmentState> CODEC = RecordCodecBuilder.create(i -> i.group(
            Codec.INT.optionalFieldOf("wear", 0).forGetter(EquipmentState::wear),
            Codec.INT.optionalFieldOf("refine", 0).forGetter(EquipmentState::refine),
            Codec.BOOL.optionalFieldOf("broken", false).forGetter(EquipmentState::broken),
            Codec.STRING.optionalFieldOf("quality", "common").forGetter(EquipmentState::quality),
            Codec.FLOAT.optionalFieldOf("stat_bonus", 1F).forGetter(EquipmentState::statBonus),
            Codec.FLOAT.optionalFieldOf("durability_bonus", 1F).forGetter(EquipmentState::durabilityBonus)
    ).apply(i, EquipmentState::new));

    public static EquipmentState of(ItemStack stack) {
        EquipmentState state = stack.get(ModDataComponents.EQUIPMENT_STATE.get());
        return state == null ? NEW : state;
    }

    /** Uma peça recém-feita com a qualidade que saiu. */
    public static EquipmentState made(String quality, float statBonus, float durabilityBonus) {
        return new EquipmentState(0, 0, false, quality, statBonus, durabilityBonus);
    }

    public EquipmentState withWear(int newWear) {
        return new EquipmentState(Math.max(0, newWear), refine, broken, quality, statBonus, durabilityBonus);
    }

    public EquipmentState withRefine(int level) {
        return new EquipmentState(wear, Math.max(0, level), broken, quality, statBonus, durabilityBonus);
    }

    /** Partiu-se na bigorna: perde o refino, guarda a qualidade. */
    public EquipmentState shattered() {
        return new EquipmentState(wear, 0, true, quality, statBonus, durabilityBonus);
    }

    /** Consertada com outra igual: inteira, sem desgaste e sem refino, com a qualidade que tinha. */
    public EquipmentState mended() {
        return new EquipmentState(0, 0, false, quality, statBonus, durabilityBonus);
    }
}
