package com.oldstories.block;

import java.util.Locale;
import java.util.UUID;

import org.jetbrains.annotations.Nullable;

import com.oldstories.registry.ModDataComponents;
import com.oldstories.registry.ModWorkshop;
import com.oldstories.smithing.SmithMaterial;
import com.oldstories.smithing.Temperature;
import com.oldstories.smithing.WorkshopConfig;

import net.minecraft.core.BlockPos;
import net.minecraft.core.HolderLookup;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.protocol.Packet;
import net.minecraft.network.protocol.game.ClientGamePacketListener;
import net.minecraft.network.protocol.game.ClientboundBlockEntityDataPacket;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.BlockState;

/**
 * O lingote na lingoteira (docs/OFICIOS_FERRARIA.md 8.1): o metal, a pureza, quem despejou e a temperatura (a mesma
 * conta sem tick da peça, com o esfriamento do metal vezes {@code mold_cool_factor}). O estado {@code cast} segue a
 * temperatura: líquido, laranja, vermelho, frio.
 *
 * <p>Posta à mão ou pela mesa, a lingoteira fica no estado em que foi posta (decorativa) até receber metal.
 */
public class IngotMoldBlockEntity extends BlockEntity {
    @Nullable private ResourceLocation material;
    private int purity;
    @Nullable private Temperature temperature;
    @Nullable private UUID author;
    private String authorName = "";

    public IngotMoldBlockEntity(BlockPos pos, BlockState state) {
        super(ModWorkshop.INGOT_MOLD.get(), pos, state);
    }

    public boolean isEmpty() {
        return material == null;
    }

    public float temperature() {
        return temperature == null || level == null ? 0F : temperature.at(level.getGameTime());
    }

    public void cast(SmithMaterial metal, int purity, float heat, ServerPlayer by) {
        this.material = metal.id();
        this.purity = purity;
        this.temperature = new Temperature(heat, by.level().getGameTime(),
                metal.coolPerSecond() * WorkshopConfig.get().smithing().moldCoolFactor());
        this.author = by.getUUID();
        this.authorName = by.getGameProfile().getName();
        refreshState();
        changed();
    }

    /** Tira o lingote (com a pureza e a temperatura de agora) e esvazia o molde. Vazio se não há lingote. */
    public ItemStack take() {
        SmithMaterial metal = material == null ? null : SmithMaterial.get(material);
        if (metal == null || metal.ingot().isEmpty() || level == null) {
            return ItemStack.EMPTY;
        }
        ItemStack ingot = new ItemStack(SmithMaterial.item(metal.ingot().get()));
        ingot.set(ModDataComponents.PURITY.get(), Math.max(1, Math.min(100, purity)));
        Temperature.set(ingot, level, temperature(), metal.coolPerSecond());
        material = null;
        temperature = null;
        author = null;
        authorName = "";
        refreshState();
        changed();
        return ingot;
    }

    /** Ainda líquido: não sai nem com a tenaz. */
    public boolean isLiquid() {
        SmithMaterial metal = material == null ? null : SmithMaterial.get(material);
        return metal != null && temperature() >= metal.smelt().meltHeat() * 0.85F;
    }

    public static void serverTick(Level level, BlockPos pos, BlockState state, IngotMoldBlockEntity mold) {
        if (mold.material != null && level.getGameTime() % 10 == 0) {
            mold.refreshState();
            if (mold.isLiquid() && level.getRandom().nextInt(3) == 0) {
                ((ServerLevel) level).sendParticles(ParticleTypes.SMOKE, pos.getX() + 0.5, pos.getY() + 0.45,
                        pos.getZ() + 0.5, 1, 0.12, 0.0, 0.12, 0.01);
            }
        }
    }

    private void refreshState() {
        if (level == null) {
            return;
        }
        BlockState state = getBlockState();
        IngotMoldBlock.Cast cast;
        IngotMoldBlock.Metal metalState = state.getValue(IngotMoldBlock.METAL);
        SmithMaterial metal = material == null ? null : SmithMaterial.get(material);
        if (metal == null) {
            cast = IngotMoldBlock.Cast.EMPTY;
        } else {
            float t = temperature();
            cast = isLiquid() ? IngotMoldBlock.Cast.MOLTEN
                    : t >= metal.work().workMin() ? IngotMoldBlock.Cast.ORANGE
                    : t > WorkshopConfig.get().piece().hotAbove() ? IngotMoldBlock.Cast.RED : IngotMoldBlock.Cast.COLD;
            try {
                metalState = IngotMoldBlock.Metal.valueOf(metal.moldMetal().toUpperCase(Locale.ROOT));
            } catch (IllegalArgumentException e) {
                metalState = IngotMoldBlock.Metal.IRON;
            }
        }
        if (state.getValue(IngotMoldBlock.CAST) != cast || state.getValue(IngotMoldBlock.METAL) != metalState) {
            level.setBlock(worldPosition, state.setValue(IngotMoldBlock.CAST, cast)
                    .setValue(IngotMoldBlock.METAL, metalState), Block.UPDATE_CLIENTS);
        }
    }

    private void changed() {
        setChanged();
        if (level != null) {
            level.sendBlockUpdated(worldPosition, getBlockState(), getBlockState(), Block.UPDATE_CLIENTS);
        }
    }

    @Override
    protected void saveAdditional(CompoundTag tag, HolderLookup.Provider registries) {
        super.saveAdditional(tag, registries);
        if (material != null && temperature != null) {
            tag.putString("material", material.toString());
            tag.putInt("purity", purity);
            tag.putFloat("temp", temperature.value());
            tag.putLong("temp_time", temperature.time());
            tag.putFloat("temp_cool", temperature.cool());
            if (author != null) {
                tag.putUUID("author", author);
                tag.putString("author_name", authorName);
            }
        }
    }

    @Override
    protected void loadAdditional(CompoundTag tag, HolderLookup.Provider registries) {
        super.loadAdditional(tag, registries);
        material = tag.contains("material") ? ResourceLocation.tryParse(tag.getString("material")) : null;
        purity = tag.getInt("purity");
        temperature = material == null ? null
                : new Temperature(tag.getFloat("temp"), tag.getLong("temp_time"), tag.getFloat("temp_cool"));
        author = tag.hasUUID("author") ? tag.getUUID("author") : null;
        authorName = tag.getString("author_name");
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
