package com.oldstories.registry;

import java.util.function.Supplier;

import com.mojang.serialization.Codec;
import com.oldstories.OldStories;
import com.oldstories.smithing.Temperature;

import net.minecraft.core.component.DataComponentType;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.codec.ByteBufCodecs;
import net.minecraft.world.item.component.ItemContainerContents;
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

    /**
     * Temperatura de uma peça de metal: valor, momento em que foi lida e o esfriamento do metal
     * (docs/OFICIOS_FERRARIA.md seção 7). Acima do limiar de "quente" a peça só anda na tenaz.
     */
    public static final Supplier<DataComponentType<Temperature>> TEMPERATURE = COMPONENTS.register("temperature",
            () -> DataComponentType.<Temperature>builder()
                    .persistent(Temperature.CODEC)
                    .networkSynchronized(Temperature.STREAM_CODEC)
                    .build());

    /** A peça presa na tenaz (uma só). Ela vive aqui, não no inventário, enquanto a tenaz a segura. */
    public static final Supplier<DataComponentType<ItemContainerContents>> HELD_PIECE = COMPONENTS.register("held_piece",
            () -> DataComponentType.<ItemContainerContents>builder()
                    .persistent(ItemContainerContents.CODEC)
                    .networkSynchronized(ItemContainerContents.STREAM_CODEC)
                    .cacheEncoding()
                    .build());
}
