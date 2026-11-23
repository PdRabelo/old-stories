package com.oldstories.shop;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.UUID;

import com.oldstories.OldStories;
import com.oldstories.data.DataDefinitions;
import com.oldstories.entity.NpcEntity;
import com.oldstories.network.OpenShopPayload;
import com.oldstories.network.ShopCheckoutPayload;
import com.oldstories.player.PlayerStats;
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
 * Compras e vendas no servidor, por carrinho.
 *
 * Segurança: ao abrir a loja, o servidor guarda qual loja, qual NPC e as listas que mandou
 * (o que vende e quais itens do jogador compra, com preço). O cliente só manda
 * "linha N, quantidade Q"; preço, item, moedas e itens são sempre conferidos aqui,
 * o jogador precisa continuar perto do NPC, e o carrinho é tudo ou nada.
 */
public final class ShopManager {
    private ShopManager() {}

    public static final DataDefinitions<Shop> SHOPS = new DataDefinitions<>("oldstories/shop", Shop.CODEC, "loja");

    /** Distância máxima até o NPC para continuar negociando. */
    private static final double MAX_DISTANCE = 8.0;
    /** Sem NPC (aberta por comando de GM). */
    public static final int NO_NPC = -1;

    /** Uma oferta: o item exato (com componentes) e o preço por unidade. */
    private record Offer(ItemStack item, int price) {}

    private record Session(ResourceLocation shopId, int npcEntityId, List<Offer> buy, List<Offer> sell) {}

    private static final Map<UUID, Session> SESSIONS = new HashMap<>();

    // --- Abrir ---

    /** Abre a loja para o jogador. {@code npc} pode ser null (comando de GM). */
    public static void open(ServerPlayer player, ResourceLocation shopId, NpcEntity npc) {
        send(player, shopId, npc != null ? npc.getId() : NO_NPC);
    }

    /** Monta as listas, guarda a sessão e manda para o cliente (abre ou atualiza a tela). */
    private static void send(ServerPlayer player, ResourceLocation shopId, int npcEntityId) {
        Shop shop = SHOPS.get(shopId);
        if (shop == null) {
            OldStories.LOGGER.warn("Loja {} não existe", shopId);
            return;
        }
        List<Offer> buy = new ArrayList<>();
        for (Shop.BuyOffer offer : shop.buy()) {
            buy.add(new Offer(offer.item().copy(), offer.price()));
        }
        List<Offer> sell = sellableItems(player.getInventory(), shop);
        List<Offer> wanted = wantedItems(shop, sell);

        trim(buy);
        trim(sell);
        trim(wanted);
        SESSIONS.put(player.getUUID(), new Session(shopId, npcEntityId, List.copyOf(buy), List.copyOf(sell)));
        PacketDistributor.sendToPlayer(player, new OpenShopPayload(npcEntityId, shop.name(),
                toPayload(buy), toPayload(sell), toPayload(wanted)));
    }

    /** Itens do inventário que a loja compra, agrupados (mesmo item e mesmos componentes). */
    private static List<Offer> sellableItems(Inventory inventory, Shop shop) {
        List<Offer> offers = new ArrayList<>();
        for (ItemStack stack : inventory.items) {
            if (stack.isEmpty() || offers.stream().anyMatch(o -> ItemStack.isSameItemSameComponents(o.item(), stack))) {
                continue;
            }
            int price = shop.sellPrice(stack);
            if (price > 0) {
                offers.add(new Offer(stack.copyWithCount(1), price));
            }
        }
        return offers;
    }

    /** Lojas com lista própria: itens da lista que o jogador não tem (para mostrar em cinza). */
    private static List<Offer> wantedItems(Shop shop, List<Offer> owned) {
        List<Offer> wanted = new ArrayList<>();
        if (shop.sell().isEmpty()) {
            return wanted;
        }
        Map<Item, Boolean> seen = new LinkedHashMap<>();
        for (Shop.SellEntry entry : shop.sell().get()) {
            if (seen.putIfAbsent(entry.item(), true) != null
                    || owned.stream().anyMatch(o -> o.item().is(entry.item()))) {
                continue;
            }
            ItemStack stack = new ItemStack(entry.item());
            int price = shop.sellPrice(stack);
            if (price > 0) {
                wanted.add(new Offer(stack, price));
            }
        }
        return wanted;
    }

    private static void trim(List<Offer> offers) {
        while (offers.size() > OpenShopPayload.MAX_OFFERS) {
            offers.removeLast();
        }
    }

    private static List<OpenShopPayload.Offer> toPayload(List<Offer> offers) {
        return offers.stream().map(o -> new OpenShopPayload.Offer(o.item().copy(), o.price())).toList();
    }

    // --- Fechar o carrinho ---

    public static void checkout(ServerPlayer player, List<ShopCheckoutPayload.Line> lines) {
        Session session = SESSIONS.get(player.getUUID());
        if (session == null) {
            return;
        }
        if (SHOPS.get(session.shopId()) == null || !isStillAtShop(player, session)) {
            SESSIONS.remove(player.getUUID());
            return;
        }

        // Junta linhas repetidas e confere os índices.
        Map<Integer, Integer> buying = new LinkedHashMap<>();
        Map<Integer, Integer> selling = new LinkedHashMap<>();
        for (ShopCheckoutPayload.Line line : lines) {
            List<Offer> list = line.buy() ? session.buy() : session.sell();
            if (line.index() >= list.size()) {
                return;
            }
            (line.buy() ? buying : selling).merge(line.index(), line.quantity(), Integer::sum);
        }

        Inventory inventory = player.getInventory();
        long gain = 0;
        for (Map.Entry<Integer, Integer> entry : selling.entrySet()) {
            Offer offer = session.sell().get(entry.getKey());
            if (ShopInventory.count(inventory, offer.item()) < entry.getValue()) {
                fail(player, Component.translatable("message.oldstories.shop.no_items"));
                send(player, session.shopId(), session.npcEntityId());
                return;
            }
            gain += (long) offer.price() * entry.getValue();
        }
        long cost = 0;
        for (Map.Entry<Integer, Integer> entry : buying.entrySet()) {
            cost += (long) session.buy().get(entry.getKey()).price() * entry.getValue();
        }
        PlayerStats stats = PlayerStatsManager.get(player);
        long finalCoins = stats.getCoins() + gain - cost;
        if (finalCoins < 0) {
            fail(player, Component.translatable("message.oldstories.shop.no_coins"));
            return;
        }

        // Tudo confere: aplica.
        for (Map.Entry<Integer, Integer> entry : selling.entrySet()) {
            ShopInventory.remove(inventory, session.sell().get(entry.getKey()).item(), entry.getValue());
        }
        stats.setCoins((int) Math.min(Integer.MAX_VALUE, finalCoins));
        PlayerStatsManager.sync(player);
        for (Map.Entry<Integer, Integer> entry : buying.entrySet()) {
            give(player, session.buy().get(entry.getKey()).item(), entry.getValue());
        }

        success(player, Component.translatable("message.oldstories.shop.done", gain, cost));
        // O inventário mudou: manda as listas de novo (a tela atualiza e esvazia o carrinho).
        send(player, session.shopId(), session.npcEntityId());
    }

    private static void give(ServerPlayer player, ItemStack item, int quantity) {
        int remaining = item.getCount() * quantity;
        while (remaining > 0) {
            int amount = Math.min(remaining, item.getMaxStackSize());
            ItemStack stack = item.copyWithCount(amount);
            if (!player.getInventory().add(stack) && !stack.isEmpty()) {
                player.drop(stack, false);
            }
            remaining -= amount;
        }
    }

    private static boolean isStillAtShop(ServerPlayer player, Session session) {
        if (session.npcEntityId() == NO_NPC) {
            return true;
        }
        return player.level().getEntity(session.npcEntityId()) instanceof NpcEntity npc && npc.isAlive()
                && player.distanceToSqr(npc) <= MAX_DISTANCE * MAX_DISTANCE;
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
