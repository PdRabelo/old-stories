package com.oldstories.smithing;

import java.util.Optional;

import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import com.oldstories.registry.ModDataComponents;

import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.item.ItemStack;

/**
 * O que está dentro do cadinho (componente {@code oldstories:crucible}, docs/OFICIOS_FERRARIA.md 8.1): o metal, quantos
 * minérios, a soma das purezas, a escória que ainda falta raspar e se já derreteu. O cadinho vazio não tem o
 * componente.
 *
 * <p>{@link #look()} é o estado do desenho (propriedade de item {@code oldstories:crucible}): 0 vazio, 1 com minério,
 * 2 derretido, 3 derretido com escória por cima.
 */
public record CrucibleContents(Optional<ResourceLocation> material, int ores, int puritySum, int slag,
                               boolean molten) {

    public static final Codec<CrucibleContents> CODEC = RecordCodecBuilder.create(i -> i.group(
            ResourceLocation.CODEC.optionalFieldOf("material").forGetter(CrucibleContents::material),
            Codec.INT.optionalFieldOf("ores", 0).forGetter(CrucibleContents::ores),
            Codec.INT.optionalFieldOf("purity_sum", 0).forGetter(CrucibleContents::puritySum),
            Codec.INT.optionalFieldOf("slag", 0).forGetter(CrucibleContents::slag),
            Codec.BOOL.optionalFieldOf("molten", false).forGetter(CrucibleContents::molten)
    ).apply(i, CrucibleContents::new));

    public static CrucibleContents of(ItemStack stack) {
        return stack.get(ModDataComponents.CRUCIBLE.get());
    }

    public int averagePurity() {
        return ores <= 0 ? 0 : Math.round(puritySum / (float) ores);
    }

    public int look() {
        if (ores <= 0) {
            return 0;
        }
        return !molten ? 1 : slag > 0 ? 3 : 2;
    }

    public CrucibleContents add(ResourceLocation metal, int purity) {
        return new CrucibleContents(Optional.of(metal), ores + 1, puritySum + purity, slag, molten);
    }

    public CrucibleContents melt(int newSlag) {
        return new CrucibleContents(material, ores, puritySum, newSlag, true);
    }

    public CrucibleContents scrape() {
        return new CrucibleContents(material, ores, puritySum, Math.max(0, slag - 1), molten);
    }

    public static void put(ItemStack stack, CrucibleContents contents) {
        if (contents == null || contents.ores <= 0) {
            stack.remove(ModDataComponents.CRUCIBLE.get());
        } else {
            stack.set(ModDataComponents.CRUCIBLE.get(), contents);
        }
    }
}
