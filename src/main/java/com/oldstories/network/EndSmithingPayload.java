package com.oldstories.network;

import com.oldstories.OldStories;

import io.netty.buffer.ByteBuf;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;
import net.minecraft.resources.ResourceLocation;

/** Servidor → cliente: o mini-jogo da ferraria acabou (solta a câmera e a HUD). */
public final class EndSmithingPayload implements CustomPacketPayload {
    public static final EndSmithingPayload INSTANCE = new EndSmithingPayload();

    public static final Type<EndSmithingPayload> TYPE =
            new Type<>(ResourceLocation.fromNamespaceAndPath(OldStories.MODID, "end_smithing"));
    public static final StreamCodec<ByteBuf, EndSmithingPayload> STREAM_CODEC = StreamCodec.unit(INSTANCE);

    private EndSmithingPayload() {}

    @Override
    public Type<? extends CustomPacketPayload> type() {
        return TYPE;
    }
}
