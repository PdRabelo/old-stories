package com.oldstories.network;

import com.oldstories.OldStories;

import io.netty.buffer.ByteBuf;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;
import net.minecraft.resources.ResourceLocation;

/** Cliente → servidor: soltou o botão no mergulho (8.4). O servidor conta o tempo pelo relógio dele. */
public final class QuenchReleasePayload implements CustomPacketPayload {
    public static final QuenchReleasePayload INSTANCE = new QuenchReleasePayload();

    public static final Type<QuenchReleasePayload> TYPE =
            new Type<>(ResourceLocation.fromNamespaceAndPath(OldStories.MODID, "quench_release"));
    public static final StreamCodec<ByteBuf, QuenchReleasePayload> STREAM_CODEC = StreamCodec.unit(INSTANCE);

    private QuenchReleasePayload() {}

    @Override
    public Type<? extends CustomPacketPayload> type() {
        return TYPE;
    }
}
