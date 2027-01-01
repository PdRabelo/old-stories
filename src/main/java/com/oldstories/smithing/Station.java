package com.oldstories.smithing;

import java.util.Locale;

import com.oldstories.OldStories;
import com.oldstories.block.ForgeHearthBlock;

import net.minecraft.core.Holder;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.world.item.ItemStack;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.tags.TagKey;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.state.BlockState;

/**
 * Os blocos de uma oficina (docs/OFICIOS_FERRARIA.md 6.1). Qual bloco é qual vem das tags de bloco
 * {@code oldstories:workshop/<estação>} (o braseiro é o da classe {@link ForgeHearthBlock}, o núcleo). Um bloco novo
 * de oficina entra pela tag, sem Java.
 */
public enum Station {
    HEARTH, BELLOWS, ANVIL, QUENCH, GRINDSTONE, MOLD, BENCH;

    private final TagKey<Block> tag = TagKey.create(Registries.BLOCK,
            ResourceLocation.fromNamespaceAndPath(OldStories.MODID, "workshop/" + name().toLowerCase(Locale.ROOT)));

    /** A chave de tradução do nome da estação ({@code oldstories.workshop.station.<nome>}). */
    public String langKey() {
        return "oldstories.workshop.station." + name().toLowerCase(Locale.ROOT);
    }

    /** O bloco da estação, como item: o que a HUD mostra quando ela falta. */
    public ItemStack icon() {
        if (this == HEARTH) {
            return new ItemStack(Smithing.item("forge_hearth"));
        }
        for (Holder<Block> holder : BuiltInRegistries.BLOCK.getTagOrEmpty(tag)) {
            return new ItemStack(holder.value());
        }
        return ItemStack.EMPTY;
    }

    public int bit() {
        return 1 << ordinal();
    }

    /** A estação que o bloco é, ou null. */
    public static Station of(BlockState state) {
        if (state.getBlock() instanceof ForgeHearthBlock) {
            return HEARTH;
        }
        for (Station station : values()) {
            if (station != HEARTH && state.is(station.tag)) {
                return station;
            }
        }
        return null;
    }
}
