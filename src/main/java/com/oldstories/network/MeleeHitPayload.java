package com.oldstories.network;

import com.oldstories.OldStories;

import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;
import net.minecraft.resources.ResourceLocation;

/**
 * Servidor → cliente de quem bateu: o golpe acertou alguém neste tick (a pausa no impacto, só visual, e mais longa no
 * pesado; docs/COMBATE_CORPO_A_CORPO.md 10).
 */
public record MeleeHitPayload(boolean heavy) implements CustomPacketPayload {

    public static final Type<MeleeHitPayload> TYPE =
            new Type<>(ResourceLocation.fromNamespaceAndPath(OldStories.MODID, "melee_hit"));
    public static final StreamCodec<FriendlyByteBuf, MeleeHitPayload> STREAM_CODEC =
            StreamCodec.ofMember(MeleeHitPayload::write, MeleeHitPayload::read);

    private void write(FriendlyByteBuf buf) {
        buf.writeBoolean(heavy);
    }

    private static MeleeHitPayload read(FriendlyByteBuf buf) {
        return new MeleeHitPayload(buf.readBoolean());
    }

    @Override
    public Type<? extends CustomPacketPayload> type() {
        return TYPE;
    }
}
