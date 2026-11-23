package com.oldstories.network;

import java.util.ArrayList;
import java.util.List;

import com.oldstories.OldStories;

import net.minecraft.network.RegistryFriendlyByteBuf;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.item.ItemStack;

/**
 * Servidor → cliente: abrir (ou atualizar, depois de um negócio) a loja.
 * - buy: o que a loja vende.
 * - sell: os itens do jogador que a loja compra, agrupados (cada um com o preço por unidade).
 * - wanted: itens que a loja compraria mas o jogador não tem (só para mostrar, em cinza).
 * Só para mostrar; na hora do negócio o servidor usa a própria cópia dessas listas.
 */
public record OpenShopPayload(int npcEntityId, String name, List<Offer> buy, List<Offer> sell, List<Offer> wanted)
        implements CustomPacketPayload {

    public static final int MAX_OFFERS = 64;

    /** Item (com quantidade) e preço. */
    public record Offer(ItemStack item, int price) {}

    public static final Type<OpenShopPayload> TYPE =
            new Type<>(ResourceLocation.fromNamespaceAndPath(OldStories.MODID, "open_shop"));
    public static final StreamCodec<RegistryFriendlyByteBuf, OpenShopPayload> STREAM_CODEC =
            StreamCodec.ofMember(OpenShopPayload::write, OpenShopPayload::read);

    private void write(RegistryFriendlyByteBuf buf) {
        buf.writeVarInt(npcEntityId);
        buf.writeUtf(name);
        writeOffers(buf, buy);
        writeOffers(buf, sell);
        writeOffers(buf, wanted);
    }

    private static OpenShopPayload read(RegistryFriendlyByteBuf buf) {
        return new OpenShopPayload(buf.readVarInt(), buf.readUtf(), readOffers(buf), readOffers(buf), readOffers(buf));
    }

    private static void writeOffers(RegistryFriendlyByteBuf buf, List<Offer> offers) {
        int count = Math.min(offers.size(), MAX_OFFERS);
        buf.writeVarInt(count);
        for (int i = 0; i < count; i++) {
            ItemStack.STREAM_CODEC.encode(buf, offers.get(i).item());
            buf.writeVarInt(offers.get(i).price());
        }
    }

    private static List<Offer> readOffers(RegistryFriendlyByteBuf buf) {
        int count = Math.min(buf.readVarInt(), MAX_OFFERS);
        List<Offer> offers = new ArrayList<>(count);
        for (int i = 0; i < count; i++) {
            ItemStack item = ItemStack.STREAM_CODEC.decode(buf);
            offers.add(new Offer(item, buf.readVarInt()));
        }
        return offers;
    }

    @Override
    public Type<? extends CustomPacketPayload> type() {
        return TYPE;
    }
}
