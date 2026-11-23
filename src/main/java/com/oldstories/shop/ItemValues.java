package com.oldstories.shop;

import java.util.Map;

import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import com.oldstories.data.DataDefinitions;

import net.minecraft.core.component.DataComponents;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Rarity;

/**
 * Preço base de cada item: quanto um mercador paga por uma unidade, quando a loja não diz outro.
 *
 * Arquivos em data/&lt;namespace&gt;/oldstories/item_value/&lt;nome&gt;.json (todos se somam):
 *   {
 *     "tiers": { "common": 1, "uncommon": 5, "rare": 15, "epic": 40 },
 *     "items": { "minecraft:leather": 3, "minecraft:emerald": 25 }
 *   }
 *
 * Ordem: o valor de "items", se o item estiver lá; senão o valor do tier (raridade) do item.
 * Valor 0 = sem valor: nenhum mercador compra (bom para itens de quest, por exemplo).
 */
public final class ItemValues {
    private ItemValues() {}

    /** Um arquivo da tabela. */
    public record ValueTable(Map<Rarity, Integer> tiers, Map<Item, Integer> items) {
        public static final Codec<ValueTable> CODEC = RecordCodecBuilder.create(instance -> instance.group(
                Codec.unboundedMap(Rarity.CODEC, Codec.intRange(0, 1_000_000))
                        .optionalFieldOf("tiers", Map.of()).forGetter(ValueTable::tiers),
                Codec.unboundedMap(BuiltInRegistries.ITEM.byNameCodec(), Codec.intRange(0, 1_000_000))
                        .optionalFieldOf("items", Map.of()).forGetter(ValueTable::items)
        ).apply(instance, ValueTable::new));
    }

    public static final DataDefinitions<ValueTable> TABLES =
            new DataDefinitions<>("oldstories/item_value", ValueTable.CODEC, "tabela de valores");

    /** Preço base de uma unidade deste item; 0 = sem valor. */
    public static int valueOf(ItemStack stack) {
        Item item = stack.getItem();
        for (ValueTable table : TABLES.all()) {
            Integer value = table.items().get(item);
            if (value != null) {
                return value;
            }
        }
        Rarity rarity = stack.getOrDefault(DataComponents.RARITY, Rarity.COMMON);
        for (ValueTable table : TABLES.all()) {
            Integer value = table.tiers().get(rarity);
            if (value != null) {
                return value;
            }
        }
        return 0;
    }
}
