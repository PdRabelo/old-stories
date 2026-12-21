package com.oldstories.network;

import javax.annotation.Nullable;

import com.oldstories.OldStories;
import com.oldstories.combat.melee.MeleeMachine;

import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;
import net.minecraft.resources.ResourceLocation;

/**
 * Servidor → quem vê o jogador: o golpe dele começou (família, índice na sequência ou {@code -1} = pesado, e os ticks
 * já com a velocidade de ataque), a carga apareceu, ou parou tudo (docs/COMBATE_CORPO_A_CORPO.md 10). O próprio
 * jogador não recebe: a máquina dele, no cliente, já sabe.
 */
public record MeleeAnimPayload(int entity, int state, ResourceLocation family, int index, int windup, int active,
                               int recover) implements CustomPacketPayload {

    public static final int STOP = 0;
    public static final int CHARGE = 1;
    public static final int SWING = 2;

    private static final ResourceLocation NONE = ResourceLocation.fromNamespaceAndPath(OldStories.MODID, "none");

    public static MeleeAnimPayload swing(int entity, MeleeMachine.Swing swing) {
        return new MeleeAnimPayload(entity, SWING, swing.familyId(), swing.index(), swing.windup(), swing.active(),
                swing.recover());
    }

    public static MeleeAnimPayload charge(int entity, @Nullable ResourceLocation family) {
        return new MeleeAnimPayload(entity, CHARGE, family == null ? NONE : family, -1, 0, 0, 0);
    }

    public static MeleeAnimPayload stop(int entity) {
        return new MeleeAnimPayload(entity, STOP, NONE, 0, 0, 0, 0);
    }

    public static final Type<MeleeAnimPayload> TYPE =
            new Type<>(ResourceLocation.fromNamespaceAndPath(OldStories.MODID, "melee_anim"));
    public static final StreamCodec<FriendlyByteBuf, MeleeAnimPayload> STREAM_CODEC =
            StreamCodec.ofMember(MeleeAnimPayload::write, MeleeAnimPayload::read);

    private void write(FriendlyByteBuf buf) {
        buf.writeVarInt(entity);
        buf.writeByte(state);
        buf.writeResourceLocation(family);
        buf.writeVarInt(index);
        buf.writeVarInt(windup);
        buf.writeVarInt(active);
        buf.writeVarInt(recover);
    }

    private static MeleeAnimPayload read(FriendlyByteBuf buf) {
        return new MeleeAnimPayload(buf.readVarInt(), buf.readByte(), buf.readResourceLocation(), buf.readVarInt(),
                buf.readVarInt(), buf.readVarInt(), buf.readVarInt());
    }

    @Override
    public Type<? extends CustomPacketPayload> type() {
        return TYPE;
    }
}
