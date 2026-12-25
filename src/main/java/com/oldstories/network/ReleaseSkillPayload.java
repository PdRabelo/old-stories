package com.oldstories.network;

import com.oldstories.OldStories;
import com.oldstories.player.ClassDefinition;

import io.netty.handler.codec.DecoderException;
import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;
import net.minecraft.resources.ResourceLocation;

/** Cliente → servidor: "soltei a tecla do slot N" (só faz algo na skill que se segura, {@code spell.CastCharge}). */
public record ReleaseSkillPayload(int slot) implements CustomPacketPayload {

    public static final Type<ReleaseSkillPayload> TYPE =
            new Type<>(ResourceLocation.fromNamespaceAndPath(OldStories.MODID, "release_skill"));
    public static final StreamCodec<FriendlyByteBuf, ReleaseSkillPayload> STREAM_CODEC =
            StreamCodec.ofMember(ReleaseSkillPayload::write, ReleaseSkillPayload::read);

    private void write(FriendlyByteBuf buf) {
        buf.writeVarInt(slot);
    }

    private static ReleaseSkillPayload read(FriendlyByteBuf buf) {
        int slot = buf.readVarInt();
        if (slot < 0 || slot >= ClassDefinition.SKILL_BAR_SIZE) {
            throw new DecoderException("Slot de skill inválido");
        }
        return new ReleaseSkillPayload(slot);
    }

    @Override
    public Type<? extends CustomPacketPayload> type() {
        return TYPE;
    }
}
