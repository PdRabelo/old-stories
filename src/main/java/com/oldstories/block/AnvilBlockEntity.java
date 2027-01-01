package com.oldstories.block;

import java.util.UUID;

import javax.annotation.Nullable;

import com.oldstories.registry.ModAnvils;

import net.minecraft.core.BlockPos;
import net.minecraft.core.HolderLookup;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.protocol.Packet;
import net.minecraft.network.protocol.game.ClientGamePacketListener;
import net.minecraft.network.protocol.game.ClientboundBlockEntityDataPacket;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.BlockState;

/**
 * A peça que está na mesa de uma {@link AnvilBlock}. Salva no mundo e vai para o cliente, que a desenha. Arma pronta, posta ali para refinar
 * ({@code Tempering}), tem dono e o lugar do inventário de onde saiu: ela sempre volta para ele. Peça da oficina não tem dono.
 */
public class AnvilBlockEntity extends BlockEntity {
    private static final String PIECE = "piece", OWNER = "owner", FROM = "from";

    private ItemStack piece = ItemStack.EMPTY;
    @Nullable
    private UUID owner;
    private int from = -1;

    public AnvilBlockEntity(BlockPos pos, BlockState state) {
        super(ModAnvils.BLOCK_ENTITY.get(), pos, state);
    }

    public ItemStack piece() {
        return piece;
    }

    /** De quem é a arma que está ali, ou null se é peça da oficina. */
    @Nullable
    public UUID owner() {
        return owner;
    }

    /** O lugar do inventário do dono de onde ela saiu. */
    public int from() {
        return from;
    }

    /** Uma arma pronta, com dono. */
    public void lay(ItemStack stack, UUID owner, int from) {
        this.owner = owner;
        this.from = from;
        rework(stack);
    }

    public void setPiece(ItemStack stack) {
        this.owner = null;
        this.from = -1;
        rework(stack);
    }

    /** A mesma peça, mudada: continua do mesmo dono. */
    public void rework(ItemStack stack) {
        this.piece = stack;
        setChanged();
        if (level != null) {
            level.sendBlockUpdated(worldPosition, getBlockState(), getBlockState(), Block.UPDATE_CLIENTS);
        }
    }

    /**
     * O campo é gravado mesmo vazio: o cliente ignora um pacote de dados sem nada, e a peça tirada continuaria
     * desenhada.
     */
    @Override
    protected void saveAdditional(CompoundTag tag, HolderLookup.Provider registries) {
        super.saveAdditional(tag, registries);
        tag.put(PIECE, piece.saveOptional(registries));
        if (owner != null) {
            tag.putUUID(OWNER, owner);
            tag.putInt(FROM, from);
        }
    }

    @Override
    protected void loadAdditional(CompoundTag tag, HolderLookup.Provider registries) {
        super.loadAdditional(tag, registries);
        piece = ItemStack.parseOptional(registries, tag.getCompound(PIECE));
        owner = tag.hasUUID(OWNER) ? tag.getUUID(OWNER) : null;
        from = owner == null ? -1 : tag.getInt(FROM);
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
