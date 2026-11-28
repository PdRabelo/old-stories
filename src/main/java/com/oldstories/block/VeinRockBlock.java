package com.oldstories.block;

import org.jetbrains.annotations.Nullable;

import com.oldstories.OldStories;

import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.particles.ParticleOptions;
import net.minecraft.core.particles.ParticleType;
import net.minecraft.core.particles.SimpleParticleType;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.util.RandomSource;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.StateDefinition;
import net.minecraft.world.level.block.state.properties.BooleanProperty;

/**
 * Rocha com veio (decorativa, FORJA_ITENS_V3 6.10): bloco cheio comum que o worldgen espalha pela área dos pontos
 * de coleta, às vezes onde não há nada (pista falsa). Não se colhe. Quando um ponto nasce perto, ele acende o veio
 * mais próximo ({@code lit=true}: textura mais clara, luz fraca e uma faísca de vez em quando); a coleta apaga.
 * Quem acende e apaga é o {@code HarvestWorld}.
 */
public class VeinRockBlock extends Block {
    public static final BooleanProperty LIT = BooleanProperty.create("lit");

    @Nullable
    private final String sparkleId;
    @Nullable
    private ParticleOptions sparkle;
    private boolean sparkleResolved;

    public VeinRockBlock(Properties properties, @Nullable String sparkle) {
        super(properties);
        this.sparkleId = sparkle;
        registerDefaultState(stateDefinition.any().setValue(LIT, false));
    }

    @Override
    protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> builder) {
        builder.add(LIT);
    }

    /** Faísca rara numa face exposta ao ar, só quando aceso. */
    @Override
    public void animateTick(BlockState state, Level level, BlockPos pos, RandomSource random) {
        if (!state.getValue(LIT) || random.nextInt(6) != 0) {
            return;
        }
        ParticleOptions particle = sparkle();
        if (particle == null) {
            return;
        }
        Direction d = Direction.getRandom(random);
        BlockPos out = pos.relative(d);
        if (level.getBlockState(out).isSolidRender(level, out)) {
            return;
        }
        double x = pos.getX() + 0.5 + d.getStepX() * 0.52 + (d.getStepX() == 0 ? random.nextDouble() - 0.5 : 0);
        double y = pos.getY() + 0.5 + d.getStepY() * 0.52 + (d.getStepY() == 0 ? random.nextDouble() - 0.5 : 0);
        double z = pos.getZ() + 0.5 + d.getStepZ() * 0.52 + (d.getStepZ() == 0 ? random.nextDouble() - 0.5 : 0);
        level.addParticle(particle, x, y, z, 0.0, 0.0, 0.0);
    }

    @Nullable
    private ParticleOptions sparkle() {
        if (!sparkleResolved) {
            sparkleResolved = true;
            if (sparkleId != null) {
                ResourceLocation id = ResourceLocation.tryParse(sparkleId);
                ParticleType<?> type = id == null ? null : BuiltInRegistries.PARTICLE_TYPE.get(id);
                if (type instanceof SimpleParticleType simple) {
                    sparkle = simple;
                } else {
                    OldStories.LOGGER.warn("Veio {}: sparkle '{}' não é uma partícula simples",
                            BuiltInRegistries.BLOCK.getKey(this), sparkleId);
                }
            }
        }
        return sparkle;
    }
}
