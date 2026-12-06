package com.oldstories.smithing;

import java.util.Collections;
import java.util.LinkedHashMap;
import java.util.Map;
import java.util.Optional;

import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import com.oldstories.registry.ModDataComponents;

import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.item.ItemStack;

/**
 * O que está dentro do cadinho (componente {@code oldstories:crucible}, docs/OFICIOS_FERRARIA.md 8.1 e 5.2): os itens
 * que entraram e quantos de cada (a mistura, revisão O8-3), se é <b>liga</b> (algo entrou agachado), se já derreteu e
 * o metal que saiu. O cadinho vazio não tem o componente.
 *
 * <ul>
 * <li>Metal puro: só minério de um metal, entrando de pé, até {@code ores_per_ingot}; funde quando fecha a conta.
 * <li>Liga: o que entra agachado marca a mistura como liga, e aí ela só funde quando fecha uma {@link SmithAlloy}
 * (assim o ferro não funde sozinho antes de o carvão entrar).
 * </ul>
 *
 * <p>O campo {@code material} guarda o metal que saiu ao derreter (o nome é o de antes da O8-3, para os cadinhos já
 * derretidos dos mundos antigos continuarem valendo). {@link #look()} é o estado do desenho (propriedade de item
 * {@code oldstories:crucible}): 0 vazio, 1 com minério, 2 derretido.
 */
public record CrucibleContents(Map<ResourceLocation, Integer> items, boolean alloy, boolean molten,
                               Optional<ResourceLocation> metal) {

    public static final CrucibleContents EMPTY = new CrucibleContents(Map.of(), false, false, Optional.empty());

    public static final Codec<CrucibleContents> CODEC = RecordCodecBuilder.create(i -> i.group(
            Codec.unboundedMap(ResourceLocation.CODEC, Codec.intRange(1, 64)).optionalFieldOf("items", Map.of())
                    .forGetter(CrucibleContents::items),
            Codec.BOOL.optionalFieldOf("alloy", false).forGetter(CrucibleContents::alloy),
            Codec.BOOL.optionalFieldOf("molten", false).forGetter(CrucibleContents::molten),
            ResourceLocation.CODEC.optionalFieldOf("material").forGetter(CrucibleContents::metal)
    ).apply(i, CrucibleContents::new));

    public static CrucibleContents of(ItemStack stack) {
        return stack.get(ModDataComponents.CRUCIBLE.get());
    }

    /** Quantos itens entraram. */
    public int count() {
        int n = 0;
        for (int c : items.values()) {
            n += c;
        }
        return n;
    }

    public boolean isEmpty() {
        return !molten && count() <= 0;
    }

    public int look() {
        if (molten) {
            return 2;
        }
        return count() > 0 ? 1 : 0;
    }

    /** A mistura com mais um item; {@code asAlloy} marca como liga (entrou agachado). */
    public CrucibleContents with(ResourceLocation item, boolean asAlloy) {
        Map<ResourceLocation, Integer> next = new LinkedHashMap<>(items);
        next.merge(item, 1, Integer::sum);
        return new CrucibleContents(Collections.unmodifiableMap(next), alloy || asAlloy, molten, metal);
    }

    public CrucibleContents melt(ResourceLocation result) {
        return new CrucibleContents(Map.of(), false, true, Optional.of(result));
    }

    /**
     * O metal puro da mistura: só minério (ou sucata) de um único metal, sem liga. Vazio se a mistura tem outra
     * coisa, mais de um metal, ou é liga.
     */
    public Optional<SmithMaterial> pure() {
        if (alloy || items.isEmpty()) {
            return Optional.empty();
        }
        SmithMaterial found = null;
        for (ResourceLocation id : items.keySet()) {
            SmithMaterial m = SmithMaterial.ofOre(new ItemStack(BuiltInRegistries.ITEM.get(id)));
            if (m == null || (found != null && found != m)) {
                return Optional.empty();
            }
            found = m;
        }
        return Optional.ofNullable(found);
    }

    /**
     * O metal pelo qual o cadinho esquenta: o que derreteu, ou o primeiro metal da mistura (minério ou lingote).
     */
    public Optional<ResourceLocation> heatingMetal() {
        if (molten) {
            return metal;
        }
        for (ResourceLocation id : items.keySet()) {
            ItemStack stack = new ItemStack(BuiltInRegistries.ITEM.get(id));
            SmithMaterial m = SmithMaterial.ofOre(stack);
            if (m == null) {
                m = SmithMaterial.ofIngot(stack);
            }
            if (m != null) {
                return Optional.ofNullable(m.id());
            }
        }
        return Optional.empty();
    }

    public static void put(ItemStack stack, CrucibleContents contents) {
        if (contents == null || contents.isEmpty()) {
            stack.remove(ModDataComponents.CRUCIBLE.get());
        } else {
            stack.set(ModDataComponents.CRUCIBLE.get(), contents);
        }
    }
}
