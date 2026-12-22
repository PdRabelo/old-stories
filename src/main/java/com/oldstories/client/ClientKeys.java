package com.oldstories.client;

import com.mojang.blaze3d.platform.InputConstants;
import com.oldstories.client.screen.CharacterTabs;
import com.oldstories.client.screen.QuestJournalScreen;
import com.oldstories.combat.CombatMode;
import com.oldstories.combat.DodgeImpulse;
import com.oldstories.network.DodgePayload;
import com.oldstories.network.SetCombatModePayload;
import com.oldstories.network.ToggleWorkshopPayload;
import com.oldstories.network.UseSkillPayload;
import com.oldstories.player.ClassDefinition;

import net.minecraft.ChatFormatting;
import net.minecraft.client.KeyMapping;
import net.minecraft.client.Minecraft;
import net.minecraft.client.player.LocalPlayer;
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
    /** A aba de skills direto (sem tecla de fábrica: o K abre a janela na última aba usada). */
    public static final KeyMapping SKILL_TREE =
            new KeyMapping("key.oldstories.skill_tree", InputConstants.UNKNOWN.getValue(), CATEGORY);
    public static final KeyMapping TOGGLE_COMBAT =
            new KeyMapping("key.oldstories.combat_mode", InputConstants.KEY_R, CATEGORY);
    public static final KeyMapping DODGE =
            new KeyMapping("key.oldstories.dodge", InputConstants.KEY_LALT, CATEGORY);
    public static final KeyMapping QUEST_JOURNAL =
            new KeyMapping("key.oldstories.quest_journal", InputConstants.KEY_J, CATEGORY);
    /** Sai do modo oficina, ou entra na oficina mais perto (docs/OFICIOS_FERRARIA.md 6.4). */
    public static final KeyMapping WORKSHOP =
            new KeyMapping("key.oldstories.workshop", InputConstants.KEY_G, CATEGORY);

    /** Último tick de jogo em que o jogador esquivou (para respeitar a recarga sem esperar o servidor). */
    private static final DodgeImpulse.Gate DODGE_GATE = new DodgeImpulse.Gate();

    /** Modo de combate do jogador local (estado guardado em {@link CombatMode}). */
    public static boolean isCombatMode() {
        return CombatMode.isLocalActive();
    }

    public static void register(RegisterKeyMappingsEvent event) {
        event.register(CHARACTER_SCREEN);
        event.register(SKILL_TREE);
        event.register(TOGGLE_COMBAT);
        event.register(DODGE);
        event.register(QUEST_JOURNAL);
        event.register(WORKSHOP);
    }

    /**
     * Esquiva: impulso na direção em que o jogador está andando (para trás, se estiver parado).
     * O movimento do jogador é controlado pelo cliente, então o impulso é aplicado aqui (código comum em
     * {@link DodgeImpulse}, o mesmo do jogador falso do laboratório); o servidor cobra a stamina e dá a
     * invulnerabilidade.
     */
    private static void tryDodge(Minecraft mc) {
        LocalPlayer player = mc.player;
        // corpo a corpo: a esquiva cancela o golpe no preparo e na recuperação, não no ativo (melee_rules → cancel)
        if (player == null || !com.oldstories.client.melee.ClientMelee.canDodge()) {
            return;
        }
        if (DodgeImpulse.tryApply(player, DODGE_GATE, player.input.forwardImpulse, player.input.leftImpulse,
                ClientStatsCache.stamina(), ClientStatsCache.stat("dodge_distance"),
                ClientStatsCache.stat("dodge_cost_reduction"))) {
            com.oldstories.client.melee.ClientMelee.dodged();
            PacketDistributor.sendToServer(DodgePayload.INSTANCE);
        }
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
        while (DODGE.consumeClick()) {
            tryDodge(mc);
        }
        while (WORKSHOP.consumeClick()) {
            PacketDistributor.sendToServer(ToggleWorkshopPayload.INSTANCE);
        }
        if (CombatMode.isLocalActive()) {
            for (int slot = 0; slot < ClassDefinition.SKILL_BAR_SIZE; slot++) {
                while (mc.options.keyHotbarSlots[slot].consumeClick()) {
                    PacketDistributor.sendToServer(new UseSkillPayload(slot));
                }
            }
        }
    }

    public static void onClientTickPost(ClientTickEvent.Post event) {
        Minecraft mc = Minecraft.getInstance();
        ClientSkillState.tick();
        ClientDamageNumbers.tick();
        while (CHARACTER_SCREEN.consumeClick()) {
            if (mc.player != null && mc.screen == null) {
                mc.setScreen(CharacterTabs.openLast());
            }
        }
        while (SKILL_TREE.consumeClick()) {
            if (mc.player != null && mc.screen == null) {
                mc.setScreen(CharacterTabs.create(CharacterTabs.Tab.SKILLS));
            }
        }
        while (QUEST_JOURNAL.consumeClick()) {
            if (mc.player != null && mc.screen == null) {
                mc.setScreen(new QuestJournalScreen());
            }
        }
    }
}
