package com.oldstories.registry;

import net.minecraft.core.component.DataComponents;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.PotionItem;
import net.minecraft.world.item.alchemy.PotionContents;
import net.minecraft.world.item.alchemy.Potions;

/** Frasco do Old Stories com o mesmo conteúdo das poções reconhecidas por HealingPotions. */
final class HealingPotionItem extends PotionItem {
    HealingPotionItem(Properties properties) {
        super(properties.component(DataComponents.POTION_CONTENTS, new PotionContents(Potions.HEALING)));
    }

    @Override
    public ItemStack getDefaultInstance() {
        return new ItemStack(this);
    }

    @Override
    public String getDescriptionId(ItemStack stack) {
        return getDescriptionId();
    }
}
