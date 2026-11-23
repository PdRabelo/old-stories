package com.oldstories.shop;

import java.util.List;
import java.util.Optional;

import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;

import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;

/**
 * Uma loja, lida de data/&lt;namespace&gt;/oldstories/shop/&lt;id&gt;.json.
 *
 * - "buy": o que o jogador pode comprar. "item" pode ser só o id ("minecraft:bread") ou um objeto
 *   com id, quantidade e componentes ({"id": "minecraft:potion", "count": 1, "components": {...}}).
 * - "sell" (opcional): o que a loja aceita comprar do jogador.
 *     Sem "sell", a loja compra **qualquer item**, pelo valor da tabela {@link ItemValues}.
 *     Com "sell", compra só os itens da lista; "price" é opcional (sem ele, usa a tabela).
 *
 * Estoque é infinito por enquanto.
 */
public record Shop(String name, List<BuyOffer> buy, Optional<List<SellEntry>> sell) {

    /** Aceita "minecraft:bread" ou {"id": "...", "count": N, "components": {...}}. */
    private static final Codec<ItemStack> ITEM_STACK = Codec.withAlternative(ItemStack.CODEC,
            BuiltInRegistries.ITEM.byNameCodec().xmap(ItemStack::new, ItemStack::getItem));

    public static final Codec<Shop> CODEC = RecordCodecBuilder.create(instance -> instance.group(
            Codec.STRING.fieldOf("name").forGetter(Shop::name),
            BuyOffer.CODEC.listOf().optionalFieldOf("buy", List.of()).forGetter(Shop::buy),
            SellEntry.CODEC.listOf().optionalFieldOf("sell").forGetter(Shop::sell)
    ).apply(instance, Shop::new));

    /** Item à venda e o preço (pela quantidade do item, normalmente 1). */
    public record BuyOffer(ItemStack item, int price) {
        public static final Codec<BuyOffer> CODEC = RecordCodecBuilder.create(instance -> instance.group(
                ITEM_STACK.fieldOf("item").forGetter(BuyOffer::item),
                Codec.intRange(0, 1_000_000).fieldOf("price").forGetter(BuyOffer::price)
        ).apply(instance, BuyOffer::new));
    }

    /** Item que a loja aceita comprar e, opcionalmente, quanto paga por unidade. */
    public record SellEntry(Item item, Optional<Integer> price) {
        public static final Codec<SellEntry> CODEC = RecordCodecBuilder.create(instance -> instance.group(
                BuiltInRegistries.ITEM.byNameCodec().fieldOf("item").forGetter(SellEntry::item),
                Codec.intRange(0, 1_000_000).optionalFieldOf("price").forGetter(SellEntry::price)
        ).apply(instance, SellEntry::new));
    }

    /** Quanto a loja paga por uma unidade deste item; 0 = não compra. */
    public int sellPrice(ItemStack stack) {
        if (sell.isEmpty()) {
            return ItemValues.valueOf(stack);
        }
        for (SellEntry entry : sell.get()) {
            if (stack.is(entry.item())) {
                return entry.price().orElseGet(() -> ItemValues.valueOf(stack));
            }
        }
        return 0;
    }
}
