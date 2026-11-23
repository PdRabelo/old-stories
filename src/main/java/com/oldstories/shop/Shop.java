package com.oldstories.shop;

import java.util.List;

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
 * - "sell": o que a loja compra do jogador, por id de item, e quanto paga por unidade.
 *
 * Estoque é infinito por enquanto.
 */
public record Shop(String name, List<BuyOffer> buy, List<SellOffer> sell) {

    /** Aceita "minecraft:bread" ou {"id": "...", "count": N, "components": {...}}. */
    private static final Codec<ItemStack> ITEM_STACK = Codec.withAlternative(ItemStack.CODEC,
            BuiltInRegistries.ITEM.byNameCodec().xmap(ItemStack::new, ItemStack::getItem));

    public static final Codec<Shop> CODEC = RecordCodecBuilder.create(instance -> instance.group(
            Codec.STRING.fieldOf("name").forGetter(Shop::name),
            BuyOffer.CODEC.listOf().optionalFieldOf("buy", List.of()).forGetter(Shop::buy),
            SellOffer.CODEC.listOf().optionalFieldOf("sell", List.of()).forGetter(Shop::sell)
    ).apply(instance, Shop::new));

    /** Item à venda e o preço (pela quantidade do item, normalmente 1). */
    public record BuyOffer(ItemStack item, int price) {
        public static final Codec<BuyOffer> CODEC = RecordCodecBuilder.create(instance -> instance.group(
                ITEM_STACK.fieldOf("item").forGetter(BuyOffer::item),
                Codec.intRange(0, 1_000_000).fieldOf("price").forGetter(BuyOffer::price)
        ).apply(instance, BuyOffer::new));
    }

    /** Item que a loja compra e quanto paga por unidade. */
    public record SellOffer(Item item, int price) {
        public static final Codec<SellOffer> CODEC = RecordCodecBuilder.create(instance -> instance.group(
                BuiltInRegistries.ITEM.byNameCodec().fieldOf("item").forGetter(SellOffer::item),
                Codec.intRange(0, 1_000_000).fieldOf("price").forGetter(SellOffer::price)
        ).apply(instance, SellOffer::new));
    }
}
