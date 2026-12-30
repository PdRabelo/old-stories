package com.oldstories.mixin.client;

import net.minecraft.client.gui.screens.DeathScreen;
import net.minecraft.network.chat.Component;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.gen.Accessor;

/** O que matou o jogador e se o mundo é hardcore, para a tela do mod no lugar da do jogo. */
@Mixin(DeathScreen.class)
public interface DeathScreenAccessor {
    @Accessor("causeOfDeath")
    Component oldstories$cause();

    @Accessor("hardcore")
    boolean oldstories$hardcore();
}
