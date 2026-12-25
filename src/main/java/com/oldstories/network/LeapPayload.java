package com.oldstories.network;

import java.util.List;

import com.oldstories.OldStories;

import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.phys.Vec3;

/**
 * Servidor → quem vê o jogador, e ele também: um salto de skill começou ({@code combat.melee.LeapSpec}). Todos animam; o corpo
 * é do próprio jogador, que responde com {@link LeapLandPayload} ao cair. Cortado, vem {@link SkillAnimPayload#stop}.
 *
 * @param target  onde ele quer cair
 * @param height  por tick, a altura acima da reta; {@code path}, a fração do caminho; o último é o impacto
 * @param recover ticks do impacto até ficar livre
 */
public record LeapPayload(int entity, ResourceLocation anim, Vec3 target, int crouch, int freeze, int recover,
                          List<Float> height, List<Float> path) implements CustomPacketPayload {
    public static final Type<LeapPayload> TYPE =
            new Type<>(ResourceLocation.fromNamespaceAndPath(OldStories.MODID, "leap"));
    public static final StreamCodec<FriendlyByteBuf, LeapPayload> STREAM_CODEC =
            StreamCodec.ofMember(LeapPayload::write, LeapPayload::read);

    public int impact() {
        return height.size() - 1;
    }

    private void write(FriendlyByteBuf buf) {
        buf.writeVarInt(entity);
        buf.writeResourceLocation(anim);
        buf.writeVec3(target);
        buf.writeVarInt(crouch);
        buf.writeVarInt(freeze);
        buf.writeVarInt(recover);
        buf.writeCollection(height, FriendlyByteBuf::writeFloat);
        buf.writeCollection(path, FriendlyByteBuf::writeFloat);
    }

    private static LeapPayload read(FriendlyByteBuf buf) {
        return new LeapPayload(buf.readVarInt(), buf.readResourceLocation(), buf.readVec3(), buf.readVarInt(),
                buf.readVarInt(), buf.readVarInt(), buf.readList(FriendlyByteBuf::readFloat),
                buf.readList(FriendlyByteBuf::readFloat));
    }

    @Override
    public Type<? extends CustomPacketPayload> type() {
        return TYPE;
    }
}
