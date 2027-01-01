package com.oldstories.block;

import com.oldstories.registry.ModWorkshop;

import net.minecraft.core.BlockPos;
import net.minecraft.core.HolderLookup;
import net.minecraft.core.NonNullList;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.protocol.Packet;
import net.minecraft.network.protocol.game.ClientGamePacketListener;
import net.minecraft.network.protocol.game.ClientboundBlockEntityDataPacket;
import net.minecraft.world.ContainerHelper;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.BlockState;

/**
 * O que está na manta da bancada de montagem (docs/OFICIOS_FERRARIA.md 8.6): a lâmina e as partes da receita (no
 * piloto, guarda e cabo), um item em cada casa. Salvo no mundo e mandado ao cliente, que desenha.
 */
public class AssemblyBenchBlockEntity extends BlockEntity {
    public static final int BLADE = 0;
    public static final int SLOTS = 3;

    private final NonNullList<ItemStack> items = NonNullList.withSize(SLOTS, ItemStack.EMPTY);

    /** Quando algo foi pousado pela última vez: o mesmo clique segurado não pega de volta. */
    private long placed = Long.MIN_VALUE / 2;

    public AssemblyBenchBlockEntity(BlockPos pos, BlockState state) {
        super(ModWorkshop.BENCH.get(), pos, state);
    }

    public ItemStack get(int slot) {
        return items.get(slot);
    }

    public void set(int slot, ItemStack stack) {
        items.set(slot, stack);
        setChanged();
        if (level != null) {
            level.sendBlockUpdated(worldPosition, getBlockState(), getBlockState(), Block.UPDATE_CLIENTS);
        }
    }

    public void markPlaced() {
        placed = level == null ? placed : level.getGameTime();
    }

    /** O botão ainda está apertado desde que pousou: enquanto seguir assim, a mão vazia não tira nada. */
    public boolean stillPlacing() {
        if (level == null || level.getGameTime() - placed > 8) {
            return false;
        }
        markPlaced();
        return true;
    }

    public NonNullList<ItemStack> items() {
        return items;
    }

    @Override
    protected void saveAdditional(CompoundTag tag, HolderLookup.Provider registries) {
        super.saveAdditional(tag, registries);
        ContainerHelper.saveAllItems(tag, items, true, registries);   // grava as casas vazias: o cliente precisa saber
    }

    @Override
    protected void loadAdditional(CompoundTag tag, HolderLookup.Provider registries) {
        super.loadAdditional(tag, registries);
        for (int i = 0; i < SLOTS; i++) {
            items.set(i, ItemStack.EMPTY);
        }
        ContainerHelper.loadAllItems(tag, items, registries);
    }

    @Override
    public CompoundTag getUpdateTag(HolderLookup.Provider registries) {
        return saveWithoutMetadata(registries);
    }

    @Override
    public Packet<ClientGamePacketListener> getUpdatePacket() {
        return ClientboundBlockEntityDataPacket.create(this);
    }
}
