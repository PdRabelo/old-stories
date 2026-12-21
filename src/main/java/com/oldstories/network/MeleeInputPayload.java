package com.oldstories.network;

import com.oldstories.OldStories;

import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;
import net.minecraft.resources.ResourceLocation;

/**
 * Cliente → servidor: o botão de ataque desceu ({@code down}) ou subiu, com arma de corpo a corpo na mão
 * (docs/COMBATE_CORPO_A_CORPO.md 4.3). O servidor alimenta a mesma máquina de estados do cliente com isso.
 */
public record MeleeInputPayload(boolean down) implements CustomPacketPayload {

    public static final MeleeInputPayload PRESS = new MeleeInputPayload(true);
    public static final MeleeInputPayload RELEASE = new MeleeInputPayload(false);

    public static final Type<MeleeInputPayload> TYPE =
            new Type<>(ResourceLocation.fromNamespaceAndPath(OldStories.MODID, "melee_input"));
    public static final StreamCodec<FriendlyByteBuf, MeleeInputPayload> STREAM_CODEC =
            StreamCodec.ofMember(MeleeInputPayload::write, MeleeInputPayload::read);

    private void write(FriendlyByteBuf buf) {
        buf.writeBoolean(down);
    }

    private static MeleeInputPayload read(FriendlyByteBuf buf) {
        return buf.readBoolean() ? PRESS : RELEASE;
    }

    @Override
    public Type<? extends CustomPacketPayload> type() {
        return TYPE;
    }
}
