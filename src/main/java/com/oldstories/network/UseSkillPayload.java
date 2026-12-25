package com.oldstories.network;

import com.oldstories.OldStories;
import com.oldstories.player.ClassDefinition;

import io.netty.handler.codec.DecoderException;
import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;
import net.minecraft.resources.ResourceLocation;

/**
 * Cliente → servidor: "quero usar a skill do slot N". O servidor valida tudo. {@code forward} e {@code left} (-1, 0 ou 1): as
 * teclas de andar apertadas agora, só a direção (o Piscar vai para onde se anda).
 */
public record UseSkillPayload(int slot, int forward, int left) implements CustomPacketPayload {

    public static final Type<UseSkillPayload> TYPE =
            new Type<>(ResourceLocation.fromNamespaceAndPath(OldStories.MODID, "use_skill"));
    public static final StreamCodec<FriendlyByteBuf, UseSkillPayload> STREAM_CODEC =
            StreamCodec.ofMember(UseSkillPayload::write, UseSkillPayload::read);

    private void write(FriendlyByteBuf buf) {
        buf.writeVarInt(slot);
        buf.writeByte(forward);
        buf.writeByte(left);
    }

    private static UseSkillPayload read(FriendlyByteBuf buf) {
        int slot = buf.readVarInt();
        if (slot < 0 || slot >= ClassDefinition.SKILL_BAR_SIZE) {
            throw new DecoderException("Slot de skill inválido");
        }
        return new UseSkillPayload(slot, Integer.signum(buf.readByte()), Integer.signum(buf.readByte()));
    }

    @Override
    public Type<? extends CustomPacketPayload> type() {
        return TYPE;
    }
}
