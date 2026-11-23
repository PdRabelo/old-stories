package com.oldstories.network;

import com.oldstories.OldStories;

import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;
import net.minecraft.resources.ResourceLocation;

/** Servidor → cliente: a conversa acabou (fim do diálogo, distância, morte...). */
public record CloseDialoguePayload() implements CustomPacketPayload {

    public static final CloseDialoguePayload INSTANCE = new CloseDialoguePayload();
    public static final Type<CloseDialoguePayload> TYPE =
            new Type<>(ResourceLocation.fromNamespaceAndPath(OldStories.MODID, "close_dialogue"));
    public static final StreamCodec<FriendlyByteBuf, CloseDialoguePayload> STREAM_CODEC = StreamCodec.unit(INSTANCE);

    @Override
    public Type<? extends CustomPacketPayload> type() {
        return TYPE;
    }
}
