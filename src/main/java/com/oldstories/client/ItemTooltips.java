package com.oldstories.client;

import com.oldstories.registry.ModDataComponents;

import net.minecraft.ChatFormatting;
import net.minecraft.network.chat.Component;
import net.neoforged.neoforge.event.entity.player.ItemTooltipEvent;

/** Linhas que o mod acrescenta na dica de qualquer item, a partir dos componentes dele. */
public final class ItemTooltips {
    private ItemTooltips() {}

    public static void onTooltip(ItemTooltipEvent event) {
        Integer purity = event.getItemStack().get(ModDataComponents.PURITY.get());
        if (purity != null) {
            ChatFormatting color = purity >= 80 ? ChatFormatting.AQUA : purity >= 50 ? ChatFormatting.GREEN
                    : purity >= 30 ? ChatFormatting.GRAY : ChatFormatting.DARK_GRAY;
            event.getToolTip().add(1, Component.translatable("oldstories.item.purity", purity).withStyle(color));
        }
    }
}
