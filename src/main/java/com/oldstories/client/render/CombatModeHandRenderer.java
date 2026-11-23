package com.oldstories.client.render;

import java.util.Map;
import java.util.WeakHashMap;

import com.oldstories.combat.CombatMode;

import net.minecraft.client.Minecraft;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.neoforged.neoforge.client.event.RenderFrameEvent;
import net.neoforged.neoforge.client.event.RenderHandEvent;
import net.neoforged.neoforge.client.event.RenderPlayerEvent;

/**
 * No modo de combate, as mãos ficam vazias na tela.
 * Primeira pessoa: a mão não é desenhada.
 * Terceira pessoa (você ou outros jogadores): os itens da mão são tirados só durante o desenho
 * do jogador e devolvidos logo em seguida. Nada muda no inventário de verdade (que fica no servidor).
 *
 * Para ser robusto:
 * - o "Pre" é registrado com prioridade mínima, então só troca os itens se nenhum outro mod
 *   tiver cancelado o desenho (se cancelasse, o "Post" não viria e o item não voltaria);
 * - no começo de cada quadro, qualquer item que ficou para trás é devolvido.
 */
public final class CombatModeHandRenderer {
    private CombatModeHandRenderer() {}

    private record HeldItems(int slot, ItemStack mainHand, ItemStack offHand) {}

    private static final Map<Player, HeldItems> HIDDEN = new WeakHashMap<>();

    public static void onRenderHand(RenderHandEvent event) {
        if (CombatMode.isLocalActive()) {
            event.setCanceled(true);
        }
    }

    /** Registrar com EventPriority.LOWEST. */
    public static void onRenderPlayerPre(RenderPlayerEvent.Pre event) {
        Player player = event.getEntity();
        if (!isInCombatMode(player) || HIDDEN.containsKey(player)) {
            return;
        }
        Inventory inventory = player.getInventory();
        int slot = inventory.selected;
        if (!Inventory.isHotbarSlot(slot)) {
            return;
        }
        HIDDEN.put(player, new HeldItems(slot, inventory.items.get(slot), inventory.offhand.get(0)));
        inventory.items.set(slot, ItemStack.EMPTY);
        inventory.offhand.set(0, ItemStack.EMPTY);
    }

    public static void onRenderPlayerPost(RenderPlayerEvent.Post event) {
        restore(event.getEntity());
    }

    /** Rede de segurança: devolve qualquer item que não tenha voltado no quadro anterior. */
    public static void onRenderFrame(RenderFrameEvent.Pre event) {
        if (!HIDDEN.isEmpty()) {
            for (Player player : HIDDEN.keySet().toArray(new Player[0])) {
                restore(player);
            }
        }
    }

    private static void restore(Player player) {
        HeldItems held = HIDDEN.remove(player);
        if (held == null) {
            return;
        }
        Inventory inventory = player.getInventory();
        inventory.items.set(held.slot(), held.mainHand());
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
