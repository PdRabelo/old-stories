package com.oldstories.client;

import com.oldstories.client.melee.ClientMelee;
import com.oldstories.combat.CombatMode;
import com.oldstories.player.Places;

import net.minecraft.client.Minecraft;
import net.minecraft.client.player.LocalPlayer;
import net.minecraft.network.protocol.game.ServerboundSetCarriedItemPacket;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.item.ItemStack;

/**
 * Os itens rápidos (docs/INTERFACE_COMBATE.md 3.1): um toque bebe ou come o que está num dos quatro primeiros lugares do
 * cinto ({@link Places}), sem segurar o botão. O item vai à mão, é usado pelo tempo de sempre (andando devagar) e a arma volta sozinha.
 *
 * <p>Esquivar ou soltar uma skill no meio desiste, sem gastar o item. O ataque não desiste: quem está batendo não pode perder a
 * poção por um clique a mais. Para o servidor é o uso de item do jogo; só o {@link CombatMode} precisou deixar passar.
 */
public final class ClientQuickUse {
    private ClientQuickUse() {}

    public static final int FIRST_SLOT = Places.QUICK;
    public static final int COUNT = Places.QUICK_COUNT;

    /** O toque no meio de um golpe espera até este tempo pelo fim dele. */
    private static final int QUEUE_TICKS = 15;
    /** Folga depois do tempo do item, para o servidor confirmar; passou disto, desiste. */
    private static final int GRACE_TICKS = 40;

    private static int queued = -1;
    private static int queuedFor;

    /** A casa que está na mão por um toque (-1 = nenhuma), a que estava antes e quanto falta para desistir. */
    private static int slot = -1;
    private static int before;
    private static int left;

    /** O item que está na casa rápida {@code index} (0 a 3). */
    public static ItemStack stack(LocalPlayer player, int index) {
        return player.getInventory().getItem(FIRST_SLOT + index);
    }

    /** Está bebendo ou comendo por um toque: o jogo não pode soltar o item por falta do botão direito apertado. */
    public static boolean isHolding() {
        return slot >= 0;
    }

    /** A casa rápida em uso (0 a 3), ou -1. */
    public static int activeIndex() {
        return slot < 0 ? -1 : slot - FIRST_SLOT;
    }

    static void press(Minecraft mc, int index) {
        if (isHolding()) {
            return;
        }
        ItemStack stack = stack(mc.player, index);
        if (!CombatMode.isQuickItem(stack) || mc.player.getCooldowns().isOnCooldown(stack.getItem())) {
            return;                                               // a barra já mostra o lugar vazio e a recarga
        }
        queued = index;
        queuedFor = QUEUE_TICKS;
    }

    /** Todo tick, antes das teclas do jogo, também com uma tela aberta. */
    static void tick(Minecraft mc) {
        LocalPlayer player = mc.player;
        if (player == null) {
            reset();
            return;
        }
        if (isHolding()) {
            if (!player.isUsingItem()) {
                giveBack(player);                                 // acabou (ou o servidor não deixou)
            } else if (mc.screen != null || !CombatMode.isLocalActive() || --left <= 0) {
                cancel(mc);
            }
            return;
        }
        if (queued < 0) {
            return;
        }
        if (mc.screen != null || !CombatMode.isLocalActive() || --queuedFor < 0) {
            queued = -1;
        } else if (ClientMelee.canQuickUse() && !ClientSkillState.isCasting()) {
            int index = queued;
            queued = -1;
            start(mc, player, index);
        }
    }

    private static void start(Minecraft mc, LocalPlayer player, int index) {
        ItemStack stack = stack(player, index);
        if (!CombatMode.isQuickItem(stack)) {
            return;                                               // saiu da casa enquanto o toque esperava
        }
        if (player.isUsingItem()) {
            mc.gameMode.releaseUsingItem(player);                 // o escudo desce para beber
        }
        Inventory inventory = player.getInventory();
        before = Places.managed(player) ? Places.HAND : inventory.selected;
        slot = FIRST_SLOT + index;
        left = stack.getUseDuration(player) + GRACE_TICKS;
        inventory.selected = slot;
        mc.gameMode.useItem(player, InteractionHand.MAIN_HAND);
        if (!player.isUsingItem()) {
            giveBack(player);                                     // sem fome, por exemplo
        }
    }

    /** Desiste: solta o item sem gastar e devolve a arma já neste tick, antes do que vier depois (a esquiva, a skill). */
    public static void cancel(Minecraft mc) {
        queued = -1;
        if (!isHolding() || mc.player == null) {
            return;
        }
        LocalPlayer player = mc.player;
        int used = slot;
        slot = -1;                                                // daqui para a frente o jogo pode soltar o item
        if (player.isUsingItem() && mc.gameMode != null) {
            mc.gameMode.releaseUsingItem(player);
        }
        slot = used;
        giveBack(player);
    }

    /** A ferramenta que está colhendo sai da mão e a arma volta, já neste tick: vem aí um golpe, uma skill ou uma esquiva. */
    public static void takeWeapon(LocalPlayer player) {
        if (holdsTool(player)) {
            player.getInventory().selected = Places.HAND;
            player.connection.send(new ServerboundSetCarriedItemPacket(Places.HAND));
        }
    }

    /** A mão está com uma ferramenta do cinto, que foi a ela sozinha. */
    public static boolean holdsTool(LocalPlayer player) {
        return !isHolding() && player.getInventory().selected != Places.HAND && Places.managed(player);
    }

    private static void giveBack(LocalPlayer player) {
        Inventory inventory = player.getInventory();
        if (inventory.selected == slot && before != slot) {
            inventory.selected = before;
            // o jogo só avisaria no próximo tick, e a skill que cancelou precisa da arma na mão agora
            player.connection.send(new ServerboundSetCarriedItemPacket(before));
        }
        slot = -1;
    }

    public static void reset() {
        queued = -1;
        slot = -1;
    }
}
