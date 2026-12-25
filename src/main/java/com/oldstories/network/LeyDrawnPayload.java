package com.oldstories.network;

import java.util.ArrayList;
import java.util.List;

import com.oldstories.OldStories;
import com.oldstories.spell.LeyTrace;

import io.netty.handler.codec.DecoderException;
import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.phys.Vec3;

/**
 * Quem conjura → servidor: o risco {@code id} que a câmera fez e os mobs que ele cruzou. O servidor confere tudo
 * ({@code spell.LeyLine}).
 */
public record LeyDrawnPayload(int id, List<Vec3> points, List<LeyTrace.Cross> crossed) implements CustomPacketPayload {
    /** Igual ao teto de pontos de um efeito: a linha vai inteira para todos. */
    public static final int MAX_POINTS = FxPlayPayload.MAX_SOURCES;
    public static final int MAX_CROSSED = 32;

    public static final Type<LeyDrawnPayload> TYPE =
            new Type<>(ResourceLocation.fromNamespaceAndPath(OldStories.MODID, "ley_drawn"));
    public static final StreamCodec<FriendlyByteBuf, LeyDrawnPayload> STREAM_CODEC =
            StreamCodec.ofMember(LeyDrawnPayload::write, LeyDrawnPayload::read);

    private void write(FriendlyByteBuf buf) {
        buf.writeVarInt(id);
        buf.writeVarInt(points.size());
        points.forEach(buf::writeVec3);
        buf.writeVarInt(crossed.size());
        for (LeyTrace.Cross c : crossed) {
            buf.writeVarInt(c.mob());
            buf.writeFloat(c.at());
            buf.writeVec3(c.spot());
        }
    }

    private static LeyDrawnPayload read(FriendlyByteBuf buf) {
        int id = buf.readVarInt();
        int n = count(buf.readVarInt(), MAX_POINTS);
        List<Vec3> points = new ArrayList<>(n);
        for (int i = 0; i < n; i++) {
            points.add(buf.readVec3());
        }
        int m = count(buf.readVarInt(), MAX_CROSSED);
        List<LeyTrace.Cross> crossed = new ArrayList<>(m);
        for (int i = 0; i < m; i++) {
            crossed.add(new LeyTrace.Cross(buf.readVarInt(), buf.readFloat(), buf.readVec3()));
        }
        return new LeyDrawnPayload(id, points, crossed);
    }

    private static int count(int n, int max) {
        if (n < 0 || n > max) {
            throw new DecoderException("risco com " + n + " itens (máximo " + max + ")");
        }
        return n;
    }

    @Override
    public Type<? extends CustomPacketPayload> type() {
        return TYPE;
    }
}
