package com.oldstories.client;

import com.oldstories.registry.ModDataComponents;
import com.oldstories.smithing.CrucibleContents;
import com.oldstories.smithing.ForgedItem;
import com.oldstories.smithing.Temperature;
import com.oldstories.smithing.Workpiece;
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
        Workpiece piece = Workpiece.of(stack);
        if (piece != null) {                                     // a peça em obra (O5)
            event.getToolTip().add(1, Component.translatable("oldstories.item.workpiece.state",
                    Math.round(piece.form()), Math.round(piece.tension())).withStyle(ChatFormatting.GRAY));
            if (piece.cracks() > 0) {
                event.getToolTip().add(2, Component.translatable("oldstories.item.workpiece.cracks." + piece.cracks())
                        .withStyle(ChatFormatting.RED));
            }
        }
        CrucibleContents crucible = CrucibleContents.of(stack);
        if (crucible != null) {                                  // o cadinho (O5)
            event.getToolTip().add(1, Component.translatable(crucible.molten()
                    ? "oldstories.item.crucible.molten" : "oldstories.item.crucible.ores", crucible.ores(),
                    crucible.slag()).withStyle(ChatFormatting.GRAY));
        }
        ForgedItem forged = stack.get(ModDataComponents.FORGED.get());
        if (forged != null && !forged.authorName().isEmpty()) {  // a arma montada (O5; qualidade e marca na O6)
            event.getToolTip().add(1, Component.translatable("oldstories.item.forged_by", forged.authorName())
                    .withStyle(ChatFormatting.DARK_AQUA));
        }
        ItemStack held = Workshop.held(stack);
        if (!held.isEmpty()) {                                   // a tenaz: o que ela segura
            float t = Temperature.of(held, level);
            event.getToolTip().add(1, Component.translatable("oldstories.item.tongs_holding", held.getHoverName(),
                    Math.round(t)).withStyle(t > OldStoriesClient.HOT_GLOW ? ChatFormatting.GOLD : ChatFormatting.GRAY));
        }
    }
}
