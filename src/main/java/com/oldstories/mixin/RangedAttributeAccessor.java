package com.oldstories.mixin;

import net.minecraft.world.entity.ai.attributes.RangedAttribute;
import org.spongepowered.asm.mixin.Mutable;
import org.spongepowered.asm.mixin.gen.Accessor;
import org.spongepowered.asm.mixin.Mixin;

/** O teto de um atributo do vanilla (a vida máxima para em 1024, e o Campeão Caído tem mais que isso). */
@Mixin(RangedAttribute.class)
public interface RangedAttributeAccessor {
    @Mutable
    @Accessor("maxValue")
    void oldstories$setMaxValue(double max);
}
