package com.oldstories.block;

import java.util.Locale;
import java.util.Set;

import net.minecraft.util.StringRepresentable;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.StateDefinition;
import net.minecraft.world.level.block.state.properties.EnumProperty;

/**
 * O barril de têmpera: peça solta com o meio ({@code medium}) no blockstate. Formas, modelos e o meio de quem é posto
 * no mundo ({@code state_default}) vêm do {@code oldstories_blocks.json}, escrito pela forja de blocos.
 *
 * <p>Ainda é decorativo: o meio só muda por comando. Encher, temperar, vapor e fogo no óleo são das etapas O4 e O5
 * (docs/OFICIOS_FERRARIA.md; a lista está em art/forge/fichas/item_quench_barrel.md, "Voltar nesta peça").
 */
public class QuenchBarrelBlock extends ShapeBlock {

    public enum Medium implements StringRepresentable {
        EMPTY, WATER, OIL, BRINE;

        @Override
        public String getSerializedName() {
            return name().toLowerCase(Locale.ROOT);
        }

        public static Medium of(String name) {
            return valueOf(name.toUpperCase(Locale.ROOT));
        }
    }

    public static final EnumProperty<Medium> MEDIUM = EnumProperty.create("medium", Medium.class);

    public QuenchBarrelBlock(Properties properties, PieceShapes shapes, boolean collision, Set<PieceParts.Mount> faces,
            Medium initial) {
        super(properties, shapes, collision, faces);
        registerDefaultState(defaultBlockState().setValue(MEDIUM, initial));
    }

    @Override
    protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> builder) {
        super.createBlockStateDefinition(builder);
        builder.add(MEDIUM);
    }
}
