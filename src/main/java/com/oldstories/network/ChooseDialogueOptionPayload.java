package com.oldstories.network;

import com.oldstories.OldStories;

import io.netty.handler.codec.DecoderException;
import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;
import net.minecraft.resources.ResourceLocation;

/**
 * Cliente → servidor: escolhi a opção {@code choice} (posição na lista que o servidor mostrou).
 * -1 = saí da conversa. O servidor confere tudo.
 */
public record ChooseDialogueOptionPayload(int npcEntityId, int choice) implements CustomPacketPayload {

    public static final int LEAVE = -1;

    public static final Type<ChooseDialogueOptionPayload> TYPE =
            new Type<>(ResourceLocation.fromNamespaceAndPath(OldStories.MODID, "choose_dialogue_option"));
    public static final StreamCodec<FriendlyByteBuf, ChooseDialogueOptionPayload> STREAM_CODEC =
            StreamCodec.ofMember(ChooseDialogueOptionPayload::write, ChooseDialogueOptionPayload::read);

    private void write(FriendlyByteBuf buf) {
        buf.writeVarInt(npcEntityId);
        buf.writeVarInt(choice);
    }

    private static ChooseDialogueOptionPayload read(FriendlyByteBuf buf) {
        int npcEntityId = buf.readVarInt();
        int choice = buf.readVarInt();
        if (choice < LEAVE || choice > 64) {
            throw new DecoderException("Opção de diálogo inválida");
        }
        return new ChooseDialogueOptionPayload(npcEntityId, choice);
    }

    @Override
    public Type<? extends CustomPacketPayload> type() {
        return TYPE;
    }
}
