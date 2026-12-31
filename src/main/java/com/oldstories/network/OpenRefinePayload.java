package com.oldstories.network;

import com.oldstories.OldStories;

import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;
import net.minecraft.resources.ResourceLocation;

/** Servidor → cliente: abrir a bancada de refino do ferreiro {@code npcEntityId} (-1 por comando). O resto o cliente já tem. */
public record OpenRefinePayload(int npcEntityId) implements CustomPacketPayload {

    public static final Type<OpenRefinePayload> TYPE =
            new Type<>(ResourceLocation.fromNamespaceAndPath(OldStories.MODID, "open_refine"));
    public static final StreamCodec<FriendlyByteBuf, OpenRefinePayload> STREAM_CODEC =
            StreamCodec.ofMember((payload, buf) -> buf.writeInt(payload.npcEntityId), buf -> new OpenRefinePayload(buf.readInt()));

    @Override
    public Type<? extends CustomPacketPayload> type() {
        return TYPE;
    }
}
