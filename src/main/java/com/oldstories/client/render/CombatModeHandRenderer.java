package com.oldstories.client.render;

import java.util.Map;
import java.util.WeakHashMap;

import javax.annotation.Nullable;

import com.oldstories.combat.CombatMode;
import com.oldstories.combat.melee.WeaponFamilies;

import net.minecraft.client.Minecraft;
import net.minecraft.client.model.HumanoidModel;
import net.minecraft.client.model.PlayerModel;
import net.minecraft.client.player.AbstractClientPlayer;
import net.minecraft.world.entity.HumanoidArm;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.neoforged.neoforge.client.event.RenderFrameEvent;
import net.neoforged.neoforge.client.event.RenderHandEvent;
import net.neoforged.neoforge.client.event.RenderPlayerEvent;

/**
 * No modo de combate, as mãos ficam vazias na tela (menos a arma de corpo a corpo e o escudo).
 * Primeira pessoa: a mão não é desenhada.
 * Terceira pessoa (você ou outros jogadores): os itens da mão são tirados só durante o desenho
 * do jogador e devolvidos logo em seguida. Nada muda no inventário de verdade (que fica no servidor).
 *
 * O par num item só (katar) usa a mesma troca, com ou sem modo de combate: durante o desenho a mão secundária mostra a
 * mesma arma. Na primeira pessoa parada quem faz isso é o {@code ItemInHandRendererMixin}.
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
        if (CombatMode.isLocalActive() && !staysVisible(Minecraft.getInstance().player, event.getItemStack())) {
            event.setCanceled(true);
        }
    }

    /**
     * Arma de corpo a corpo e escudo continuam na mão no modo de combate: são com eles que se luta
     * (docs/COMBATE_CORPO_A_CORPO.md).
     */
    public static boolean staysVisible(ItemStack stack) {
        return !stack.isEmpty() && (com.oldstories.combat.melee.WeaponFamilies.familyOf(stack) != null
                || com.oldstories.combat.melee.ShieldBlock.shieldOf(stack) != null);
    }

    /** O que {@code player} está bebendo ou comendo também aparece, enquanto bebe. */
    private static boolean staysVisible(@Nullable Player player, ItemStack stack) {
        return staysVisible(stack) || player != null && player.isUsingItem() && !stack.isEmpty()
                && ItemStack.isSameItem(player.getUseItem(), stack);
    }

    /** Registrar com EventPriority.LOWEST. */
    public static void onRenderPlayerPre(RenderPlayerEvent.Pre event) {
        Player player = event.getEntity();
        boolean combat = isInCombatMode(player);
        boolean pair = WeaponFamilies.holdsPair(player);
        if ((!combat && !pair) || HIDDEN.containsKey(player)) {
            return;
        }
        Inventory inventory = player.getInventory();
        int slot = inventory.selected;
        if (!Inventory.isHotbarSlot(slot)) {
            return;
        }
        ItemStack main = inventory.items.get(slot);
        ItemStack off = inventory.offhand.get(0);
        if (!pair && staysVisible(player, main) && (off.isEmpty() || staysVisible(player, off))) {
            return;                                   // arma e escudo ficam à vista
        }
        HIDDEN.put(player, new HeldItems(slot, main, off));
        if (pair) {
            inventory.offhand.set(0, main);
            // a pose do braço já foi escolhida (mão vazia): o braço da segunda arma segura como o da primeira
            PlayerModel<AbstractClientPlayer> model = event.getRenderer().getModel();
            if (player.getMainArm() == HumanoidArm.RIGHT) {
                model.leftArmPose = HumanoidModel.ArmPose.ITEM;
            } else {
                model.rightArmPose = HumanoidModel.ArmPose.ITEM;
            }
            return;
        }
        if (!staysVisible(player, main)) {
            inventory.items.set(slot, ItemStack.EMPTY);
        }
        if (!staysVisible(player, off)) {
            inventory.offhand.set(0, ItemStack.EMPTY);
        }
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
