package com.oldstories.network;

import java.util.List;
import java.util.Optional;

import com.oldstories.OldStories;
import com.oldstories.combat.melee.BoneFx;

import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;
import net.minecraft.resources.ResourceLocation;

/**
 * Servidor → quem vê o jogador, e ele também: um golpe carregado começou ({@code combat.melee.WindupSpec}). O cliente
 * anima, toca o brilho e o rastro da arma nos ticks da animação e, no próprio jogador, dá o passo e prende o corpo.
 * Cortado no meio, vem {@link SkillAnimPayload#stop}.
 *
 * @param windup   ticks até o impacto, de verdade
 * @param authored ticks até o impacto na animação
 * @param recover  ticks do impacto até o fim
 * @param again    o tick do segundo impacto, depois do primeiro (0 = não há)
 * @param asHeavy  o golpe é o pesado da arma (o rastro segue os acertos dele)
 * @param stepAt   o tick em que o passo sai (-1 = dois ticks antes do impacto)
 * @param rootAt   de que tick em diante o corpo fica preso até o fim do {@code freeze}, sem esquiva até o impacto (o
 *                 Arremesso, com o mob nas mãos); -1 = só no impacto
 * @param prepFx   nos ossos do corpo, quando o preparo começa; {@code swingFx}, junto com o rastro da arma
 * @param range    até onde vai o rastro da arma (0 = sem rastro: o gesto do {@code combat.melee.GestureServer})
 */
public record WindupPayload(int entity, ResourceLocation anim, int windup, int authored, int freeze, int recover,
                            float step, Optional<ResourceLocation> glintFx, int glintAt, int again, boolean asHeavy,
                            float range, float angle, int stepAt, int rootAt, List<BoneFx> prepFx,
                            List<BoneFx> swingFx) implements CustomPacketPayload {

    public WindupPayload(int entity, ResourceLocation anim, int windup, int authored, int freeze, int recover, float step,
                         Optional<ResourceLocation> glintFx, int glintAt, int again, boolean asHeavy, float range,
                         float angle, int stepAt, int rootAt) {
        this(entity, anim, windup, authored, freeze, recover, step, glintFx, glintAt, again, asHeavy, range, angle, stepAt,
                rootAt, List.of(), List.of());
    }

    public WindupPayload(int entity, ResourceLocation anim, int windup, int authored, int freeze, int recover, float step,
                         Optional<ResourceLocation> glintFx, int glintAt, int again, boolean asHeavy, float range,
                         float angle) {
        this(entity, anim, windup, authored, freeze, recover, step, glintFx, glintAt, again, asHeavy, range, angle, -1, -1);
    }

    public static final Type<WindupPayload> TYPE =
            new Type<>(ResourceLocation.fromNamespaceAndPath(OldStories.MODID, "windup"));
    public static final StreamCodec<FriendlyByteBuf, WindupPayload> STREAM_CODEC =
            StreamCodec.ofMember(WindupPayload::write, WindupPayload::read);

    private void write(FriendlyByteBuf buf) {
        buf.writeVarInt(entity);
        buf.writeResourceLocation(anim);
        buf.writeVarInt(windup);
        buf.writeVarInt(authored);
        buf.writeVarInt(freeze);
        buf.writeVarInt(recover);
        buf.writeFloat(step);
        buf.writeBoolean(glintFx.isPresent());
        glintFx.ifPresent(buf::writeResourceLocation);
        buf.writeVarInt(glintAt);
        buf.writeVarInt(again);
        buf.writeBoolean(asHeavy);
        buf.writeFloat(range);
        buf.writeFloat(angle);
        buf.writeVarInt(stepAt + 1);
        buf.writeVarInt(rootAt + 1);
        BoneFx.writeList(buf, prepFx);
        BoneFx.writeList(buf, swingFx);
    }

    private static WindupPayload read(FriendlyByteBuf buf) {
        return new WindupPayload(buf.readVarInt(), buf.readResourceLocation(), buf.readVarInt(), buf.readVarInt(),
                buf.readVarInt(), buf.readVarInt(), buf.readFloat(),
                buf.readBoolean() ? Optional.of(buf.readResourceLocation()) : Optional.empty(), buf.readVarInt(),
                buf.readVarInt(), buf.readBoolean(), buf.readFloat(), buf.readFloat(), buf.readVarInt() - 1,
                buf.readVarInt() - 1, BoneFx.readList(buf), BoneFx.readList(buf));
    }

    @Override
    public Type<? extends CustomPacketPayload> type() {
        return TYPE;
    }
}
