package com.oldstories.network;

import java.util.ArrayList;
import java.util.List;

import com.oldstories.OldStories;

import io.netty.handler.codec.DecoderException;
import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;
import net.minecraft.resources.ResourceLocation;

/**
 * Cliente → servidor: fechar o carrinho. Cada linha é "comprar (ou vender) a oferta N, quantidade Q",
 * com N sendo a posição na lista que o servidor mandou. O servidor confere tudo e faz tudo ou nada.
 */
public record ShopCheckoutPayload(List<Line> lines) implements CustomPacketPayload {

    /** Maior quantidade por linha do carrinho (compras; nas vendas o limite é o próprio pacote). */
    public static final int MAX_QUANTITY = 999;
    /** Maior número de linhas no carrinho. */
    public static final int MAX_LINES = 64;

    public record Line(boolean buy, int index, int quantity) {}

    public static final Type<ShopCheckoutPayload> TYPE =
            new Type<>(ResourceLocation.fromNamespaceAndPath(OldStories.MODID, "shop_checkout"));
    public static final StreamCodec<FriendlyByteBuf, ShopCheckoutPayload> STREAM_CODEC =
            StreamCodec.ofMember(ShopCheckoutPayload::write, ShopCheckoutPayload::read);

    private void write(FriendlyByteBuf buf) {
        buf.writeVarInt(lines.size());
        for (Line line : lines) {
            buf.writeBoolean(line.buy());
            buf.writeVarInt(line.index());
            buf.writeVarInt(line.quantity());
        }
    }

    private static ShopCheckoutPayload read(FriendlyByteBuf buf) {
        int size = buf.readVarInt();
        if (size < 1 || size > MAX_LINES) {
            throw new DecoderException("Carrinho inválido");
        }
        List<Line> lines = new ArrayList<>(size);
        for (int i = 0; i < size; i++) {
            boolean buy = buf.readBoolean();
            int index = buf.readVarInt();
            int quantity = buf.readVarInt();
            if (index < 0 || index >= OpenShopPayload.MAX_OFFERS || quantity < 1 || quantity > MAX_QUANTITY) {
                throw new DecoderException("Linha de carrinho inválida");
            }
            lines.add(new Line(buy, index, quantity));
        }
        return new ShopCheckoutPayload(List.copyOf(lines));
    }

    @Override
    public Type<? extends CustomPacketPayload> type() {
        return TYPE;
    }
}
