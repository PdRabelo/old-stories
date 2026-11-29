package com.oldstories.block;

import com.oldstories.registry.ModWorkshop;
import com.oldstories.smithing.QuenchMedium;

import net.minecraft.core.BlockPos;
import net.minecraft.core.HolderLookup;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.AABB;

/**
 * O barril de têmpera (docs/OFICIOS_FERRARIA.md 8.4): quantas têmperas o enchimento ainda aguenta e o fogo do óleo.
 * O meio é o blockstate ({@code medium}). Posto cheio pela mesa, o barril começa com os usos do meio na primeira
 * têmpera. Acabaram os usos, volta a vazio.
 */
public class QuenchBarrelBlockEntity extends BlockEntity {
    private int uses = -1;                      // -1: ainda não contado (o barril posto cheio)
    private long fireUntil;
    private float fireDamage;

    public QuenchBarrelBlockEntity(BlockPos pos, BlockState state) {
        super(ModWorkshop.QUENCH_BARREL.get(), pos, state);
    }

    public QuenchBarrelBlock.Medium medium() {
        return getBlockState().getValue(QuenchBarrelBlock.MEDIUM);
    }

    /** Enche (ou troca) o meio, com os usos dele. */
    public void fill(QuenchBarrelBlock.Medium medium) {
        if (level == null) {
            return;
        }
        QuenchMedium data = QuenchMedium.of(medium);
        uses = data == null ? 0 : data.uses();
        level.setBlock(worldPosition, getBlockState().setValue(QuenchBarrelBlock.MEDIUM, medium), Block.UPDATE_ALL);
        setChanged();
    }

    /** Gasta uma têmpera; o último uso esvazia o barril. */
    public void use() {
        QuenchMedium data = QuenchMedium.of(medium());
        if (uses < 0) {
            uses = data == null ? 1 : data.uses();
        }
        uses--;
        if (uses <= 0) {
            fill(QuenchBarrelBlock.Medium.EMPTY);
        }
        setChanged();
    }

    public void ignite(int seconds, float damage) {
        if (level != null && seconds > 0) {
            fireUntil = level.getGameTime() + seconds * 20L;
            fireDamage = damage;
            setChanged();
        }
    }

    public boolean onFire() {
        return level != null && level.getGameTime() < fireUntil;
    }

    public static void serverTick(Level level, BlockPos pos, BlockState state, QuenchBarrelBlockEntity barrel) {
        if (!barrel.onFire()) {
            return;
        }
        ServerLevel server = (ServerLevel) level;
        double x = pos.getX() + 0.5, y = pos.getY() + 1.0, z = pos.getZ() + 0.5;
        if (level.getGameTime() % 2 == 0) {
            server.sendParticles(ParticleTypes.FLAME, x, y, z, 3, 0.18, 0.05, 0.18, 0.02);
            server.sendParticles(ParticleTypes.LARGE_SMOKE, x, y + 0.2, z, 1, 0.1, 0.05, 0.1, 0.01);
        }
        if (level.getGameTime() % 20 == 0) {
            for (Player player : level.getEntitiesOfClass(Player.class, new AABB(pos).inflate(1.0))) {
                player.hurt(player.damageSources().onFire(), barrel.fireDamage);
            }
        }
    }

    @Override
    protected void saveAdditional(CompoundTag tag, HolderLookup.Provider registries) {
        super.saveAdditional(tag, registries);
        tag.putInt("uses", uses);
    }

    @Override
    protected void loadAdditional(CompoundTag tag, HolderLookup.Provider registries) {
        super.loadAdditional(tag, registries);
        uses = tag.contains("uses") ? tag.getInt("uses") : -1;
    }
}
