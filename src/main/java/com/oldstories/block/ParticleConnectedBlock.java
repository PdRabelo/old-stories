package com.oldstories.block;

import java.util.ArrayList;
import java.util.List;

import org.jetbrains.annotations.Nullable;

import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.oldstories.OldStories;

import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.ParticleType;
import net.minecraft.core.particles.SimpleParticleType;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.util.RandomSource;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.state.BlockState;

/**
 * Peça que emenda e solta partículas de vez em quando (o braseiro de forja: fumaça, chaminha, fagulha). Tudo vem
 * da lista {@code particles} do {@code oldstories_blocks.json}, escrita pela forja de blocos a partir do META da
 * peça: {@code type} (partícula simples), {@code chance} (por chamada do animateTick), {@code from}/{@code to}
 * (zona em px do bloco, 0 a 16, simétrica porque não gira com a peça) e {@code speed} (blocos por tick).
 */
public class ParticleConnectedBlock extends ConnectedBlock {

    /** Uma linha de {@code particles}. */
    public static final class Emitter {
        private final String typeId;
        private final float chance;
        private final double[] from;
        private final double[] to;
        private final double[] speed;
        @Nullable
        private SimpleParticleType type;
        private boolean resolved;

        private Emitter(JsonObject o) {
            typeId = o.get("type").getAsString();
            chance = o.get("chance").getAsFloat();
            from = triple(o.getAsJsonArray("from"));
            to = triple(o.getAsJsonArray("to"));
            speed = o.has("speed") ? triple(o.getAsJsonArray("speed")) : new double[3];
        }

        private static double[] triple(JsonArray a) {
            return new double[] {a.get(0).getAsDouble(), a.get(1).getAsDouble(), a.get(2).getAsDouble()};
        }

        @Nullable
        private SimpleParticleType type() {
            if (!resolved) {
                resolved = true;
                ResourceLocation id = ResourceLocation.tryParse(typeId);
                ParticleType<?> found = id == null ? null : BuiltInRegistries.PARTICLE_TYPE.get(id);
                if (found instanceof SimpleParticleType simple) {
                    type = simple;
                } else {
                    OldStories.LOGGER.warn("Peça com partículas: '{}' não é uma partícula simples", typeId);
                }
            }
            return type;
        }
    }

    public static List<Emitter> emitters(JsonArray list) {
        List<Emitter> out = new ArrayList<>();
        for (JsonElement e : list) {
            out.add(new Emitter(e.getAsJsonObject()));
        }
        return List.copyOf(out);
    }

    private final List<Emitter> emitters;

    public ParticleConnectedBlock(Properties properties, PieceShapes shapes, boolean collision, boolean seat,
                                  double seatHeight, List<Emitter> emitters) {
        super(properties, shapes, collision, seat, seatHeight);
        this.emitters = emitters;
    }

    @Override
    public void animateTick(BlockState state, Level level, BlockPos pos, RandomSource random) {
        emit(emitters, level, pos, random);
    }

    /** Uma chamada do animateTick de uma lista de emissores. */
    static void emit(List<Emitter> emitters, Level level, BlockPos pos, RandomSource random) {
        for (Emitter e : emitters) {
            if (random.nextFloat() >= e.chance) {
                continue;
            }
            SimpleParticleType particle = e.type();
            if (particle == null) {
                continue;
            }
            double[] at = new double[3];
            for (int i = 0; i < 3; i++) {
                at[i] = (e.from[i] + random.nextDouble() * (e.to[i] - e.from[i])) / 16.0;
            }
            level.addParticle(particle, pos.getX() + at[0], pos.getY() + at[1], pos.getZ() + at[2],
                    e.speed[0], e.speed[1], e.speed[2]);
        }
    }
}
