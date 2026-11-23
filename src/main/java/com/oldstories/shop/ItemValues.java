package com.oldstories.shop;

import java.util.Map;

import com.mojang.serialization.Codec;
import com.oldstories.data.DataDefinitions;

import net.minecraft.core.component.DataComponents;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Rarity;

/**
 * Quanto os mercadores pagam por cada item, quando a loja não diz um preço próprio.
 *
 * Tabela em data/&lt;namespace&gt;/oldstories/item_value/&lt;nome&gt;.json (todos os arquivos se somam):
 *   { "minecraft:leather": 3, "minecraft:emerald": 25, "minecraft:dirt": 0 }
 *
 * Valor 0 = nenhum mercador compra. Item fora da tabela usa um valor pela raridade
 * (comum 1, incomum 5, raro 15, épico 40).
 */
public final class ItemValues {
    private ItemValues() {}

    public static final DataDefinitions<Map<Item, Integer>> TABLES = new DataDefinitions<>("oldstories/item_value",
            Codec.unboundedMap(BuiltInRegistries.ITEM.byNameCodec(), Codec.intRange(0, 1_000_000)),
            "tabela de valores");

    /** Valor de venda de uma unidade deste item. */
    public static int valueOf(ItemStack stack) {
        Item item = stack.getItem();
        for (Map<Item, Integer> table : TABLES.all()) {
            Integer value = table.get(item);
            if (value != null) {
                return value;
            }
        }
        Rarity rarity = stack.getOrDefault(DataComponents.RARITY, Rarity.COMMON);
        return switch (rarity) {
            case UNCOMMON -> 5;
            case RARE -> 15;
            case EPIC -> 40;
            // Comum e raridades adicionadas por outros mods.
            default -> 1;
        };
    }
}
