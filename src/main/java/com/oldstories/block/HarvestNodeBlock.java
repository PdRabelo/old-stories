package com.oldstories.block;

import org.jetbrains.annotations.Nullable;

import com.oldstories.OldStories;
import com.oldstories.fx.FxNet;
import com.oldstories.harvest.HarvestEvents;
import com.oldstories.harvest.HarvestNode;
import com.oldstories.harvest.HarvestWorld;
import com.oldstories.harvest.NodeShapes;
import com.oldstories.player.PlayerStatsManager;

import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.particles.ParticleOptions;
import net.minecraft.core.particles.ParticleType;
import net.minecraft.core.particles.SimpleParticleType;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceKey;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.sounds.SoundSource;
import net.minecraft.util.RandomSource;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.ItemInteractionResult;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.context.BlockPlaceContext;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.StateDefinition;
import net.minecraft.world.level.block.state.properties.AttachFace;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.minecraft.world.level.block.state.properties.DirectionProperty;
import net.minecraft.world.level.block.state.properties.EnumProperty;
import net.minecraft.world.level.block.state.properties.IntegerProperty;
import net.minecraft.world.level.storage.loot.LootParams;
import net.minecraft.world.level.storage.loot.LootTable;
import net.minecraft.world.level.storage.loot.parameters.LootContextParamSets;
import net.minecraft.world.level.storage.loot.parameters.LootContextParams;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.Vec3;
import net.minecraft.world.phys.shapes.CollisionContext;
import net.minecraft.world.phys.shapes.Shapes;
import net.minecraft.world.phys.shapes.VoxelShape;

/**
 * Ponto de coleta (FORJA_ITENS_V3 seção 6, revista): o que aponta para fora da pedra (drusa, afloramento) ou do
 * chão (erva). O jogador interage (clique direito) com a ferramenta certa, canaliza e coleta; o ponto SOME por
 * inteiro e renasce depois num lugar sorteado em volta da âncora original ({@link HarvestWorld}). Nada se quebra.
 *
 * <p>Propriedades fixas para todos os pontos (o Java não cria propriedade a partir de JSON): {@code stage}
 * 0..3 (crescimento; o último estágio que o ponto usa é o maduro, o único que se colhe: minério nasce maduro,
 * erva nasce broto), {@code face} (floor/wall/ceiling) e {@code facing}. Modelos, formas, luz por estágio e
 * regras vêm da forja; aqui só o comportamento.
 *
 * <p>O clique é tratado no {@code useItemOn} do bloco, não no item: as regras de região e o modo de combate
 * cortam o uso do ITEM, mas deixam a interação com o BLOCO, então a coleta funciona em modo aventura.
 */
public class HarvestNodeBlock extends Block {
    public static final IntegerProperty STAGE = IntegerProperty.create("stage", 0, 3);
    public static final EnumProperty<AttachFace> FACE = BlockStateProperties.ATTACH_FACE;
    public static final DirectionProperty FACING = BlockStateProperties.HORIZONTAL_FACING;

    private final NodeShapes shapes;
    private final boolean collision;
    @Nullable
    private final String sparkleId;
    @Nullable
    private ParticleOptions sparkle;
    private boolean sparkleResolved;

    public HarvestNodeBlock(Properties properties, NodeShapes shapes, boolean collision, @Nullable String sparkle) {
        super(properties);
        this.shapes = shapes;
        this.collision = collision;
        this.sparkleId = sparkle;
        registerDefaultState(defaultState(stateDefinition.any()));
    }

    protected BlockState defaultState(BlockState any) {
        return any.setValue(STAGE, 0).setValue(FACE, AttachFace.FLOOR).setValue(FACING, Direction.NORTH);
    }

    /** O estágio maduro (o único que se colhe). */
    public int mature() {
        return shapes.mature();
    }

    /** Estado de um ponto recém-nascido (estágio 0: broto, ou já maduro se o ponto não cresce). */
    public BlockState placed(AttachFace face, Direction facing) {
        return defaultBlockState().setValue(STAGE, 0).setValue(FACE, face).setValue(FACING, facing);
    }

    @Override
    protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> builder) {
        builder.add(STAGE, FACE, FACING);
    }

    // --- colocação (criativo, regiões de construção e testes com o item); o worldgen põe o estado direto

    @Override
    public BlockState getStateForPlacement(BlockPlaceContext context) {
        Direction clicked = context.getClickedFace();
        AttachFace face = clicked == Direction.UP ? AttachFace.FLOOR
                : clicked == Direction.DOWN ? AttachFace.CEILING : AttachFace.WALL;
        Direction facing = face == AttachFace.WALL ? clicked : context.getHorizontalDirection().getOpposite();
        // posto à mão (criativo, testes): já maduro, para dar para colher na hora
        return defaultBlockState().setValue(FACE, face).setValue(FACING, facing).setValue(STAGE, mature());
    }

    // --- forma

    @Override
    protected VoxelShape getShape(BlockState state, BlockGetter level, BlockPos pos, CollisionContext context) {
        return shapes.shape(state.getValue(STAGE), pos, state.getValue(FACE), state.getValue(FACING));
    }

    @Override
    protected VoxelShape getCollisionShape(BlockState state, BlockGetter level, BlockPos pos, CollisionContext context) {
        return collision ? getShape(state, level, pos, context) : Shapes.empty();
    }

    // --- coleta

    @Override
    protected ItemInteractionResult useItemOn(ItemStack stack, BlockState state, Level level, BlockPos pos, Player player,
                                              InteractionHand hand, BlockHitResult hit) {
        if (hand != InteractionHand.MAIN_HAND) {
            return ItemInteractionResult.SKIP_DEFAULT_BLOCK_INTERACTION;
        }
        if (level.isClientSide()) {
            return ItemInteractionResult.SUCCESS;      // balança o braço; quem decide é o servidor
        }
        ServerPlayer sp = (ServerPlayer) player;
        HarvestNode node = HarvestNode.forBlock(this);
        if (node == null) {
            OldStories.LOGGER.warn("Ponto de coleta {} sem harvest_node: nada a colher",
                    BuiltInRegistries.BLOCK.getKey(this));
            return ItemInteractionResult.CONSUME;
        }
        if (state.getValue(STAGE) < mature()) {
            sp.displayClientMessage(Component.translatable("oldstories.harvest.immature"), true);
            return ItemInteractionResult.CONSUME;
        }
        if (!node.acceptsTool(stack)) {
            sp.displayClientMessage(Component.translatable("oldstories.harvest.need_tool"), true);
            return ItemInteractionResult.CONSUME;
        }
        int tier = HarvestNode.tierOf(stack);
        if (node.tier() > 0 && tier < node.tier()) {
            sp.displayClientMessage(Component.translatable("oldstories.harvest.need_tier", tier, node.tier()), true);
            return ItemInteractionResult.CONSUME;
        }
        HarvestEvents.start(sp, pos, node);
        return ItemInteractionResult.CONSUME;
    }

    /**
     * Fim da canalização (HarvestEvents): confere de novo (outro jogador pode ter colhido no meio, o estado é
     * compartilhado), rola o loot com o jogador e a ferramenta, dá XP, remove o ponto e agenda o renascimento
     * em volta da âncora. Devolve false se ele já não estava lá.
     */
    public boolean harvest(ServerLevel level, BlockPos pos, ServerPlayer player, HarvestNode node) {
        BlockState state = level.getBlockState(pos);
        if (state.getBlock() != this || state.getValue(STAGE) < mature()) {
            return false;
        }
        ItemStack tool = player.getMainHandItem();
        node.lootTable().ifPresent(id -> {
            LootTable table = level.getServer().reloadableRegistries()
                    .getLootTable(ResourceKey.create(Registries.LOOT_TABLE, id));
            LootParams params = new LootParams.Builder(level)
                    .withParameter(LootContextParams.ORIGIN, Vec3.atCenterOf(pos))
                    .withParameter(LootContextParams.BLOCK_STATE, state)
                    .withParameter(LootContextParams.TOOL, tool)
                    .withParameter(LootContextParams.THIS_ENTITY, player)
                    .withLuck(player.getLuck())
                    .create(LootContextParamSets.BLOCK);
            for (ItemStack drop : table.getRandomItems(params)) {
                if (!player.getInventory().add(drop) && !drop.isEmpty()) {
                    player.drop(drop, false);
                }
            }
        });
        if (node.xp() > 0) {
            PlayerStatsManager.addXp(player, node.xp());
        }
        node.sound().ifPresent(id -> level.playSound(null, pos, SoundEvent.createVariableRangeEvent(id),
                SoundSource.BLOCKS, 1.0F, 0.9F + level.random.nextFloat() * 0.2F));
        node.fx().ifPresent(id -> FxNet.play(level, id, Vec3.atCenterOf(pos), player.getLookAngle()));
        HarvestWorld world = HarvestWorld.get(level);
        BlockPos anchor = world.release(level, pos);       // antes de remover: o onRemove não acha mais nada
        level.removeBlock(pos, false);
        world.schedule(level, anchor, this, node.respawn());
        return true;
    }

    /** Saiu do mundo sem coleta (criativo, comando, explosão numa região): esquece, sem renascer. */
    @Override
    protected void onRemove(BlockState state, Level level, BlockPos pos, BlockState newState, boolean movedByPiston) {
        if (!newState.is(this) && level instanceof ServerLevel server) {
            HarvestWorld.get(server).forget(server, pos);
        }
        super.onRemove(state, level, pos, newState, movedByPiston);
    }

    // --- crescimento (erva): tick agendado; o tempo pausa com o chunk descarregado, como as plantações

    @Override
    protected void tick(BlockState state, ServerLevel level, BlockPos pos, RandomSource random) {
        int stage = state.getValue(STAGE);
        if (stage >= mature()) {
            return;
        }
        level.setBlock(pos, state.setValue(STAGE, stage + 1), Block.UPDATE_ALL);
        HarvestNode node = HarvestNode.forBlock(this);
        int ticks = node == null ? -1 : node.growTicks(stage + 1);
        if (stage + 1 < mature()) {
            level.scheduleTick(pos, this, Math.max(20, ticks));
        }
    }

    /** Rede de segurança: um ponto crescendo sem tick agendado (posto por /setblock, regra mudada) volta a andar. */
    @Override
    protected boolean isRandomlyTicking(BlockState state) {
        return state.getValue(STAGE) < mature();
    }

    @Override
    protected void randomTick(BlockState state, ServerLevel level, BlockPos pos, RandomSource random) {
        if (!level.getBlockTicks().hasScheduledTick(pos, this)) {
            HarvestNode node = HarvestNode.forBlock(this);
            int ticks = node == null ? 20 : node.growTicks(state.getValue(STAGE));
            level.scheduleTick(pos, this, Math.max(20, ticks));
        }
    }

    // --- cintilância (cliente): partícula escolhida pela forja ("sparkle" em oldstories_blocks.json)

    @Nullable
    public ParticleOptions sparkle() {
        if (!sparkleResolved) {
            sparkleResolved = true;
            if (sparkleId != null) {
                ResourceLocation id = ResourceLocation.tryParse(sparkleId);
                ParticleType<?> type = id == null ? null : BuiltInRegistries.PARTICLE_TYPE.get(id);
                if (type instanceof SimpleParticleType simple) {
                    sparkle = simple;
                } else {
                    OldStories.LOGGER.warn("Ponto de coleta {}: sparkle '{}' não é uma partícula simples",
                            BuiltInRegistries.BLOCK.getKey(this), sparkleId);
                }
            }
        }
        return sparkle;
    }
}
