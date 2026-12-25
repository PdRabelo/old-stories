package com.oldstories.combat.melee;

import java.util.Optional;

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
 * @param from     o tick da animação em que ela começa a tocar
 * @param sweep    o rastro da arma, quando não é o do ativo do golpe
 */
public record SkillAnim(ResourceLocation id, int length, int loopFrom, int from, Optional<Sweep> sweep) {
    /**
     * Um golpe que sobe ou desce além da altura do corpo (o arranque do Arrastão). Sem isto, o rastro é o de sempre.
     *
     * @param from o tick da animação em que o rastro começa; {@code to}, em que acaba
     * @param up   até quantos graus ele sobe (90 = a prumo; mais = passa por cima da cabeça); {@code down}, até quantos desce
     */
    public record Sweep(float from, float to, float up, float down) {
        static final Codec<Sweep> CODEC = RecordCodecBuilder.create(i -> i.group(
                Codec.floatRange(0F, 200F).fieldOf("from").forGetter(Sweep::from),
                Codec.floatRange(0F, 200F).fieldOf("to").forGetter(Sweep::to),
                Codec.floatRange(0F, 180F).optionalFieldOf("up", 40F).forGetter(Sweep::up),
                Codec.floatRange(0F, 90F).optionalFieldOf("down", 30F).forGetter(Sweep::down)
        ).apply(i, Sweep::new));
    }

    public SkillAnim(ResourceLocation id, int length, int loopFrom) {
        this(id, length, loopFrom, 0, Optional.empty());
    }

    public static final Codec<SkillAnim> CODEC = RecordCodecBuilder.create(i -> i.group(
            ResourceLocation.CODEC.fieldOf("id").forGetter(SkillAnim::id),
            Codec.intRange(1, 1200).fieldOf("length").forGetter(SkillAnim::length),
            Codec.intRange(-1, 1200).optionalFieldOf("loop_from", -1).forGetter(SkillAnim::loopFrom),
            Codec.intRange(0, 200).optionalFieldOf("from", 0).forGetter(SkillAnim::from),
            Sweep.CODEC.optionalFieldOf("sweep").forGetter(SkillAnim::sweep)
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
        buf.writeVarInt(from);
        buf.writeBoolean(sweep.isPresent());
        sweep.ifPresent(s -> {
            buf.writeFloat(s.from);
            buf.writeFloat(s.to);
            buf.writeFloat(s.up);
            buf.writeFloat(s.down);
        });
    }

    public static SkillAnim read(FriendlyByteBuf buf) {
        return new SkillAnim(buf.readResourceLocation(), buf.readVarInt(), buf.readVarInt() - 1, buf.readVarInt(),
                buf.readBoolean() ? Optional.of(new Sweep(buf.readFloat(), buf.readFloat(), buf.readFloat(), buf.readFloat()))
                        : Optional.empty());
    }
}
