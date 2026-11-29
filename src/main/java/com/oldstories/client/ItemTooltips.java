package com.oldstories.client;

import com.oldstories.registry.ModDataComponents;
import com.oldstories.smithing.Temperature;
import com.oldstories.smithing.Workshop;

import net.minecraft.ChatFormatting;
import net.minecraft.client.Minecraft;
import net.minecraft.network.chat.Component;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.Level;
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
        ItemStack stack = event.getItemStack();
        Level level = Minecraft.getInstance().level;
        float heat = Temperature.of(stack, level);
        if (heat >= Temperature.COLD) {
            event.getToolTip().add(1, Component.translatable(heat > OldStoriesClient.HOT_GLOW
                    ? "oldstories.item.temperature.hot" : "oldstories.item.temperature.warm", Math.round(heat))
                    .withStyle(heat > OldStoriesClient.HOT_GLOW ? ChatFormatting.GOLD : ChatFormatting.YELLOW));
        }
        ItemStack held = Workshop.held(stack);
        if (!held.isEmpty()) {                                   // a tenaz: o que ela segura
            float t = Temperature.of(held, level);
            event.getToolTip().add(1, Component.translatable("oldstories.item.tongs_holding", held.getHoverName(),
                    Math.round(t)).withStyle(t > OldStoriesClient.HOT_GLOW ? ChatFormatting.GOLD : ChatFormatting.GRAY));
        }
    }
}
