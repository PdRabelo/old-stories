package com.oldstories.magic;

import java.util.ArrayList;
import java.util.Iterator;
import java.util.List;

import com.oldstories.entity.NpcEntity;

import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.BlockParticleOption;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.Display;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.decoration.ArmorStand;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;

/**
 * Lamaçal: área de lama no chão que deixa os mobs muito lentos.
 * O visual é uma camada fina de blocos de lama falsos (block displays) por cima do chão.
 * Não afeta jogadores nem NPCs.
 */
public final class MudPools {
    private MudPools() {}

    /** Lamaçais muito perto um do outro se juntam (o novo só renova o antigo). */
    private static final double MERGE_DISTANCE = 1.5;
    private static final int EFFECT_INTERVAL_TICKS = 5;
    private static final float LAYER_HEIGHT = 0.08F;
    private static final BlockParticleOption MUD_PARTICLE =
            new BlockParticleOption(ParticleTypes.BLOCK, Blocks.MUD.defaultBlockState());

    private static final class Pool {
        final ServerLevel level;
        final Vec3 center;
        final float radius;
        final int slownessAmplifier;
        long endTick;
        final List<Display.BlockDisplay> layer = new ArrayList<>();

        Pool(ServerLevel level, Vec3 center, float radius, int slownessAmplifier, long endTick) {
            this.level = level;
            this.center = center;
            this.radius = radius;
            this.slownessAmplifier = slownessAmplifier;
            this.endTick = endTick;
        }
    }

    private static final List<Pool> POOLS = new ArrayList<>();

    public static void create(ServerLevel level, Vec3 at) {
        MudCombo config = MudCombo.get();
        if (config == null) {
            return;
        }
        long now = level.getGameTime();
        for (Pool pool : POOLS) {
            if (pool.level == level && pool.center.distanceTo(at) < MERGE_DISTANCE) {
                pool.endTick = now + config.durationTicks();
                return;
            }
        }
        Pool pool = new Pool(level, at, config.radius(), config.slownessLevel() - 1, now + config.durationTicks());
        buildLayer(pool);
        POOLS.add(pool);
        level.playSound(null, at.x, at.y, at.z, SoundEvents.MUD_PLACE, SoundSource.PLAYERS, 1.2F, 0.7F);
        level.sendParticles(MUD_PARTICLE, at.x, at.y + 0.2, at.z, 30, config.radius() / 2, 0.1, config.radius() / 2, 0.1);
    }

    /** Uma placa fina de lama por cima de cada bloco de chão dentro do raio. */
    private static void buildLayer(Pool pool) {
        int r = (int) Math.ceil(pool.radius);
        BlockPos base = BlockPos.containing(pool.center);
        for (int dx = -r; dx <= r; dx++) {
            for (int dz = -r; dz <= r; dz++) {
                if (dx * dx + dz * dz > pool.radius * pool.radius) {
                    continue;
                }
                BlockPos ground = BlockDisplays.groundBelow(pool.level, base.offset(dx, 0, dz));
                if (ground == null) {
                    continue;
                }
                Display.BlockDisplay display = BlockDisplays.spawn(pool.level, Blocks.MUD.defaultBlockState(),
                        ground.getX(), ground.getY() + 1.001, ground.getZ(), 1F, LAYER_HEIGHT, 1F, 0);
                if (display != null) {
                    pool.layer.add(display);
                }
            }
        }
    }

    public static void tick(long gameTime) {
        Iterator<Pool> iterator = POOLS.iterator();
        while (iterator.hasNext()) {
            Pool pool = iterator.next();
            if (pool.level.getGameTime() >= pool.endTick) {
                remove(pool);
                iterator.remove();
                continue;
            }
            if (gameTime % EFFECT_INTERVAL_TICKS != 0) {
                continue;
            }
            AABB area = new AABB(pool.center, pool.center).inflate(pool.radius, 1.5, pool.radius);
            for (LivingEntity entity : pool.level.getEntitiesOfClass(LivingEntity.class, area,
                    e -> e.isAlive() && !(e instanceof Player) && !(e instanceof NpcEntity) && !(e instanceof ArmorStand)
                            && horizontalDistanceSqr(e.position(), pool.center) <= pool.radius * pool.radius)) {
                entity.addEffect(new MobEffectInstance(MobEffects.MOVEMENT_SLOWDOWN, EFFECT_INTERVAL_TICKS * 3,
                        pool.slownessAmplifier, false, false, true));
                pool.level.sendParticles(MUD_PARTICLE, entity.getX(), entity.getY() + 0.1, entity.getZ(), 3,
                        0.25, 0.05, 0.25, 0.05);
            }
            pool.level.sendParticles(MUD_PARTICLE, pool.center.x, pool.center.y + 0.1, pool.center.z, 4,
                    pool.radius / 2, 0.02, pool.radius / 2, 0.0);
        }
    }

    private static double horizontalDistanceSqr(Vec3 a, Vec3 b) {
        double dx = a.x - b.x;
        double dz = a.z - b.z;
        return dx * dx + dz * dz;
    }

    private static void remove(Pool pool) {
        pool.layer.forEach(Display.BlockDisplay::discard);
        pool.layer.clear();
    }

    /** Servidor parando: apaga tudo. */
    public static void clear() {
        POOLS.forEach(MudPools::remove);
        POOLS.clear();
    }
}
