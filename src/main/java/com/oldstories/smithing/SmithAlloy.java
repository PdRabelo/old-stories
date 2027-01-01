package com.oldstories.smithing;

import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.Optional;

import org.jetbrains.annotations.Nullable;

import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import com.oldstories.data.DataDefinitions;

import net.minecraft.core.Holder;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.chat.Component;
import net.minecraft.network.chat.MutableComponent;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.tags.TagKey;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;

/**
 * Uma liga da ferraria, lida de {@code data/<namespace>/oldstories/smith_alloy/<id>.json} (docs/OFICIOS_FERRARIA.md
 * 5.2, revisão O8). A liga é uma <b>receita fixa</b>: ingredientes e quantidades exatas, sem faixa de proporção. Quem
 * conhece a liga e tem o nível faz sempre; não há como errar a mistura.
 *
 * <pre>
 * {"result": "oldstories:steel", "profession_level": 15, "known": true,
 *  "ingredients": [{"material": "oldstories:iron", "count": 3},
 *                  {"tag": "oldstories:forge_fuel", "count": 1}]}
 * </pre>
 *
 * <ul>
 * <li>O nome é o do metal que sai ({@code oldstories.smith_material.<caminho de result>}).
 * <li>{@code result}: o metal ({@code smith_material}) que a mistura vira ao fundir; funde no calor de fusão dele.
 * <li>Um ingrediente é {@code material} (o minério, a sucata ou o lingote daquele metal), {@code item} ou {@code tag}.
 * <li>{@code known}: no piloto, se todo mundo já conhece a liga. A partir da O8-4, conhecer é ler o esboço.
 * </ul>
 */
public record SmithAlloy(ResourceLocation result, int professionLevel, boolean known, List<Ingredient> ingredients) {

    /** Um ingrediente: o que vale e quantos a liga pede. */
    public record Ingredient(Optional<ResourceLocation> material, Optional<ResourceLocation> item,
                             Optional<TagKey<Item>> tag, int count) {
        static final Codec<Ingredient> CODEC = RecordCodecBuilder.create(i -> i.group(
                ResourceLocation.CODEC.optionalFieldOf("material").forGetter(Ingredient::material),
                ResourceLocation.CODEC.optionalFieldOf("item").forGetter(Ingredient::item),
                TagKey.codec(Registries.ITEM).optionalFieldOf("tag").forGetter(Ingredient::tag),
                Codec.intRange(1, 16).optionalFieldOf("count", 1).forGetter(Ingredient::count)
        ).apply(i, Ingredient::new));

        /** Se o item vale por este ingrediente. */
        public boolean matches(ResourceLocation id) {
            if (material.isPresent()) {
                SmithMaterial metal = SmithMaterial.get(material.get());
                return metal != null && (metal.ores().contains(id)
                        || metal.ingot().map(id::equals).orElse(false));
            }
            if (item.isPresent()) {
                return item.get().equals(id);
            }
            if (tag.isPresent()) {
                return BuiltInRegistries.ITEM.getHolder(id).map(h -> h.is(tag.get())).orElse(false);
            }
            return false;
        }

        /** O desenho do ingrediente: o lingote do metal, o item, ou o primeiro item da tag. */
        public ItemStack icon() {
            if (material.isPresent()) {
                SmithMaterial metal = SmithMaterial.get(material.get());
                return metal == null ? ItemStack.EMPTY : metal.ores().isEmpty() ? metal.ingot().map(id -> new ItemStack(
                        SmithMaterial.item(id))).orElse(ItemStack.EMPTY) : new ItemStack(SmithMaterial.item(metal.ores().getFirst()));
            }
            if (item.isPresent()) {
                return new ItemStack(BuiltInRegistries.ITEM.get(item.get()));
            }
            if (tag.isPresent()) {
                for (Holder<Item> holder : BuiltInRegistries.ITEM.getTagOrEmpty(tag.get())) {
                    return new ItemStack(holder);
                }
            }
            return ItemStack.EMPTY;
        }

        /** O nome do ingrediente: o metal, o item, ou o primeiro item da tag. */
        public Component display() {
            if (material.isPresent()) {
                return SmithMaterial.nameOf(material.get());
            }
            if (item.isPresent()) {
                return new ItemStack(BuiltInRegistries.ITEM.get(item.get())).getHoverName();
            }
            if (tag.isPresent()) {
                for (Holder<Item> holder : BuiltInRegistries.ITEM.getTagOrEmpty(tag.get())) {
                    return new ItemStack(holder).getHoverName();
                }
            }
            return Component.literal("?");
        }
    }

    public static final Codec<SmithAlloy> CODEC = RecordCodecBuilder.create(i -> i.group(
            ResourceLocation.CODEC.fieldOf("result").forGetter(SmithAlloy::result),
            Codec.intRange(1, 1000).optionalFieldOf("profession_level", 1).forGetter(SmithAlloy::professionLevel),
            Codec.BOOL.optionalFieldOf("known", false).forGetter(SmithAlloy::known),
            Ingredient.CODEC.listOf().fieldOf("ingredients").forGetter(SmithAlloy::ingredients)
    ).apply(i, SmithAlloy::new));

    public static final DataDefinitions<SmithAlloy> ALLOYS =
            new DataDefinitions<>("oldstories/smith_alloy", CODEC, "liga da ferraria");

    @Nullable
    public static SmithAlloy get(ResourceLocation id) {
        return ALLOYS.get(id);
    }

    /** As ligas em ordem de id (a primeira que serve ganha, sempre a mesma). */
    public static List<Map.Entry<ResourceLocation, SmithAlloy>> all() {
        List<Map.Entry<ResourceLocation, SmithAlloy>> out = new ArrayList<>();
        for (ResourceLocation id : ALLOYS.ids().stream().sorted().toList()) {
            out.add(Map.entry(id, ALLOYS.get(id)));
        }
        return out;
    }

    /** O nome da liga: o do metal que sai. */
    public Component displayName() {
        return SmithMaterial.nameOf(result);
    }

    /** Quantos de cada ingrediente a mistura já tem; null se algum item da mistura não serve a esta liga. */
    @Nullable
    private int[] tally(Map<ResourceLocation, Integer> items) {
        int[] have = new int[ingredients.size()];
        for (Map.Entry<ResourceLocation, Integer> e : items.entrySet()) {
            int at = -1;
            for (int i = 0; i < ingredients.size() && at < 0; i++) {
                if (ingredients.get(i).matches(e.getKey())) {
                    at = i;
                }
            }
            if (at < 0) {
                return null;
            }
            have[at] += e.getValue();
        }
        return have;
    }

    /** A mistura cabe nesta liga: todo item serve e nenhum ingrediente passa da conta. */
    public boolean accepts(Map<ResourceLocation, Integer> items) {
        int[] have = tally(items);
        if (have == null) {
            return false;
        }
        for (int i = 0; i < have.length; i++) {
            if (have[i] > ingredients.get(i).count()) {
                return false;
            }
        }
        return true;
    }

    /** A mistura fecha a liga: cada ingrediente na conta exata. */
    public boolean complete(Map<ResourceLocation, Integer> items) {
        int[] have = tally(items);
        if (have == null) {
            return false;
        }
        for (int i = 0; i < have.length; i++) {
            if (have[i] != ingredients.get(i).count()) {
                return false;
            }
        }
        return true;
    }

    /** O que falta para fechar, como "1 Carvão, 2 Ferro"; vazio se nada falta. */
    public Component missing(Map<ResourceLocation, Integer> items) {
        int[] have = tally(items);
        MutableComponent out = Component.empty();
        boolean first = true;
        for (int i = 0; i < ingredients.size(); i++) {
            int lack = ingredients.get(i).count() - (have == null ? 0 : have[i]);
            if (lack > 0) {
                out.append(first ? Component.empty() : Component.literal(", "))
                        .append(Component.literal(lack + " ")).append(ingredients.get(i).display());
                first = false;
            }
        }
        return out;
    }

    /** A primeira liga em que a mistura cabe (ou que ela fecha), ou null. */
    @Nullable
    public static Map.Entry<ResourceLocation, SmithAlloy> accepting(Map<ResourceLocation, Integer> items) {
        Map.Entry<ResourceLocation, SmithAlloy> fallback = null;
        for (Map.Entry<ResourceLocation, SmithAlloy> e : all()) {
            if (e.getValue().complete(items)) {
                return e;
            }
            if (fallback == null && e.getValue().accepts(items)) {
                fallback = e;
            }
        }
        return fallback;
    }

    /** Se o item entra em alguma liga (o carvão e o lingote, que fora da liga não vão ao cadinho). */
    public static boolean isIngredient(ResourceLocation id) {
        for (SmithAlloy alloy : ALLOYS.all()) {
            for (Ingredient ingredient : alloy.ingredients) {
                if (ingredient.matches(id)) {
                    return true;
                }
            }
        }
        return false;
    }
}
