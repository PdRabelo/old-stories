package com.oldstories.block;

import java.util.ArrayList;
import java.util.List;
import java.util.Set;

import org.jetbrains.annotations.Nullable;

import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.oldstories.OldStories;
import com.oldstories.registry.ModAnimatedPieces;

import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.ParticleType;
import net.minecraft.core.particles.SimpleParticleType;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.sounds.SoundSource;
import net.minecraft.util.RandomSource;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.EntityBlock;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.entity.BlockEntityTicker;
import net.minecraft.world.level.block.entity.BlockEntityType;
import net.minecraft.world.level.block.state.BlockState;

/**
 * Peça solta que solta alguma coisa o tempo todo: a fumaça da chaminé, a bruma do pé da queda, o vaga-lume da lanterna. Ao contrário do
 * {@link ParticleConnectedBlock}, que depende do {@code animateTick} (só perto do jogador e de vez em quando), esta é contada a cada tick do
 * cliente, como a fogueira do jogo: a fumaça de uma casa aparece do outro lado do rio.
 *
 * <p>Cada linha de {@code particles}: {@code type} (partícula simples), {@code chance} (por tick), {@code from}/{@code to} (zona em px, girada
 * com a peça), {@code speed} (blocos por tick, girada também), {@code spread} (sorteio somado à velocidade), {@code far} (aparece longe) e
 * {@code looks} (só nestes desenhos). {@code sound}: {@code id}, {@code volume}, {@code pitch}, {@code every} (de quantos em quantos ticks).
 */
public class EmitterShapeBlock extends LookShapeBlock implements EntityBlock {

    private static final class Emitter {
        private final String typeId;
        private final float chance;
        private final double[] from;
        private final double[] to;
        private final double[] speed;
        private final double[] spread;
        private final boolean far;
        private final int looks;                     // um bit por desenho
        @Nullable
        private SimpleParticleType type;
        private boolean resolved;

        private Emitter(JsonObject o) {
            typeId = o.get("type").getAsString();
            chance = o.get("chance").getAsFloat();
            from = triple(o, "from");
            to = triple(o, "to");
            speed = triple(o, "speed");
            spread = triple(o, "spread");
            far = o.has("far") && o.get("far").getAsBoolean();
            int bits = 0;
            if (o.has("looks")) {
                for (JsonElement e : o.getAsJsonArray("looks")) bits |= 1 << e.getAsInt();
            }
            looks = bits == 0 ? -1 : bits;
        }

        private static double[] triple(JsonObject o, String key) {
            double[] out = new double[3];
            if (o.has(key)) {
                JsonArray a = o.getAsJsonArray(key);
                for (int i = 0; i < 3; i++) out[i] = a.get(i).getAsDouble();
            }
            return out;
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
                    OldStories.LOGGER.warn("Peça que solta partículas: '{}' não é uma partícula simples", typeId);
                }
            }
            return type;
        }
    }

    private final List<Emitter> emitters = new ArrayList<>();
    private final int looks;
    @Nullable
    private final ResourceLocation soundId;
    private final float volume;
    private final float pitch;
    private final int every;

    public EmitterShapeBlock(Properties properties, PieceShapes shapes, boolean collision, Set<PieceParts.Mount> faces, int looks,
            JsonObject definition) {
        super(properties, shapes, collision, faces, looks);
        this.looks = Math.max(1, looks);
        for (JsonElement e : definition.getAsJsonArray("particles")) emitters.add(new Emitter(e.getAsJsonObject()));
        JsonObject s = definition.has("sound_loop") ? definition.getAsJsonObject("sound_loop") : null;
        soundId = s == null ? null : ResourceLocation.parse(s.get("id").getAsString());
        volume = s == null || !s.has("volume") ? 0.4F : s.get("volume").getAsFloat();
        pitch = s == null || !s.has("pitch") ? 1F : s.get("pitch").getAsFloat();
        every = s == null || !s.has("every") ? 60 : Math.max(1, s.get("every").getAsInt());
    }

    @Override
    public BlockEntity newBlockEntity(BlockPos pos, BlockState state) {
        return new EmitterPieceBlockEntity(pos, state);
    }

    @Override
    @Nullable
    public <T extends BlockEntity> BlockEntityTicker<T> getTicker(Level level, BlockState state, BlockEntityType<T> type) {
        return level.isClientSide() && type == ModAnimatedPieces.EMITTER_ENTITY.get() ? (l, pos, s, be) -> emit(l, pos, s) : null;
    }

    private void emit(Level level, BlockPos pos, BlockState state) {
        RandomSource random = level.random;
        int bit = 1 << (state.getValue(LOOK) % looks);
        int steps = PieceShapes.stepsOf(state.getValue(FACING));
        for (Emitter e : emitters) {
            if ((e.looks & bit) == 0 || random.nextFloat() >= e.chance) continue;
            SimpleParticleType particle = e.type();
            if (particle == null) continue;
            double x = e.from[0] + random.nextDouble() * (e.to[0] - e.from[0]);
            double y = e.from[1] + random.nextDouble() * (e.to[1] - e.from[1]);
            double z = e.from[2] + random.nextDouble() * (e.to[2] - e.from[2]);
            double vx = e.speed[0] + (random.nextDouble() - 0.5) * 2 * e.spread[0];
            double vy = e.speed[1] + (random.nextDouble() - 0.5) * 2 * e.spread[1];
            double vz = e.speed[2] + (random.nextDouble() - 0.5) * 2 * e.spread[2];
            for (int i = 0; i < steps; i++) {                    // um quarto de volta: norte -> leste
                double nx = 16 - z;
                z = x;
                x = nx;
                double nvx = -vz;
                vz = vx;
                vx = nvx;
            }
            if (e.far) {
                level.addAlwaysVisibleParticle(particle, true, pos.getX() + x / 16, pos.getY() + y / 16, pos.getZ() + z / 16, vx, vy, vz);
            } else {
                level.addParticle(particle, pos.getX() + x / 16, pos.getY() + y / 16, pos.getZ() + z / 16, vx, vy, vz);
            }
        }
        if (soundId != null && Math.floorMod(level.getGameTime() + pos.asLong() * 31, (long) every) == 0) {
            SoundEvent event = BuiltInRegistries.SOUND_EVENT.get(soundId);
            if (event != null) {
                level.playLocalSound(pos, event, SoundSource.AMBIENT, volume, pitch * (0.9F + 0.2F * random.nextFloat()), false);
            }
        }
    }

    /** Sem dados: existe só para o jogo contar os ticks. */
    public static class EmitterPieceBlockEntity extends BlockEntity {
        public EmitterPieceBlockEntity(BlockPos pos, BlockState state) {
            super(ModAnimatedPieces.EMITTER_ENTITY.get(), pos, state);
        }
    }
}
