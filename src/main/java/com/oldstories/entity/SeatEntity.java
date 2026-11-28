package com.oldstories.entity;

import com.oldstories.block.ConnectedBlock;
import com.oldstories.block.ShapeBlock;
import com.oldstories.registry.ModEntities;

import net.minecraft.core.BlockPos;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.syncher.SynchedEntityData;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.Vec3;

/**
 * Assento invisível dos móveis (FORJA_ITENS_V3 5.7.3, "sentar"): criado no clique direito com a mão vazia num
 * {@link ConnectedBlock} ou {@link ShapeBlock} com {@code seat}, um por bloco; o jogador monta. Some quando ele desmonta ou quando o
 * bloco deixa de ser um assento. Não é salvo (registro com {@code noSave}): ao recarregar, ninguém está sentado.
 *
 * <p>Altura: o ponto de passageiro de uma entidade de 0,1 bloco fica no topo dela, então ela nasce em
 * {@code seat_height - 0,1}; o jogador desce 0,6 (o ponto de veículo do jogador) a partir dali, o quadril na
 * altura do assento. Verificar no jogo.
 */
public class SeatEntity extends Entity {
    public SeatEntity(EntityType<? extends SeatEntity> type, Level level) {
        super(type, level);
        this.noPhysics = true;
    }

    public static SeatEntity create(Level level, BlockPos pos, double seatHeight) {
        SeatEntity seat = new SeatEntity(ModEntities.SEAT.get(), level);
        seat.setPos(pos.getX() + 0.5, pos.getY() + seatHeight - 0.1, pos.getZ() + 0.5);
        return seat;
    }

    @Override
    protected void defineSynchedData(SynchedEntityData.Builder builder) {
    }

    @Override
    protected void readAdditionalSaveData(CompoundTag tag) {
    }

    @Override
    protected void addAdditionalSaveData(CompoundTag tag) {
    }

    @Override
    public void tick() {
        super.tick();
        if (level().isClientSide()) {
            return;
        }
        if (getPassengers().isEmpty() || !isSeatBlock(level().getBlockState(blockPosition()).getBlock())) {
            discard();
        }
    }

    private static boolean isSeatBlock(net.minecraft.world.level.block.Block block) {
        return block instanceof ConnectedBlock || block instanceof ShapeBlock;
    }

    /** Ao levantar, o jogador fica em cima do móvel (não dentro dele). */
    @Override
    public Vec3 getDismountLocationForPassenger(LivingEntity passenger) {
        return new Vec3(getX(), blockPosition().getY() + 1.0, getZ());
    }
}
