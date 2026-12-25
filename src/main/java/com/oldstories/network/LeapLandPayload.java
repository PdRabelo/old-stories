package com.oldstories.network;

import com.oldstories.OldStories;

import io.netty.buffer.ByteBuf;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;
import net.minecraft.resources.ResourceLocation;

/** Cliente → servidor: o salto ({@link LeapPayload}) chegou ao chão. */
public record LeapLandPayload() implements CustomPacketPayload {
    public static final LeapLandPayload INSTANCE = new LeapLandPayload();
    public static final Type<LeapLandPayload> TYPE =
            new Type<>(ResourceLocation.fromNamespaceAndPath(OldStories.MODID, "leap_land"));
    public static final StreamCodec<ByteBuf, LeapLandPayload> STREAM_CODEC = StreamCodec.unit(INSTANCE);

    @Override
    public Type<? extends CustomPacketPayload> type() {
        return TYPE;
    }
}
