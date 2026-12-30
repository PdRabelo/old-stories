package com.oldstories.mixin.client;

import net.minecraft.client.Minecraft;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.gen.Invoker;

/** O clique direito do jogo, para a tecla de usar do modo de combate ({@code FightKeys}). */
@Mixin(Minecraft.class)
public interface MinecraftAccessor {
    @Invoker("startUseItem")
    void oldstories$startUseItem();
}
