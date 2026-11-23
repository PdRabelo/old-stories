package com.oldstories.shop;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.UUID;

import com.oldstories.OldStories;
import com.oldstories.data.DataDefinitions;
import com.oldstories.entity.NpcEntity;
import com.oldstories.network.OpenShopPayload;
import com.oldstories.player.PlayerStatsManager;

import net.minecraft.ChatFormatting;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.neoforged.neoforge.network.PacketDistributor;

/**
 * Compras e vendas no servidor.
 *
 * Segurança: ao abrir a loja, o servidor guarda qual loja e qual NPC o jogador está usando.
 * O cliente só manda "comprar a oferta N, quantidade Q"; preço, item e moedas são sempre
 * conferidos aqui, e o jogador precisa continuar perto do NPC.
 */
public final class ShopManager {
    private ShopManager() {}

    public static final DataDefinitions<Shop> SHOPS = new DataDefinitions<>("oldstories/shop", Shop.CODEC, "loja");

    /** Distância máxima até o NPC para continuar negociando. */
    private static final double MAX_DISTANCE = 8.0;
    /** Sem NPC (aberta por comando de GM). */
    public static final int NO_NPC = -1;

    private record Session(ResourceLocation shopId, int npcEntityId) {}

    private static final Map<UUID, Session> SESSIONS = new HashMap<>();

    // --- Abrir ---

    /** Abre a loja para o jogador. {@code npc} pode ser null (comando de GM). */
    public static void open(ServerPlayer player, ResourceLocation shopId, NpcEntity npc) {
        Shop shop = SHOPS.get(shopId);
        if (shop == null) {
            OldStories.LOGGER.warn("Loja {} não existe", shopId);
            return;
        }
        int npcEntityId = npc != null ? npc.getId() : NO_NPC;
        SESSIONS.put(player.getUUID(), new Session(shopId, npcEntityId));

        List<OpenShopPayload.Offer> buy = new ArrayList<>();
        for (Shop.BuyOffer offer : shop.buy()) {
            buy.add(new OpenShopPayload.Offer(offer.item().copy(), offer.price()));
        }
        List<OpenShopPayload.Offer> sell = new ArrayList<>();
        for (Shop.SellOffer offer : shop.sell()) {
            sell.add(new OpenShopPayload.Offer(new ItemStack(offer.item()), offer.price()));
        }
        PacketDistributor.sendToPlayer(player, new OpenShopPayload(npcEntityId, shop.name(), buy, sell));
    }

    // --- Comprar e vender ---

    public static void transact(ServerPlayer player, boolean buying, int index, int quantity) {
        Session session = SESSIONS.get(player.getUUID());
        if (session == null || quantity <= 0) {
            return;
        }
        Shop shop = SHOPS.get(session.shopId());
        if (shop == null || !isStillAtShop(player, session)) {
            SESSIONS.remove(player.getUUID());
            return;
        }
        if (buying) {
            if (index >= 0 && index < shop.buy().size()) {
                buy(player, shop.buy().get(index), quantity);
            }
        } else if (index >= 0 && index < shop.sell().size()) {
            sell(player, shop.sell().get(index), quantity);
        }
    }

    private static boolean isStillAtShop(ServerPlayer player, Session session) {
        if (session.npcEntityId() == NO_NPC) {
            return true;
        }
        return player.level().getEntity(session.npcEntityId()) instanceof NpcEntity npc && npc.isAlive()
                && player.distanceToSqr(npc) <= MAX_DISTANCE * MAX_DISTANCE;
    }

    private static void buy(ServerPlayer player, Shop.BuyOffer offer, int quantity) {
        long total = (long) offer.price() * quantity;
        if (!PlayerStatsManager.spendCoins(player, total)) {
            fail(player, Component.translatable("message.oldstories.shop.no_coins"));
            return;
        }
        ItemStack item = offer.item();
        int remaining = item.getCount() * quantity;
        while (remaining > 0) {
            int amount = Math.min(remaining, item.getMaxStackSize());
            ItemStack stack = item.copyWithCount(amount);
            if (!player.getInventory().add(stack) && !stack.isEmpty()) {
                player.drop(stack, false);
            }
            remaining -= amount;
        }
        success(player, Component.translatable("message.oldstories.shop.bought",
                item.getCount() * quantity, item.getHoverName(), total));
    }

    private static void sell(ServerPlayer player, Shop.SellOffer offer, int quantity) {
        Inventory inventory = player.getInventory();
        if (countInMainInventory(inventory, offer.item()) < quantity) {
            fail(player, Component.translatable("message.oldstories.shop.no_items"));
            return;
        }
        removeFromMainInventory(inventory, offer.item(), quantity);
        long total = (long) offer.price() * quantity;
        PlayerStatsManager.addCoins(player, (int) Math.min(Integer.MAX_VALUE, total));
        success(player, Component.translatable("message.oldstories.shop.sold",
                quantity, new ItemStack(offer.item()).getHoverName(), total));
    }

    /** Conta só o inventário principal (não a armadura vestida nem a mão secundária). */
    public static int countInMainInventory(Inventory inventory, Item item) {
        int count = 0;
        for (ItemStack stack : inventory.items) {
            if (stack.is(item)) {
                count += stack.getCount();
            }
        }
        return count;
    }

    private static void removeFromMainInventory(Inventory inventory, Item item, int quantity) {
        int remaining = quantity;
        for (ItemStack stack : inventory.items) {
            if (remaining <= 0) {
                break;
            }
            if (stack.is(item)) {
                int taken = Math.min(remaining, stack.getCount());
                stack.shrink(taken);
                remaining -= taken;
            }
        }
        inventory.setChanged();
    }

    private static void success(ServerPlayer player, Component message) {
        player.displayClientMessage(message.copy().withStyle(ChatFormatting.GOLD), true);
        player.level().playSound(null, player.blockPosition(), SoundEvents.VILLAGER_YES, SoundSource.NEUTRAL,
                0.6F, 1.2F);
    }

    private static void fail(ServerPlayer player, Component message) {
        player.displayClientMessage(message.copy().withStyle(ChatFormatting.RED), true);
        player.level().playSound(null, player.blockPosition(), SoundEvents.VILLAGER_NO, SoundSource.NEUTRAL,
                0.6F, 1.0F);
    }

    // --- Limpeza ---

    public static void forget(ServerPlayer player) {
        SESSIONS.remove(player.getUUID());
    }

    public static void clear() {
        SESSIONS.clear();
    }
}
