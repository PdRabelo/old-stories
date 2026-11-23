package com.oldstories.gameplay;

import net.minecraft.core.component.DataComponents;
import net.minecraft.world.item.Item;
import net.neoforged.neoforge.event.ModifyDefaultComponentsEvent;

/**
 * Pacotes maiores: todo item que empilha até 64 passa a empilhar até 99.
 *
 * 99 é o teto do próprio jogo: o formato de salvamento dos itens e o componente
 * "max_stack_size" só aceitam de 1 a 99 (passar disso faria itens sumirem ao salvar).
 * Itens que empilham 16 (pérolas, ovos, placas...) ou 1 (ferramentas, poções) ficam como estão.
 */
public final class StackSizes {
    private StackSizes() {}

    private static final int VANILLA_STACK = 64;
    public static final int MAX_STACK = Item.ABSOLUTE_MAX_STACK_SIZE;

    public static void onModifyDefaultComponents(ModifyDefaultComponentsEvent event) {
        event.modifyMatching(item -> item.getDefaultMaxStackSize() == VANILLA_STACK,
                builder -> builder.set(DataComponents.MAX_STACK_SIZE, MAX_STACK));
    }
}
