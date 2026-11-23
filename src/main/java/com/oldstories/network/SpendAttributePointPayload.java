package com.oldstories.network;

import com.oldstories.OldStories;
import com.oldstories.player.RpgAttribute;

import io.netty.handler.codec.DecoderException;
import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;
import net.minecraft.resources.ResourceLocation;

/** Cliente → servidor: "quero gastar um ponto neste atributo". O servidor decide se pode. */
public record SpendAttributePointPayload(RpgAttribute attribute) implements CustomPacketPayload {

    public static final Type<SpendAttributePointPayload> TYPE =
            new Type<>(ResourceLocation.fromNamespaceAndPath(OldStories.MODID, "spend_attribute_point"));
    public static final StreamCodec<FriendlyByteBuf, SpendAttributePointPayload> STREAM_CODEC =
            StreamCodec.ofMember(SpendAttributePointPayload::write, SpendAttributePointPayload::read);

    private void write(FriendlyByteBuf buf) {
        buf.writeVarInt(attribute.ordinal());
    }

    private static SpendAttributePointPayload read(FriendlyByteBuf buf) {
        RpgAttribute attribute = RpgAttribute.byOrdinal(buf.readVarInt());
        if (attribute == null) {
            throw new DecoderException("Atributo inválido");
        }
        return new SpendAttributePointPayload(attribute);
    }

    @Override
    public Type<? extends CustomPacketPayload> type() {
        return TYPE;
    }
}
