package com.oldstories.mixin.client;

import net.minecraft.client.gui.Gui;
import net.minecraft.network.chat.Component;
import net.minecraft.world.item.ItemStack;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.gen.Accessor;

/** A mensagem de cima da hotbar e o nome do item na mão, que o {@code NoticeHud} desenha no lugar do jogo. */
@Mixin(Gui.class)
public interface GuiAccessor {
    @Accessor("overlayMessageString")
    Component oldstories$message();

    @Accessor("overlayMessageTime")
    int oldstories$messageTicks();

    @Accessor("lastToolHighlight")
    ItemStack oldstories$namedItem();

    @Accessor("toolHighlightTimer")
    int oldstories$nameTicks();
}
