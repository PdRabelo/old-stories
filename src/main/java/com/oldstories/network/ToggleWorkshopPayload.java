package com.oldstories.network;

import com.oldstories.OldStories;

import io.netty.buffer.ByteBuf;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;
import net.minecraft.resources.ResourceLocation;

/** Cliente → servidor: a tecla do modo oficina (sai, ou entra na oficina mais perto). */
public final class ToggleWorkshopPayload implements CustomPacketPayload {
    public static final ToggleWorkshopPayload INSTANCE = new ToggleWorkshopPayload();

    public static final Type<ToggleWorkshopPayload> TYPE =
            new Type<>(ResourceLocation.fromNamespaceAndPath(OldStories.MODID, "toggle_workshop"));
    public static final StreamCodec<ByteBuf, ToggleWorkshopPayload> STREAM_CODEC = StreamCodec.unit(INSTANCE);

    private ToggleWorkshopPayload() {}

    @Override
    public Type<? extends CustomPacketPayload> type() {
        return TYPE;
    }
}
