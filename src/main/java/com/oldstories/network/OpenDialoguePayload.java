package com.oldstories.network;

import java.util.ArrayList;
import java.util.List;

import com.oldstories.OldStories;

import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;
import net.minecraft.resources.ResourceLocation;

/** Servidor → cliente: mostrar esta fala do NPC com estas opções. */
public record OpenDialoguePayload(int npcEntityId, String npcName, String text, List<String> options)
        implements CustomPacketPayload {

    private static final int MAX_OPTIONS = 9;

    public static final Type<OpenDialoguePayload> TYPE =
            new Type<>(ResourceLocation.fromNamespaceAndPath(OldStories.MODID, "open_dialogue"));
    public static final StreamCodec<FriendlyByteBuf, OpenDialoguePayload> STREAM_CODEC =
            StreamCodec.ofMember(OpenDialoguePayload::write, OpenDialoguePayload::read);

    private void write(FriendlyByteBuf buf) {
        buf.writeVarInt(npcEntityId);
        buf.writeUtf(npcName);
        buf.writeUtf(text);
        int count = Math.min(options.size(), MAX_OPTIONS);
        buf.writeVarInt(count);
        for (int i = 0; i < count; i++) {
            buf.writeUtf(options.get(i));
        }
    }

    private static OpenDialoguePayload read(FriendlyByteBuf buf) {
        int npcEntityId = buf.readVarInt();
        String npcName = buf.readUtf();
        String text = buf.readUtf();
        int count = Math.min(buf.readVarInt(), MAX_OPTIONS);
        List<String> options = new ArrayList<>(count);
        for (int i = 0; i < count; i++) {
            options.add(buf.readUtf());
        }
        return new OpenDialoguePayload(npcEntityId, npcName, text, options);
    }

    @Override
    public Type<? extends CustomPacketPayload> type() {
        return TYPE;
    }
}
