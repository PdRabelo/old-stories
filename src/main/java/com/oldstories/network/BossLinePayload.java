package com.oldstories.network;

import com.oldstories.OldStories;

import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;
import net.minecraft.resources.ResourceLocation;

/**
 * Servidor → cliente: a entidade {@code entity} diz a fala {@code key} (chave de lang) por {@code ticks}. {@code shade}: a
 * voz da entidade (violeta, trêmula). {@code wordTicks}: o ritmo, em ticks por palavra. {@code bone}: osso do modelo de
 * onde a fala sai ("" = acima da cabeça). {@code cut}: interrompe a fala anterior. Chave vazia: cala.
 */
public record BossLinePayload(int entity, String key, boolean shade, int ticks, float wordTicks, String bone, boolean cut)
        implements CustomPacketPayload {

    public static final Type<BossLinePayload> TYPE =
            new Type<>(ResourceLocation.fromNamespaceAndPath(OldStories.MODID, "boss_line"));
    public static final StreamCodec<FriendlyByteBuf, BossLinePayload> STREAM_CODEC =
            StreamCodec.ofMember(BossLinePayload::write, BossLinePayload::read);

    public static BossLinePayload hush(int entity) {
        return new BossLinePayload(entity, "", false, 0, 1F, "", true);
    }

    private void write(FriendlyByteBuf buf) {
        buf.writeVarInt(entity);
        buf.writeUtf(key);
        buf.writeBoolean(shade);
        buf.writeVarInt(ticks);
        buf.writeFloat(wordTicks);
        buf.writeUtf(bone);
        buf.writeBoolean(cut);
    }

    private static BossLinePayload read(FriendlyByteBuf buf) {
        return new BossLinePayload(buf.readVarInt(), buf.readUtf(), buf.readBoolean(), buf.readVarInt(), buf.readFloat(),
                buf.readUtf(), buf.readBoolean());
    }

    @Override
    public Type<? extends CustomPacketPayload> type() {
        return TYPE;
    }
}
