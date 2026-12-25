package com.oldstories.network;

import java.util.Optional;

import com.oldstories.OldStories;
import com.oldstories.spell.LeyTrace;

import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;
import net.minecraft.resources.ResourceLocation;

/**
 * Servidor → quem conjura: a câmera passa a riscar (Linha de Ley). Sem {@code spec}: o risco {@code id} acabou (foi cortado, ou
 * a linha pronta já veio) e o desenho local some.
 *
 * @param ticks do começo da conjuração ao fim do risco
 * @param pen   efeito da ponta; {@code draw}: o do risco crescendo
 */
public record LeyLinePayload(int id, Optional<LeyTrace.Spec> spec, int ticks, Optional<ResourceLocation> pen,
                             Optional<ResourceLocation> draw) implements CustomPacketPayload {
    public static final Type<LeyLinePayload> TYPE =
            new Type<>(ResourceLocation.fromNamespaceAndPath(OldStories.MODID, "ley_line"));
    public static final StreamCodec<FriendlyByteBuf, LeyLinePayload> STREAM_CODEC =
            StreamCodec.ofMember(LeyLinePayload::write, LeyLinePayload::read);

    public static LeyLinePayload end(int id) {
        return new LeyLinePayload(id, Optional.empty(), 0, Optional.empty(), Optional.empty());
    }

    private void write(FriendlyByteBuf buf) {
        buf.writeVarInt(id);
        buf.writeBoolean(spec.isPresent());
        if (spec.isPresent()) {
            spec.get().write(buf);
            buf.writeVarInt(ticks);
            writeFx(buf, pen);
            writeFx(buf, draw);
        }
    }

    private static LeyLinePayload read(FriendlyByteBuf buf) {
        int id = buf.readVarInt();
        if (!buf.readBoolean()) {
            return end(id);
        }
        LeyTrace.Spec spec = LeyTrace.Spec.read(buf);
        int ticks = buf.readVarInt();
        Optional<ResourceLocation> pen = readFx(buf);
        return new LeyLinePayload(id, Optional.of(spec), ticks, pen, readFx(buf));
    }

    private static void writeFx(FriendlyByteBuf buf, Optional<ResourceLocation> fx) {
        buf.writeBoolean(fx.isPresent());
        fx.ifPresent(buf::writeResourceLocation);
    }

    private static Optional<ResourceLocation> readFx(FriendlyByteBuf buf) {
        return buf.readBoolean() ? Optional.of(buf.readResourceLocation()) : Optional.empty();
    }

    @Override
    public Type<? extends CustomPacketPayload> type() {
        return TYPE;
    }
}
