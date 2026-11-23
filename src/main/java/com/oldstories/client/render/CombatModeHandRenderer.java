package com.oldstories.client.render;

import java.util.WeakHashMap;

import com.oldstories.combat.CombatMode;

import net.minecraft.client.Minecraft;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.neoforged.neoforge.client.event.RenderHandEvent;
import net.neoforged.neoforge.client.event.RenderPlayerEvent;

/**
 * No modo de combate, as mãos ficam vazias na tela.
 * Primeira pessoa: a mão não é desenhada.
 * Terceira pessoa (você ou outros jogadores): os itens da mão são tirados só durante o desenho
 * do jogador e devolvidos logo em seguida. Nada muda no inventário de verdade (que fica no servidor).
 */
public final class CombatModeHandRenderer {
    private CombatModeHandRenderer() {}

    private record HeldItems(ItemStack mainHand, ItemStack offHand) {}

    private static final WeakHashMap<Player, HeldItems> HIDDEN = new WeakHashMap<>();

    public static void onRenderHand(RenderHandEvent event) {
        if (CombatMode.isLocalActive()) {
            event.setCanceled(true);
        }
    }

    public static void onRenderPlayerPre(RenderPlayerEvent.Pre event) {
        Player player = event.getEntity();
        if (!isInCombatMode(player)) {
            return;
        }
        Inventory inventory = player.getInventory();
        if (!Inventory.isHotbarSlot(inventory.selected)) {
            return;
        }
        HIDDEN.put(player, new HeldItems(inventory.items.get(inventory.selected), inventory.offhand.get(0)));
        inventory.items.set(inventory.selected, ItemStack.EMPTY);
        inventory.offhand.set(0, ItemStack.EMPTY);
    }

    public static void onRenderPlayerPost(RenderPlayerEvent.Post event) {
        Player player = event.getEntity();
        HeldItems held = HIDDEN.remove(player);
        if (held == null) {
            return;
        }
        Inventory inventory = player.getInventory();
        inventory.items.set(inventory.selected, held.mainHand());
        inventory.offhand.set(0, held.offHand());
    }

    private static boolean isInCombatMode(Player player) {
        Minecraft mc = Minecraft.getInstance();
        if (player == mc.player) {
            return CombatMode.isLocalActive();
        }
        return CombatMode.isRemoteActive(player.getId());
    }
}
