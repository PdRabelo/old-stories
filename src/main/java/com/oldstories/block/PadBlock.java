package com.oldstories.block;

import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.util.StringRepresentable;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.context.BlockPlaceContext;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.LevelAccessor;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Mirror;
import net.minecraft.world.level.block.Rotation;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.StateDefinition;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.minecraft.world.level.block.state.properties.BooleanProperty;
import net.minecraft.world.level.block.state.properties.EnumProperty;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.shapes.CollisionContext;
import net.minecraft.world.phys.shapes.VoxelShape;

/**
 * Folha fina que emenda com as vizinhas ({@code pad} na forja, {@code art/forge/block/pad.py}): o nenúfar gigante.
 * {@code north/east/south/west} dizem onde a folha continua (onde não, a beirada vira para cima) e {@code vein} é a
 * nervura que passa por cima. A beirada se ajusta sozinha; a nervura é de quem constrói: no criativo, clicar com a
 * mão vazia passa para a próxima (agachado, volta). Pisa-se nela.
 */
public class PadBlock extends Block implements Connecting {
    public static final BooleanProperty NORTH = BlockStateProperties.NORTH;
    public static final BooleanProperty EAST = BlockStateProperties.EAST;
    public static final BooleanProperty SOUTH = BlockStateProperties.SOUTH;
    public static final BooleanProperty WEST = BlockStateProperties.WEST;
    public static final EnumProperty<Vein> VEIN = EnumProperty.create("vein", Vein.class);

    private final PieceShapes shapes;

    public PadBlock(Properties properties, PieceShapes shapes) {
        super(properties);
        this.shapes = shapes;
        registerDefaultState(stateDefinition.any().setValue(NORTH, false).setValue(EAST, false).setValue(SOUTH, false)
                .setValue(WEST, false).setValue(VEIN, Vein.NONE));
    }

    @Override
    protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> builder) {
        builder.add(NORTH, EAST, SOUTH, WEST, VEIN);
    }

    private static BooleanProperty side(Direction d) {
        return switch (d) {
            case EAST -> EAST;
            case SOUTH -> SOUTH;
            case WEST -> WEST;
            default -> NORTH;
        };
    }

    @Override
    public BlockState connectionState(LevelAccessor level, BlockPos pos, BlockState state) {
        for (Direction d : Direction.Plane.HORIZONTAL) {
            state = state.setValue(side(d), level.getBlockState(pos.relative(d)).is(this));
        }
        return state;
    }

    @Override
    public BlockState getStateForPlacement(BlockPlaceContext context) {
        return connectionState(context.getLevel(), context.getClickedPos(), defaultBlockState());
    }

    @Override
    protected BlockState updateShape(BlockState state, Direction direction, BlockState neighborState, LevelAccessor level,
            BlockPos pos, BlockPos neighborPos) {
        return direction.getAxis().isHorizontal() ? state.setValue(side(direction), neighborState.is(this)) : state;
    }

    @Override
    protected VoxelShape getShape(BlockState state, BlockGetter level, BlockPos pos, CollisionContext context) {
        return shapes.shape("pad", 0, pos);
    }

    @Override
    public boolean collisionExtendsVertically(BlockState state, BlockGetter level, BlockPos pos, Entity entity) {
        // O passo vanilla procura 0,2 bloco abaixo do pé. Preserve a folha fina como apoio nessa consulta.
        return true;
    }

    @Override
    protected InteractionResult useWithoutItem(BlockState state, Level level, BlockPos pos, Player player,
            BlockHitResult hit) {
        if (!player.isCreative() || !player.getMainHandItem().isEmpty()) {
            return InteractionResult.PASS;
        }
        if (!level.isClientSide()) {
            Vein[] all = Vein.values();
            int step = player.isSecondaryUseActive() ? all.length - 1 : 1;
            level.setBlock(pos, state.setValue(VEIN, all[(state.getValue(VEIN).ordinal() + step) % all.length]),
                    Block.UPDATE_CLIENTS);
        }
        return InteractionResult.sidedSuccess(level.isClientSide());
    }

    @Override
    protected BlockState rotate(BlockState state, Rotation rotation) {
        BlockState out = state.setValue(VEIN, state.getValue(VEIN).turned(rotation.ordinal() * 2));
        for (Direction d : Direction.Plane.HORIZONTAL) {
            out = out.setValue(side(rotation.rotate(d)), state.getValue(side(d)));
        }
        return out;
    }

    @Override
    protected BlockState mirror(BlockState state, Mirror mirror) {
        if (mirror == Mirror.NONE) {
            return state;
        }
        BlockState out = state.setValue(VEIN, state.getValue(VEIN).mirrored(mirror));
        for (Direction d : Direction.Plane.HORIZONTAL) {
            out = out.setValue(side(mirror.mirror(d)), state.getValue(side(d)));
        }
        return out;
    }

    /**
     * A nervura: vai do meio do bloco até um ou dois dos 8 lados e cantos (0 = norte, em sentido horário, de 45 em
     * 45 graus), para uma linha em qualquer direção emendar de bloco em bloco. Um lado só = a ponta da nervura.
     * {@code FORK_*}: a linha reta mais um ramo.
     * {@code HUB}: o miolo da folha, de onde saem oito. Os nomes são os de {@code pad.VEINS} na forja.
     */
    public enum Vein implements StringRepresentable {
        NONE(-1, -1), HUB(-1, -1),
        N_S(0, 4), NE_SW(1, 5), E_W(2, 6), SE_NW(3, 7),
        N_SE(0, 3), NE_S(1, 4), E_SW(2, 5), SE_W(3, 6), S_NW(4, 7), N_SW(0, 5), NE_W(1, 6), E_NW(2, 7),
        N(0, -1), NE(1, -1), E(2, -1), SE(3, -1), S(4, -1), SW(5, -1), W(6, -1), NW(7, -1),
        FORK_N(0), FORK_NE(1), FORK_E(2), FORK_SE(3), FORK_S(4), FORK_SW(5), FORK_W(6), FORK_NW(7);

        private final int a;
        private final int b;
        private final int fork;

        Vein(int a, int b) {
            this.a = a;
            this.b = b;
            this.fork = -1;
        }

        /** Forquilha: a nervura que vai para {@code fork} e solta um ramo 45 graus à direita. */
        Vein(int fork) {
            this.a = -1;
            this.b = -1;
            this.fork = fork;
        }

        @Override
        public String getSerializedName() {
            return name().toLowerCase(java.util.Locale.ROOT);
        }

        private Vein turned(int steps) {
            if (fork >= 0) {
                return values()[FORK_N.ordinal() + (fork + steps) % 8];
            }
            return a < 0 ? this : of((a + steps) % 8, b < 0 ? -1 : (b + steps) % 8);
        }

        /** LEFT_RIGHT troca norte e sul; FRONT_BACK, leste e oeste. */
        private Vein mirrored(Mirror mirror) {
            int axis = mirror == Mirror.LEFT_RIGHT ? 12 : 8;
            if (fork >= 0) {                                   // espelhada, o ramo sairia à esquerda: fica só a linha
                return of((axis - fork) % 8, (axis - fork + 4) % 8);
            }
            return a < 0 ? this : of((axis - a) % 8, b < 0 ? -1 : (axis - b) % 8);
        }

        private static Vein of(int a, int b) {
            for (Vein v : values()) {
                if (v.a >= 0 && (v.a == a && v.b == b || v.a == b && v.b == a)) {
                    return v;
                }
            }
            return NONE;
        }
    }
}
