package com.oldstories.registry;

import java.util.function.Supplier;

import com.mojang.serialization.Codec;
import com.oldstories.OldStories;

import net.minecraft.core.component.DataComponentType;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.codec.ByteBufCodecs;
import net.neoforged.neoforge.registries.DeferredRegister;

/** Dados que o mod guarda nos itens (Data Components). */
public final class ModDataComponents {
    private ModDataComponents() {}

    public static final DeferredRegister<DataComponentType<?>> COMPONENTS =
            DeferredRegister.create(Registries.DATA_COMPONENT_TYPE, OldStories.MODID);

    /**
     * Pureza do minério (1 a 100, em degraus para a pilha não se partir em cem), rolada na coleta
     * (docs/OFICIOS_FERRARIA.md 13.1). Vira menos escória na fundição.
     */
    public static final Supplier<DataComponentType<Integer>> PURITY = COMPONENTS.register("purity",
            () -> DataComponentType.<Integer>builder()
                    .persistent(Codec.intRange(1, 100))
                    .networkSynchronized(ByteBufCodecs.VAR_INT)
                    .build());
}
