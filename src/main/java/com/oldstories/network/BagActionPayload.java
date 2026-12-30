package com.oldstories.network;

import com.oldstories.OldStories;

import io.netty.buffer.ByteBuf;
import net.minecraft.network.codec.ByteBufCodecs;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;
import net.minecraft.resources.ResourceLocation;

/**
 * Cliente → servidor: o que a mochila pede além de arrastar ({@code player.Places}).
 *
 * @param index lugar do inventário para {@link #EQUIP}, do baú para {@link #TAKE}; {@link #SORT} não usa
 */
public record BagActionPayload(int action, int index) implements CustomPacketPayload {
    /** Equipa, tira, põe no cinto ou usa o item do lugar. */
    public static final int EQUIP = 0;
    /** Junta e ordena a mochila. */
    public static final int SORT = 1;
    /** Pega o que está no lugar do baú aberto; {@link #ALL}, tudo. */
    public static final int TAKE = 2;
    public static final int ALL = -1;

    public static final Type<BagActionPayload> TYPE =
            new Type<>(ResourceLocation.fromNamespaceAndPath(OldStories.MODID, "bag_action"));

    public static final StreamCodec<ByteBuf, BagActionPayload> STREAM_CODEC = StreamCodec.composite(
            ByteBufCodecs.VAR_INT, BagActionPayload::action,
            ByteBufCodecs.VAR_INT, BagActionPayload::index,
            BagActionPayload::new);

    @Override
    public Type<? extends CustomPacketPayload> type() {
        return TYPE;
    }
}
