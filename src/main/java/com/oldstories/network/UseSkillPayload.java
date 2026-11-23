package com.oldstories.network;

import com.oldstories.OldStories;
import com.oldstories.player.ClassDefinition;

import io.netty.handler.codec.DecoderException;
import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;
import net.minecraft.resources.ResourceLocation;

/** Cliente → servidor: "quero usar a skill do slot N". O servidor valida tudo. */
public record UseSkillPayload(int slot) implements CustomPacketPayload {

    public static final Type<UseSkillPayload> TYPE =
            new Type<>(ResourceLocation.fromNamespaceAndPath(OldStories.MODID, "use_skill"));
    public static final StreamCodec<FriendlyByteBuf, UseSkillPayload> STREAM_CODEC =
            StreamCodec.ofMember(UseSkillPayload::write, UseSkillPayload::read);

    private void write(FriendlyByteBuf buf) {
        buf.writeVarInt(slot);
    }

    private static UseSkillPayload read(FriendlyByteBuf buf) {
        int slot = buf.readVarInt();
        if (slot < 0 || slot >= ClassDefinition.SKILL_BAR_SIZE) {
            throw new DecoderException("Slot de skill inválido");
        }
        return new UseSkillPayload(slot);
    }

    @Override
    public Type<? extends CustomPacketPayload> type() {
        return TYPE;
    }
}
