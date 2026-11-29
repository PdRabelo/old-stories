package com.oldstories.smithing;

import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import com.oldstories.registry.ModDataComponents;

import io.netty.buffer.ByteBuf;
import net.minecraft.network.codec.ByteBufCodecs;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.Level;

/**
 * A temperatura de uma peça de metal (componente {@code oldstories:temperature}, docs/OFICIOS_FERRARIA.md seção 7):
 * o valor (0 a 100, a mesma escala do calor do braseiro) lido no tick de jogo {@code time}, e a fração que ela perde
 * por segundo ({@code cool}, do metal). Ninguém roda tick na peça: a temperatura de agora sai da conta, no servidor
 * e no cliente, que tem tudo de que precisa no próprio item.
 *
 * <p>Uma peça que esfriou até {@link #COLD} perde o componente ({@link #settle}), para voltar a empilhar com as
 * outras.
 */
public record Temperature(float value, long time, float cool) {

    /** Abaixo disto a peça é fria de vez. */
    public static final float COLD = 1F;

    public static final Codec<Temperature> CODEC = RecordCodecBuilder.create(i -> i.group(
            Codec.FLOAT.fieldOf("value").forGetter(Temperature::value),
            Codec.LONG.fieldOf("time").forGetter(Temperature::time),
            Codec.FLOAT.fieldOf("cool").forGetter(Temperature::cool)
    ).apply(i, Temperature::new));

    public static final StreamCodec<ByteBuf, Temperature> STREAM_CODEC = StreamCodec.composite(
            ByteBufCodecs.FLOAT, Temperature::value,
            ByteBufCodecs.VAR_LONG, Temperature::time,
            ByteBufCodecs.FLOAT, Temperature::cool,
            Temperature::new);

    /** A temperatura no tick {@code now}. */
    public float at(long now) {
        float seconds = Math.max(0L, now - time) / 20F;
        return value * (float) Math.exp(-cool * seconds);
    }

    /** A temperatura de agora do item (0 se ele não tem o componente). */
    public static float of(ItemStack stack, Level level) {
        Temperature t = stack.get(ModDataComponents.TEMPERATURE.get());
        return t == null || level == null ? 0F : t.at(level.getGameTime());
    }

    /** Grava a temperatura {@code value} agora, com o esfriamento do metal (tira o componente se for fria). */
    public static void set(ItemStack stack, Level level, float value, float cool) {
        if (value < COLD) {
            stack.remove(ModDataComponents.TEMPERATURE.get());
        } else {
            stack.set(ModDataComponents.TEMPERATURE.get(), new Temperature(Math.min(100F, value), level.getGameTime(),
                    cool));
        }
    }

    /** Tira o componente de uma peça que já esfriou. */
    public static void settle(ItemStack stack, Level level) {
        Temperature t = stack.get(ModDataComponents.TEMPERATURE.get());
        if (t != null && t.at(level.getGameTime()) < COLD) {
            stack.remove(ModDataComponents.TEMPERATURE.get());
        }
    }
}
