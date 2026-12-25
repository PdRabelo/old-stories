package com.oldstories.network;

import java.util.Optional;

import com.oldstories.OldStories;
import com.oldstories.combat.melee.SkillAnim;

import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;
import net.minecraft.resources.ResourceLocation;

/**
 * Servidor → o jogador que corre: pare já (a prensa na parede, ou o mob grande demais para levar). Só o servidor sabe disso.
 *
 * @param freeze ticks travado a mais depois do golpe
 * @param anim   a animação no lugar da do golpe
 */
public record DashStopPayload(int freeze, Optional<SkillAnim> anim) implements CustomPacketPayload {
    public static final Type<DashStopPayload> TYPE =
            new Type<>(ResourceLocation.fromNamespaceAndPath(OldStories.MODID, "dash_stop"));
    public static final StreamCodec<FriendlyByteBuf, DashStopPayload> STREAM_CODEC =
            StreamCodec.ofMember(DashStopPayload::write, DashStopPayload::read);

    private void write(FriendlyByteBuf buf) {
        buf.writeVarInt(freeze);
        buf.writeBoolean(anim.isPresent());
        anim.ifPresent(a -> a.write(buf));
    }

    private static DashStopPayload read(FriendlyByteBuf buf) {
        return new DashStopPayload(buf.readVarInt(), buf.readBoolean() ? Optional.of(SkillAnim.read(buf)) : Optional.empty());
    }

    @Override
    public Type<? extends CustomPacketPayload> type() {
        return TYPE;
    }
}
