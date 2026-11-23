package com.oldstories.magic;

import net.minecraft.core.BlockPos;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.nbt.FloatTag;
import net.minecraft.nbt.ListTag;
import net.minecraft.nbt.NbtUtils;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.Display;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.BlockState;

/**
 * Block displays: entidades que só parecem blocos. Usadas pelo tremor e pelo lamaçal para
 * mostrar terra se mexendo sem alterar o mundo (que é protegido).
 *
 * São marcadas com {@link #TAG}; se uma sobrar no mundo (servidor caiu no meio do efeito),
 * ela é removida ao carregar ({@link MagicEvents}).
 */
public final class BlockDisplays {
    private BlockDisplays() {}

    public static final String TAG = "oldstories_effect";

    /**
     * Cria um bloco falso com o canto em (x, y, z), na escala dada.
     * {@code teleportTicks}: suavização no cliente quando o servidor move a entidade (0 = sem).
     * Os campos do display são privados no jogo, então a configuração vai por NBT (o mesmo formato do /summon).
     */
    public static Display.BlockDisplay spawn(ServerLevel level, BlockState state, double x, double y, double z,
                                             float scaleX, float scaleY, float scaleZ, int teleportTicks) {
        Display.BlockDisplay display = EntityType.BLOCK_DISPLAY.create(level);
        if (display == null) {
            return null;
        }
        CompoundTag tag = new CompoundTag();
        tag.put("block_state", NbtUtils.writeBlockState(state));
        CompoundTag transformation = new CompoundTag();
        transformation.put("translation", floats(0, 0, 0));
        transformation.put("left_rotation", floats(0, 0, 0, 1));
        transformation.put("scale", floats(scaleX, scaleY, scaleZ));
        transformation.put("right_rotation", floats(0, 0, 0, 1));
        tag.put("transformation", transformation);
        tag.putInt("teleport_duration", teleportTicks);
        tag.putFloat("view_range", 0.6F);
        display.load(tag);
        display.setPos(x, y, z);
        display.addTag(TAG);
        level.addFreshEntity(display);
        return display;
    }

    private static ListTag floats(float... values) {
        ListTag list = new ListTag();
        for (float value : values) {
            list.add(FloatTag.valueOf(value));
        }
        return list;
    }

    /**
     * O bloco "de chão" logo abaixo de {@code around}: desce até 3 blocos procurando algo sólido.
     * Retorna null se não houver chão (ex.: precipício).
     */
    public static BlockPos groundBelow(ServerLevel level, BlockPos around) {
        BlockPos.MutableBlockPos pos = around.mutable().move(0, 1, 0);
        for (int i = 0; i < 5; i++) {
            BlockState state = level.getBlockState(pos);
            if (!state.isAir() && state.isCollisionShapeFullBlock(level, pos)) {
                // Achou sólido; se o de cima também for sólido, estamos dentro de uma parede: sobe.
                if (!level.getBlockState(pos.above()).isCollisionShapeFullBlock(level, pos.above())) {
                    return pos.immutable();
                }
                return null;
            }
            pos.move(0, -1, 0);
        }
        return null;
    }

    /** Bloco a usar no visual: o próprio chão, ou terra se for algo estranho (ex.: bloco com inventário). */
    public static BlockState visualOf(ServerLevel level, BlockPos ground) {
        BlockState state = level.getBlockState(ground);
        return state.hasBlockEntity() || !state.isSolidRender(level, ground) ? Blocks.DIRT.defaultBlockState() : state;
    }
}
