package com.oldstories.network;

import java.util.List;

import com.oldstories.OldStories;
import com.oldstories.combat.melee.BoneFx;

import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;
import net.minecraft.resources.ResourceLocation;

/**
 * Servidor → quem vê o jogador, e ele também: os efeitos em laço presos ao corpo dele por {@code ticks} (as cargas do Revide,
 * um estado do Guerreiro). A lista troca a que havia com a mesma {@code key}; vazia, solta.
 */
public record HeldFxPayload(int entity, String key, int ticks, List<BoneFx> fx) implements CustomPacketPayload {
    public static final Type<HeldFxPayload> TYPE =
            new Type<>(ResourceLocation.fromNamespaceAndPath(OldStories.MODID, "held_fx"));
    public static final StreamCodec<FriendlyByteBuf, HeldFxPayload> STREAM_CODEC =
            StreamCodec.ofMember(HeldFxPayload::write, HeldFxPayload::read);

    private void write(FriendlyByteBuf buf) {
        buf.writeVarInt(entity);
        buf.writeUtf(key);
        buf.writeVarInt(ticks);
        BoneFx.writeList(buf, fx);
    }

    private static HeldFxPayload read(FriendlyByteBuf buf) {
        return new HeldFxPayload(buf.readVarInt(), buf.readUtf(), buf.readVarInt(), BoneFx.readList(buf));
    }

    @Override
    public Type<? extends CustomPacketPayload> type() {
        return TYPE;
    }
}
