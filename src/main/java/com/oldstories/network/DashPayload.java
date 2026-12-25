package com.oldstories.network;

import com.oldstories.OldStories;
import com.oldstories.combat.melee.DashSpec;
import com.oldstories.combat.melee.SkillAnim;

import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.phys.Vec3;

/**
 * Servidor → o jogador que corre: comece a corrida (evento {@code dash}). O movimento do jogador é do cliente, então o
 * plano vai inteiro; o cliente responde com {@link DashArrivePayload} quando para.
 */
public record DashPayload(int delay, float speed, float distance, String stop, float gap, float behind, float dirX,
                          float dirZ, SkillAnim runAnim, SkillAnim strikeAnim, int strikeDelay, int recover, String trail,
                          float range, float angle, boolean grounded) implements CustomPacketPayload {

    /** @param distance a distância já encurtada pela mira no chão */
    public static DashPayload of(DashSpec spec, float distance, Vec3 dir) {
        return new DashPayload(spec.delay(), spec.speed(), distance, spec.stop(), spec.gap(), spec.behind(),
                (float) dir.x, (float) dir.z, spec.runAnim(), spec.strikeAnim(), spec.strikeDelay(), spec.recover(),
                spec.trail(), spec.strike().shape().reach(), spec.strike().shape().angle(), spec.grounded());
    }

    public Vec3 dir() {
        return new Vec3(dirX, 0, dirZ);
    }

    public static final Type<DashPayload> TYPE =
            new Type<>(ResourceLocation.fromNamespaceAndPath(OldStories.MODID, "dash"));
    public static final StreamCodec<FriendlyByteBuf, DashPayload> STREAM_CODEC =
            StreamCodec.ofMember(DashPayload::write, DashPayload::read);

    private void write(FriendlyByteBuf buf) {
        buf.writeVarInt(delay);
        buf.writeFloat(speed);
        buf.writeFloat(distance);
        buf.writeUtf(stop);
        buf.writeFloat(gap);
        buf.writeFloat(behind);
        buf.writeFloat(dirX);
        buf.writeFloat(dirZ);
        runAnim.write(buf);
        strikeAnim.write(buf);
        buf.writeVarInt(strikeDelay);
        buf.writeVarInt(recover);
        buf.writeUtf(trail);
        buf.writeFloat(range);
        buf.writeFloat(angle);
        buf.writeBoolean(grounded);
    }

    private static DashPayload read(FriendlyByteBuf buf) {
        return new DashPayload(buf.readVarInt(), buf.readFloat(), buf.readFloat(), buf.readUtf(), buf.readFloat(),
                buf.readFloat(), buf.readFloat(), buf.readFloat(), SkillAnim.read(buf), SkillAnim.read(buf),
                buf.readVarInt(), buf.readVarInt(), buf.readUtf(), buf.readFloat(), buf.readFloat(),
                buf.readBoolean());
    }

    @Override
    public Type<? extends CustomPacketPayload> type() {
        return TYPE;
    }
}
