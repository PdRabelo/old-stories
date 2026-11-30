package com.oldstories.smithing;

import java.util.Optional;

import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import com.oldstories.registry.ModDataComponents;

import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.item.ItemStack;

/**
 * O que está dentro do cadinho (componente {@code oldstories:crucible}, docs/OFICIOS_FERRARIA.md 8.1): o metal, quantos
 * minérios e se já derreteu. Sem pureza nem escória desde a revisão O5b (seção 19). O cadinho vazio não tem o
 * componente.
 *
 * <p>{@link #look()} é o estado do desenho (propriedade de item {@code oldstories:crucible}): 0 vazio, 1 com minério,
 * 2 derretido. O desenho 3 (escória por cima) ficou sem uso.
 */
public record CrucibleContents(Optional<ResourceLocation> material, int ores, boolean molten) {

    public static final CrucibleContents EMPTY = new CrucibleContents(Optional.empty(), 0, false);

    public static final Codec<CrucibleContents> CODEC = RecordCodecBuilder.create(i -> i.group(
            ResourceLocation.CODEC.optionalFieldOf("material").forGetter(CrucibleContents::material),
            Codec.INT.optionalFieldOf("ores", 0).forGetter(CrucibleContents::ores),
            Codec.BOOL.optionalFieldOf("molten", false).forGetter(CrucibleContents::molten)
    ).apply(i, CrucibleContents::new));

    public static CrucibleContents of(ItemStack stack) {
        return stack.get(ModDataComponents.CRUCIBLE.get());
    }

    public int look() {
        if (ores <= 0) {
            return 0;
        }
        return molten ? 2 : 1;
    }

    public CrucibleContents add(ResourceLocation metal) {
        return new CrucibleContents(Optional.of(metal), ores + 1, molten);
    }

    public CrucibleContents melt() {
        return new CrucibleContents(material, ores, true);
    }

    public static void put(ItemStack stack, CrucibleContents contents) {
        if (contents == null || contents.ores <= 0) {
            stack.remove(ModDataComponents.CRUCIBLE.get());
        } else {
            stack.set(ModDataComponents.CRUCIBLE.get(), contents);
        }
    }
}
