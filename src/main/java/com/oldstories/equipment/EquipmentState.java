package com.oldstories.equipment;

import java.util.List;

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
 * rolado): {@code stat_bonus} multiplica os números principais do {@code equipment/<item>.json} ({@link RollRules#main}) e
 * {@code durability_bonus} a durabilidade. A forja da ferraria (O6) escreve pela nota da técnica; o drop sorteia ({@link Rolling}).
 * {@code bonuses} são os números a mais que a sorte pôs nesta peça (docs/REFINO.md 6.1). O refino guarda só o nível: quanto
 * ele vale mora em {@link RefineRules}, para o balanço valer também para as peças que já existem. Item sem o
 * componente: novo, sem refino, inteiro, qualidade comum, multiplicadores 1.
 */
public record EquipmentState(int wear, int refine, boolean broken, String quality, float statBonus, float durabilityBonus,
                             List<Bonus> bonuses) {

    /** Um bônus sorteado: um número do personagem, ou um atributo pelo id. */
    public record Bonus(String stat, float value) {
        static final Codec<Bonus> CODEC = RecordCodecBuilder.create(i -> i.group(
                Codec.STRING.fieldOf("stat").forGetter(Bonus::stat),
                Codec.FLOAT.fieldOf("value").forGetter(Bonus::value)
        ).apply(i, Bonus::new));
    }

    public static final EquipmentState NEW = new EquipmentState(0, 0, false, "common", 1F, 1F, List.of());

    public static final Codec<EquipmentState> CODEC = RecordCodecBuilder.create(i -> i.group(
            Codec.INT.optionalFieldOf("wear", 0).forGetter(EquipmentState::wear),
            Codec.INT.optionalFieldOf("refine", 0).forGetter(EquipmentState::refine),
            Codec.BOOL.optionalFieldOf("broken", false).forGetter(EquipmentState::broken),
            Codec.STRING.optionalFieldOf("quality", "common").forGetter(EquipmentState::quality),
            Codec.FLOAT.optionalFieldOf("stat_bonus", 1F).forGetter(EquipmentState::statBonus),
            Codec.FLOAT.optionalFieldOf("durability_bonus", 1F).forGetter(EquipmentState::durabilityBonus),
            Bonus.CODEC.listOf().optionalFieldOf("bonuses", List.of()).forGetter(EquipmentState::bonuses)
    ).apply(i, EquipmentState::new));

    public static EquipmentState of(ItemStack stack) {
        EquipmentState state = stack.get(ModDataComponents.EQUIPMENT_STATE.get());
        return state == null ? NEW : state;
    }

    /** Uma peça recém-feita com a qualidade que saiu. */
    public static EquipmentState made(String quality, float statBonus, float durabilityBonus, List<Bonus> bonuses) {
        return new EquipmentState(0, 0, false, quality, statBonus, durabilityBonus, List.copyOf(bonuses));
    }

    public EquipmentState withWear(int newWear) {
        return new EquipmentState(Math.max(0, newWear), refine, broken, quality, statBonus, durabilityBonus, bonuses);
    }

    public EquipmentState withRefine(int level) {
        return new EquipmentState(wear, Math.max(0, level), broken, quality, statBonus, durabilityBonus, bonuses);
    }

    /** Partiu-se na bigorna: perde o refino, guarda a qualidade e os bônus. */
    public EquipmentState shattered() {
        return new EquipmentState(wear, 0, true, quality, statBonus, durabilityBonus, bonuses);
    }

    /** Consertada com outra igual: inteira, sem desgaste e sem refino, com a qualidade e os bônus que tinha. */
    public EquipmentState mended() {
        return new EquipmentState(0, 0, false, quality, statBonus, durabilityBonus, bonuses);
    }
}
