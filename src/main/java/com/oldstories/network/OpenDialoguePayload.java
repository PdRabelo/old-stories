package com.oldstories.network;

import java.util.ArrayList;
import java.util.List;
import java.util.Optional;

import com.oldstories.OldStories;
import com.oldstories.npc.NpcDefinition;

import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;
import net.minecraft.resources.ResourceLocation;

/** Servidor → cliente: mostrar esta fala do NPC com estas opções, e como a mostrar (gesto, plano e enquadramento). */
public record OpenDialoguePayload(int npcEntityId, String npcName, String npcTitle, String text, List<String> options, String gesture,
                                  String shot, NpcDefinition.CameraHint camera)
        implements CustomPacketPayload {

    private static final int MAX_OPTIONS = 9;

    public static final Type<OpenDialoguePayload> TYPE =
            new Type<>(ResourceLocation.fromNamespaceAndPath(OldStories.MODID, "open_dialogue"));
    public static final StreamCodec<FriendlyByteBuf, OpenDialoguePayload> STREAM_CODEC =
            StreamCodec.ofMember(OpenDialoguePayload::write, OpenDialoguePayload::read);

    private void write(FriendlyByteBuf buf) {
        buf.writeVarInt(npcEntityId);
        buf.writeUtf(npcName);
        buf.writeUtf(npcTitle);
        buf.writeUtf(text);
        int count = Math.min(options.size(), MAX_OPTIONS);
        buf.writeVarInt(count);
        for (int i = 0; i < count; i++) {
            buf.writeUtf(options.get(i));
        }
        buf.writeUtf(gesture);
        buf.writeUtf(shot);
        buf.writeOptional(camera.yaw(), (b, yaw) -> b.writeFloat(yaw));
        buf.writeFloat(camera.distance());
        buf.writeFloat(camera.height());
    }

    private static OpenDialoguePayload read(FriendlyByteBuf buf) {
        int npcEntityId = buf.readVarInt();
        String npcName = buf.readUtf();
        String npcTitle = buf.readUtf();
        String text = buf.readUtf();
        int count = Math.min(buf.readVarInt(), MAX_OPTIONS);
        List<String> options = new ArrayList<>(count);
        for (int i = 0; i < count; i++) {
            options.add(buf.readUtf());
        }
        String gesture = buf.readUtf();
        String shot = buf.readUtf();
        Optional<Float> yaw = buf.readOptional(FriendlyByteBuf::readFloat);
        return new OpenDialoguePayload(npcEntityId, npcName, npcTitle, text, options, gesture, shot,
                new NpcDefinition.CameraHint(yaw, buf.readFloat(), buf.readFloat()));
    }

    @Override
    public Type<? extends CustomPacketPayload> type() {
        return TYPE;
    }
}
