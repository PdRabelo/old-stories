package com.oldstories.harvest;

import java.util.List;

import net.minecraft.ChatFormatting;
import net.minecraft.network.chat.Component;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.TooltipFlag;

/**
 * Ferramenta de coleta ({@code "class": "harvest_tool"} em {@code oldstories_items.json}): a picareta, a foice.
 * Não quebra bloco (o mundo é indestrutível): habilita a interação com os pontos de coleta. O tipo e o nível
 * vêm de tags de item escritas pela forja de pixel ({@code oldstories:harvest_tools/<tipo>},
 * {@code oldstories:harvest_tier/<n>}); a classe só mostra o nível na dica.
 */
public class HarvestToolItem extends Item {
    public HarvestToolItem(Properties properties) {
        super(properties);
    }

    @Override
    public void appendHoverText(ItemStack stack, Item.TooltipContext context, List<Component> tooltip, TooltipFlag flag) {
        int tier = HarvestNode.tierOf(stack);
        if (tier > 0) {
            tooltip.add(Component.translatable("oldstories.harvest.tool_tier", tier).withStyle(ChatFormatting.GRAY));
        }
    }
}
