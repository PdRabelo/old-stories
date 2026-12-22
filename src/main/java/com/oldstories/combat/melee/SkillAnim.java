package com.oldstories.combat.melee;

import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;

import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.resources.ResourceLocation;

/**
 * Uma animação do jogador tocada por uma skill ({@code assets/<ns>/player_animations/}, forja {@code melee}).
 *
 * @param id       o nome da animação
 * @param length   a duração em ticks (em laço: o fim do laço)
 * @param loopFrom o tick para onde o laço volta, ou -1 (toca uma vez)
 */
public record SkillAnim(ResourceLocation id, int length, int loopFrom) {
    public static final Codec<SkillAnim> CODEC = RecordCodecBuilder.create(i -> i.group(
            ResourceLocation.CODEC.fieldOf("id").forGetter(SkillAnim::id),
            Codec.intRange(1, 1200).fieldOf("length").forGetter(SkillAnim::length),
            Codec.intRange(-1, 1200).optionalFieldOf("loop_from", -1).forGetter(SkillAnim::loopFrom)
    ).apply(i, SkillAnim::new));

    public boolean loops() {
        return loopFrom >= 0 && loopFrom < length;
    }

    /** O tempo dentro da animação, {@code elapsed} ticks depois do começo. */
    public float at(float elapsed) {
        if (elapsed < length) {
            return Math.max(0F, elapsed);
        }
        return loops() ? loopFrom + (elapsed - loopFrom) % (length - loopFrom) : length;
    }

    public void write(FriendlyByteBuf buf) {
        buf.writeResourceLocation(id);
        buf.writeVarInt(length);
        buf.writeVarInt(loopFrom + 1);
    }

    public static SkillAnim read(FriendlyByteBuf buf) {
        return new SkillAnim(buf.readResourceLocation(), buf.readVarInt(), buf.readVarInt() - 1);
    }
}
