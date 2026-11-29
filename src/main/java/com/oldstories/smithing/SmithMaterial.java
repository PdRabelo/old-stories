package com.oldstories.smithing;

import java.util.List;

import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import com.oldstories.data.DataDefinitions;

import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.item.ItemStack;

/**
 * Um metal da ferraria, lido de {@code data/<namespace>/oldstories/smith_material/<id>.json}
 * (docs/OFICIOS_FERRARIA.md seções 5 e 15).
 *
 * <pre>
 * {"name": "Ferro", "items": ["minecraft:iron_ingot", "oldstories:workpiece"],
 *  "heat_per_second": 0.18, "cool_per_second": 0.035}
 * </pre>
 *
 * <p>Na O4 só entra o que o calor precisa: quais itens são deste metal, a rapidez com que a peça se aproxima do
 * calor do braseiro no ninho ({@code heat_per_second}: fração da distância por segundo) e com que ela esfria fora
 * dele ({@code cool_per_second}: fração da temperatura por segundo). Tier, calor de fusão, janela de trabalho e a
 * faixa de números do item chegam na O5 e na O6, no mesmo arquivo.
 *
 * <p>A peça em obra ainda não diz o próprio metal (o componente {@code workpiece} é da O5): enquanto isso ela conta
 * como o primeiro material que a lista em {@code items}.
 */
public record SmithMaterial(String name, List<ResourceLocation> items, float heatPerSecond, float coolPerSecond) {

    public static final Codec<SmithMaterial> CODEC = RecordCodecBuilder.create(i -> i.group(
            Codec.STRING.fieldOf("name").forGetter(SmithMaterial::name),
            ResourceLocation.CODEC.listOf().optionalFieldOf("items", List.of()).forGetter(SmithMaterial::items),
            Codec.floatRange(0.001F, 10F).optionalFieldOf("heat_per_second", 0.18F)
                    .forGetter(SmithMaterial::heatPerSecond),
            Codec.floatRange(0.001F, 10F).optionalFieldOf("cool_per_second", 0.035F)
                    .forGetter(SmithMaterial::coolPerSecond)
    ).apply(i, SmithMaterial::new));

    public static final DataDefinitions<SmithMaterial> MATERIALS =
            new DataDefinitions<>("oldstories/smith_material", CODEC, "metal da ferraria");

    /** O metal de que o item é feito, ou null se ele não for metal da ferraria (não esquenta). */
    public static SmithMaterial of(ItemStack stack) {
        if (stack.isEmpty()) {
            return null;
        }
        ResourceLocation id = BuiltInRegistries.ITEM.getKey(stack.getItem());
        for (SmithMaterial material : MATERIALS.all()) {
            if (material.items.contains(id)) {
                return material;
            }
        }
        return null;
    }
}
