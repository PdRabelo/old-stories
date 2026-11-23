package com.oldstories.client;

import com.mojang.blaze3d.platform.InputConstants;
import com.oldstories.client.screen.CharacterScreen;

import net.minecraft.client.KeyMapping;
import net.minecraft.client.Minecraft;
import net.neoforged.neoforge.client.event.ClientTickEvent;
import net.neoforged.neoforge.client.event.RegisterKeyMappingsEvent;

/** Teclas do mod. Podem ser trocadas em Opções > Controles. */
public final class ClientKeys {
    private ClientKeys() {}

    public static final String CATEGORY = "key.categories.oldstories";

    public static final KeyMapping CHARACTER_SCREEN =
            new KeyMapping("key.oldstories.character", InputConstants.KEY_K, CATEGORY);

    public static void register(RegisterKeyMappingsEvent event) {
        event.register(CHARACTER_SCREEN);
    }

    public static void onClientTick(ClientTickEvent.Post event) {
        Minecraft mc = Minecraft.getInstance();
        while (CHARACTER_SCREEN.consumeClick()) {
            if (mc.player != null && mc.screen == null) {
                mc.setScreen(new CharacterScreen());
            }
        }
    }
}
