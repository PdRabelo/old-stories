package com.oldstories.poster;

import java.util.ArrayList;
import java.util.Collections;
import java.util.List;
import java.util.Set;
import java.util.WeakHashMap;

import org.jetbrains.annotations.Nullable;

import com.oldstories.OldStories;
import com.oldstories.contract.ContractBoards;
import com.oldstories.quest.Quest;
import com.oldstories.quest.QuestManager;
import com.oldstories.registry.ModPosters;

import net.minecraft.core.BlockPos;
import net.minecraft.core.HolderLookup;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.nbt.Tag;
import net.minecraft.network.protocol.Packet;
import net.minecraft.network.protocol.game.ClientGamePacketListener;
import net.minecraft.network.protocol.game.ClientboundBlockEntityDataPacket;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.BlockState;

/**
 * O cartaz no mundo. No save fica só o id da quest ({@code quest}) ou, num quadro de contratos, o quadro e a vaga
 * ({@code board}, {@code slot}: o contrato muda a cada sorteio). O resumo que o cliente desenha é montado na hora
 * de sincronizar, então um {@code /reload} com a quest alterada atualiza o cartaz ({@link PosterEvents}).
 */
public class PosterBlockEntity extends BlockEntity {
    /** Cartazes carregados no servidor, para reenviar depois de um /reload. */
    private static final Set<PosterBlockEntity> LOADED = Collections.newSetFromMap(new WeakHashMap<>());

    @Nullable
    private ResourceLocation quest;
    /** Quadro de contratos e vaga (1..slots); com quadro, {@code quest} fica vazio. */
    @Nullable
    private ResourceLocation board;
    private int slot;
    /** Só no cliente: o que desenhar (null = cartaz em branco). */
    @Nullable
    private PosterSummary summary;
    /** Só no cliente: alguém arrancou o contrato desta vaga (fica o prego e o papel rasgado). */
    private boolean taken;

    public PosterBlockEntity(BlockPos pos, BlockState state) {
        super(ModPosters.BLOCK_ENTITY.get(), pos, state);
    }

    @Nullable
    public ResourceLocation quest() {
        return quest;
    }

    @Nullable
    public PosterSummary summary() {
        return summary;
    }

    @Nullable
    public ResourceLocation board() {
        return board;
    }

    public int slot() {
        return slot;
    }

    public boolean taken() {
        return taken;
    }

    /** No servidor: a quest que o cartaz mostra agora (a fixa, ou o contrato sorteado na vaga). */
    @Nullable
    public ResourceLocation currentQuest() {
        if (board == null) {
            return quest;
        }
        if (level == null || level.getServer() == null) {
            return null;
        }
        ContractBoards.Slot view = ContractBoards.slot(level.getServer(), board, slot);
        return view.taken() ? null : view.contract().orElse(null);
    }

    /** No servidor: liga o cartaz a uma quest (ou null para deixá-lo em branco). */
    public void setQuest(@Nullable ResourceLocation id) {
        quest = id;
        board = null;
        slot = 0;
        setChanged();
        resend();
    }

    /** No servidor: o cartaz vira a vaga {@code slot} do quadro de contratos {@code boardId}. */
    public void setSlot(ResourceLocation boardId, int slotIndex) {
        quest = null;
        board = boardId;
        slot = slotIndex;
        setChanged();
        resend();
    }

    private void resend() {
        if (level != null && !level.isClientSide()) {
            level.sendBlockUpdated(worldPosition, getBlockState(), getBlockState(), Block.UPDATE_CLIENTS);
        }
    }

    static void resendAll() {
        List<PosterBlockEntity> posters = new ArrayList<>(LOADED);
        posters.stream().filter(poster -> !poster.isRemoved()).forEach(PosterBlockEntity::resend);
    }

    /** Reenvia os cartazes de um quadro (troca de janela ou alguém levou um contrato). */
    public static void resendBoard(ResourceLocation boardId) {
        List<PosterBlockEntity> posters = new ArrayList<>(LOADED);
        posters.stream().filter(poster -> !poster.isRemoved() && boardId.equals(poster.board))
                .forEach(PosterBlockEntity::resend);
    }

    static void forgetAll() {
        LOADED.clear();
    }

    @Override
    public void onLoad() {
        super.onLoad();
        if (level != null && !level.isClientSide()) {
            LOADED.add(this);
        }
    }

    @Override
    public void setRemoved() {
        super.setRemoved();
        if (level != null && !level.isClientSide()) {
            LOADED.remove(this);
        }
    }

    @Override
    protected void saveAdditional(CompoundTag tag, HolderLookup.Provider registries) {
        super.saveAdditional(tag, registries);
        if (quest != null) {
            tag.putString("quest", quest.toString());
        }
        if (board != null) {
            tag.putString("board", board.toString());
            tag.putInt("slot", slot);
        }
    }

    /** Serve ao save (servidor) e ao pacote de sincronização (cliente, marcado com "sync"). */
    @Override
    protected void loadAdditional(CompoundTag tag, HolderLookup.Provider registries) {
        super.loadAdditional(tag, registries);
        quest = tag.contains("quest", Tag.TAG_STRING) ? ResourceLocation.tryParse(tag.getString("quest")) : null;
        board = tag.contains("board", Tag.TAG_STRING) ? ResourceLocation.tryParse(tag.getString("board")) : null;
        slot = tag.getInt("slot");
        if (tag.getBoolean("sync")) {
            taken = tag.getBoolean("taken");
            summary = tag.contains("summary", Tag.TAG_COMPOUND)
                    ? PosterSummary.load(tag.getCompound("summary"), registries) : null;
        }
    }

    @Override
    public CompoundTag getUpdateTag(HolderLookup.Provider registries) {
        CompoundTag tag = new CompoundTag();
        tag.putBoolean("sync", true);        // o jogo ignora um pacote vazio: sem isto, "ficou em branco" não chega
        if (quest != null) {
            tag.putString("quest", quest.toString());
            Quest definition = QuestManager.QUESTS.get(quest);
            if (definition != null && !definition.retired()) {
                tag.put("summary", PosterSummary.of(quest, definition).save(registries));
            } else {
                OldStories.LOGGER.warn("Cartaz em {}: a quest {} não existe ou foi aposentada", worldPosition, quest);
            }
        }
        if (board != null) {
            tag.putString("board", board.toString());
            tag.putInt("slot", slot);
            if (level != null && level.getServer() != null) {
                ContractBoards.Slot view = ContractBoards.slot(level.getServer(), board, slot);
                if (view.taken()) {
                    tag.putBoolean("taken", true);
                } else {
                    view.contract().ifPresent(id -> {
                        Quest definition = QuestManager.QUESTS.get(id);
                        if (definition != null) {
                            tag.put("summary", PosterSummary.of(id, definition).save(registries));
                        }
                    });
                }
            }
        }
        return tag;
    }

    @Override
    public Packet<ClientGamePacketListener> getUpdatePacket() {
        return ClientboundBlockEntityDataPacket.create(this);
    }
}
