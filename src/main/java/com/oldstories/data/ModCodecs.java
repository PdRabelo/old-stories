package com.oldstories.data;

import com.mojang.serialization.Codec;

import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.world.item.ItemStack;

/** Codecs reaproveitados por vários tipos de conteúdo. */
public final class ModCodecs {
    private ModCodecs() {}

    /** Item no JSON: "minecraft:bread" ou {"id": "...", "count": N, "components": {...}}. */
    public static final Codec<ItemStack> ITEM_STACK = Codec.withAlternative(ItemStack.CODEC,
            BuiltInRegistries.ITEM.byNameCodec().xmap(ItemStack::new, ItemStack::getItem));
}
