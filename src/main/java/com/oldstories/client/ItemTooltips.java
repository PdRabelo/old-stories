package com.oldstories.client;

import java.util.Map;

import com.oldstories.registry.ModDataComponents;
import com.oldstories.smithing.CrucibleContents;
import com.oldstories.smithing.ForgedItem;
import com.oldstories.smithing.SmithMaterial;
import com.oldstories.smithing.Temperature;
import com.oldstories.smithing.Workpiece;
import com.oldstories.smithing.Workshop;

import net.minecraft.ChatFormatting;
import net.minecraft.client.Minecraft;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.network.chat.Component;
import net.minecraft.network.chat.MutableComponent;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.Level;
import net.neoforged.neoforge.event.entity.player.ItemTooltipEvent;

/** Linhas que o mod acrescenta na dica de qualquer item, a partir dos componentes dele. */
public final class ItemTooltips {
    private ItemTooltips() {}

    public static void onTooltip(ItemTooltipEvent event) {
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
                    Math.round(piece.form())).withStyle(ChatFormatting.GRAY));
        }
        CrucibleContents crucible = CrucibleContents.of(stack);
        if (crucible != null && !crucible.isEmpty()) {          // o cadinho: a mistura ou o que derreteu (O8-3)
            Component line;
            if (crucible.molten()) {
                line = Component.translatable("oldstories.item.crucible.molten",
                        crucible.metal().map(SmithMaterial::nameOf).orElse(Component.literal("?")));
            } else {
                MutableComponent list = Component.empty();
                boolean first = true;
                for (Map.Entry<ResourceLocation, Integer> e : crucible.items().entrySet()) {
                    list.append(first ? Component.empty() : Component.literal(", "))
                            .append(Component.literal(e.getValue() + " "))
                            .append(new ItemStack(BuiltInRegistries.ITEM.get(e.getKey())).getHoverName());
                    first = false;
                }
                line = Component.translatable(crucible.alloy() ? "oldstories.item.crucible.alloy"
                        : "oldstories.item.crucible.ores", list);
            }
            event.getToolTip().add(1, line.copy().withStyle(ChatFormatting.GRAY));
        }
        ForgedItem forged = stack.get(ModDataComponents.FORGED.get());
        if (forged != null && !forged.authorName().isEmpty()) {  // a arma montada: quem forjou, a técnica e a têmpera
            Component medium = forged.execution().quenchMedium().isEmpty() ? Component.literal("-")
                    : Component.translatable("oldstories.quench_medium." + forged.execution().quenchMedium());
            event.getToolTip().add(1, Component.translatable("oldstories.item.forged_by", forged.authorName(),
                    Math.round(forged.score() * 100), medium).withStyle(ChatFormatting.DARK_AQUA));
        }
        ItemStack held = Workshop.held(stack);
        if (!held.isEmpty()) {                                   // a tenaz: o que ela segura
            float t = Temperature.of(held, level);
            event.getToolTip().add(1, Component.translatable("oldstories.item.tongs_holding", held.getHoverName(),
                    Math.round(t)).withStyle(t > OldStoriesClient.HOT_GLOW ? ChatFormatting.GOLD : ChatFormatting.GRAY));
        }
    }
}
