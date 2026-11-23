package com.oldstories.network;

import com.oldstories.OldStories;

import io.netty.handler.codec.DecoderException;
import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;
import net.minecraft.resources.ResourceLocation;

/** Cliente → servidor: comprar (ou vender) a oferta N, na quantidade Q. O servidor confere tudo. */
public record ShopTransactionPayload(boolean buy, int index, int quantity) implements CustomPacketPayload {

    public static final Type<ShopTransactionPayload> TYPE =
            new Type<>(ResourceLocation.fromNamespaceAndPath(OldStories.MODID, "shop_transaction"));
    public static final StreamCodec<FriendlyByteBuf, ShopTransactionPayload> STREAM_CODEC =
            StreamCodec.ofMember(ShopTransactionPayload::write, ShopTransactionPayload::read);

    private void write(FriendlyByteBuf buf) {
        buf.writeBoolean(buy);
        buf.writeVarInt(index);
        buf.writeVarInt(quantity);
    }

    private static ShopTransactionPayload read(FriendlyByteBuf buf) {
        boolean buy = buf.readBoolean();
        int index = buf.readVarInt();
        int quantity = buf.readVarInt();
        if (index < 0 || index > 63 || quantity < 1 || quantity > 64) {
            throw new DecoderException("Transação de loja inválida");
        }
        return new ShopTransactionPayload(buy, index, quantity);
    }

    @Override
    public Type<? extends CustomPacketPayload> type() {
        return TYPE;
    }
}
