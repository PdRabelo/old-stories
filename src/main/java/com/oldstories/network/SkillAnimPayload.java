package com.oldstories.network;

import java.util.Optional;

import com.oldstories.OldStories;
import com.oldstories.combat.melee.SkillAnim;

import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;
import net.minecraft.resources.ResourceLocation;

/**
 * Servidor → quem vê o jogador: ele começou uma animação de skill, ou parou (vazio). O próprio jogador não recebe: o
 * cliente dele já sabe.
 *
 * @param strikeAt o tick da animação em que o golpe bate, para o rastro
 * @param age      em que tick a animação já está (a queda do salto que chegou antes ou depois)
 * @param range    o alcance do rastro (0 = sem rastro de lâmina)
 */
public record SkillAnimPayload(int entity, Optional<SkillAnim> anim, int strikeAt, float range, float angle, int age)
        implements CustomPacketPayload {

    public SkillAnimPayload(int entity, Optional<SkillAnim> anim, int strikeAt, float range, float angle) {
        this(entity, anim, strikeAt, range, angle, 0);
    }

    public static SkillAnimPayload stop(int entity) {
        return new SkillAnimPayload(entity, Optional.empty(), 0, 0F, 0F);
    }

    public static final Type<SkillAnimPayload> TYPE =
            new Type<>(ResourceLocation.fromNamespaceAndPath(OldStories.MODID, "skill_anim"));
    public static final StreamCodec<FriendlyByteBuf, SkillAnimPayload> STREAM_CODEC =
            StreamCodec.ofMember(SkillAnimPayload::write, SkillAnimPayload::read);

    private void write(FriendlyByteBuf buf) {
        buf.writeVarInt(entity);
        buf.writeBoolean(anim.isPresent());
        anim.ifPresent(a -> a.write(buf));
        buf.writeVarInt(strikeAt);
        buf.writeFloat(range);
        buf.writeFloat(angle);
        buf.writeVarInt(age);
    }

    private static SkillAnimPayload read(FriendlyByteBuf buf) {
        int entity = buf.readVarInt();
        Optional<SkillAnim> anim = buf.readBoolean() ? Optional.of(SkillAnim.read(buf)) : Optional.empty();
        return new SkillAnimPayload(entity, anim, buf.readVarInt(), buf.readFloat(), buf.readFloat(), buf.readVarInt());
    }

    @Override
    public Type<? extends CustomPacketPayload> type() {
        return TYPE;
    }
}
