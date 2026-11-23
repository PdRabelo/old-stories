package com.oldstories.client;

import com.mojang.blaze3d.platform.InputConstants;
import com.oldstories.client.screen.CharacterScreen;
import com.oldstories.combat.CombatMode;
import com.oldstories.network.SetCombatModePayload;
import com.oldstories.network.UseSkillPayload;
import com.oldstories.player.PlayerClass;

import net.minecraft.ChatFormatting;
import net.minecraft.client.KeyMapping;
import net.minecraft.client.Minecraft;
import net.minecraft.network.chat.Component;
import net.neoforged.neoforge.client.event.ClientTickEvent;
import net.neoforged.neoforge.client.event.RegisterKeyMappingsEvent;
import net.neoforged.neoforge.network.PacketDistributor;

/** Teclas do mod. Podem ser trocadas em Opções > Controles. */
public final class ClientKeys {
    private ClientKeys() {}

    public static final String CATEGORY = "key.categories.oldstories";

    public static final KeyMapping CHARACTER_SCREEN =
            new KeyMapping("key.oldstories.character", InputConstants.KEY_K, CATEGORY);
    public static final KeyMapping TOGGLE_COMBAT =
            new KeyMapping("key.oldstories.combat_mode", InputConstants.KEY_R, CATEGORY);

    /** Modo de combate do jogador local (estado guardado em {@link CombatMode}). */
    public static boolean isCombatMode() {
        return CombatMode.isLocalActive();
    }

    public static void register(RegisterKeyMappingsEvent event) {
        event.register(CHARACTER_SCREEN);
        event.register(TOGGLE_COMBAT);
    }

    /**
     * Roda antes do Minecraft processar as teclas no tick. Assim, no modo de combate,
     * as teclas 1 a 9 são consumidas aqui e não chegam a trocar o slot da hotbar.
     */
    public static void onClientTickPre(ClientTickEvent.Pre event) {
        Minecraft mc = Minecraft.getInstance();
        if (mc.player == null || mc.screen != null) {
            return;
        }
        while (TOGGLE_COMBAT.consumeClick()) {
            boolean active = !CombatMode.isLocalActive();
            CombatMode.setLocalActive(active);
            PacketDistributor.sendToServer(new SetCombatModePayload(active));
            mc.player.displayClientMessage(Component.translatable(active
                    ? "message.oldstories.combat_mode.on" : "message.oldstories.combat_mode.off")
                    .withStyle(active ? ChatFormatting.GOLD : ChatFormatting.GRAY), true);
        }
        if (CombatMode.isLocalActive()) {
            for (int slot = 0; slot < PlayerClass.SKILL_BAR_SIZE; slot++) {
                while (mc.options.keyHotbarSlots[slot].consumeClick()) {
                    PacketDistributor.sendToServer(new UseSkillPayload(slot));
                }
            }
        }
    }

    public static void onClientTickPost(ClientTickEvent.Post event) {
        Minecraft mc = Minecraft.getInstance();
        ClientSkillState.tick();
        while (CHARACTER_SCREEN.consumeClick()) {
            if (mc.player != null && mc.screen == null) {
                mc.setScreen(new CharacterScreen());
            }
        }
    }
}
