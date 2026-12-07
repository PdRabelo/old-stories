package com.oldstories.smithing;

import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import com.oldstories.registry.ModDataComponents;

import net.minecraft.resources.ResourceLocation;
import net.minecraft.util.StringRepresentable;
import net.minecraft.world.item.ItemStack;

/**
 * O que um esboço de ferreiro ensina (componente {@code oldstories:sketch} no {@code smith_sketch},
 * docs/OFICIOS_FERRARIA.md seção 12): uma receita de arma ({@code smith_recipe}) ou uma liga ({@code smith_alloy}).
 * Um item só para os dois; nas lojas e nos drops vai como componente:
 *
 * <pre>
 * {"id": "oldstories:smith_sketch", "components": {"oldstories:sketch": {"type": "alloy", "id": "oldstories:steel"}}}
 * </pre>
 */
public record SmithSketch(Kind kind, ResourceLocation id) {

    public enum Kind implements StringRepresentable {
        RECIPE("recipe"), ALLOY("alloy");

        public static final Codec<Kind> CODEC = StringRepresentable.fromEnum(Kind::values);

        private final String name;

        Kind(String name) {
            this.name = name;
        }

        @Override
        public String getSerializedName() {
            return name;
        }
    }

    public static final Codec<SmithSketch> CODEC = RecordCodecBuilder.create(i -> i.group(
            Kind.CODEC.fieldOf("type").forGetter(SmithSketch::kind),
            ResourceLocation.CODEC.fieldOf("id").forGetter(SmithSketch::id)
    ).apply(i, SmithSketch::new));

    public static SmithSketch of(ItemStack stack) {
        return stack.get(ModDataComponents.SKETCH.get());
    }
}
