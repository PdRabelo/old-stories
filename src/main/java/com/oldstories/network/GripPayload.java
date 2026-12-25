package com.oldstories.network;

import java.util.List;
import java.util.Optional;

import com.oldstories.OldStories;

import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.phys.Vec3;

/**
 * Servidor → quem vê: um mob foi agarrado, voa ou foi solto (Arremesso, {@code combat.melee.HurlServer}). Na mão, o cliente
 * o põe no lugar pela mesma conta do servidor ({@code HurlPath}) e o deita; voando, o faz rodar.
 *
 * @param mode     {@link #RELEASE}, {@link #HOLD} ou {@link #FLY}
 * @param start    onde ele estava quando a mão fechou ({@code HurlPath.local})
 * @param hold     a tabela da pega ({@code HurlSpec.Body}); no voo, uma linha só, com a arfagem de saída
 * @param up       ticks da mão fechar ao alto; no voo, quanto ele dura
 * @param distance até onde ele pode ser jogado (o arco da mira)
 * @param aimFx    o arco da mira, só para quem segura
 */
public record GripPayload(int mob, int holder, int mode, Vec3 start, List<List<Float>> hold, int up, float distance,
                          Optional<ResourceLocation> aimFx) implements CustomPacketPayload {
    public static final int RELEASE = 0;
    public static final int HOLD = 1;
    public static final int FLY = 2;

    public static GripPayload hold(int mob, int holder, Vec3 start, List<List<Float>> hold, int up, float distance,
                                   Optional<ResourceLocation> aimFx) {
        return new GripPayload(mob, holder, HOLD, start, hold, up, distance, aimFx);
    }

    public static GripPayload fly(int mob, int holder, float pitch, int ticks) {
        return new GripPayload(mob, holder, FLY, Vec3.ZERO, List.of(List.of(0F, 0F, 0F, pitch)), ticks, 0F, Optional.empty());
    }

    public static GripPayload release(int mob) {
        return new GripPayload(mob, 0, RELEASE, Vec3.ZERO, List.of(), 0, 0F, Optional.empty());
    }

    public static final Type<GripPayload> TYPE =
            new Type<>(ResourceLocation.fromNamespaceAndPath(OldStories.MODID, "grip"));
    public static final StreamCodec<FriendlyByteBuf, GripPayload> STREAM_CODEC =
            StreamCodec.ofMember(GripPayload::write, GripPayload::read);

    private void write(FriendlyByteBuf buf) {
        buf.writeVarInt(mob);
        buf.writeVarInt(holder);
        buf.writeByte(mode);
        buf.writeVec3(start);
        buf.writeCollection(hold, (b, row) -> b.writeCollection(row, FriendlyByteBuf::writeFloat));
        buf.writeVarInt(up);
        buf.writeFloat(distance);
        buf.writeBoolean(aimFx.isPresent());
        aimFx.ifPresent(buf::writeResourceLocation);
    }

    private static GripPayload read(FriendlyByteBuf buf) {
        return new GripPayload(buf.readVarInt(), buf.readVarInt(), buf.readByte(), buf.readVec3(),
                buf.readList(b -> b.readList(FriendlyByteBuf::readFloat)), buf.readVarInt(),
                buf.readFloat(), buf.readBoolean() ? Optional.of(buf.readResourceLocation()) : Optional.empty());
    }

    @Override
    public Type<? extends CustomPacketPayload> type() {
        return TYPE;
    }
}
