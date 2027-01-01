package com.oldstories.block;

import java.util.Optional;
import java.util.List;

import org.jetbrains.annotations.Nullable;

import com.oldstories.player.Cues;
import com.oldstories.OldStories;
import com.oldstories.player.Places;
import com.oldstories.player.PlayerStats;
import com.oldstories.player.RpgAttribute;
import com.oldstories.profession.ProfessionDefinition;
import com.oldstories.profession.ProfessionManager;
import com.oldstories.fx.FxNet;
import com.oldstories.harvest.HarvestEvents;
import com.oldstories.harvest.HarvestNode;
import com.oldstories.harvest.HarvestWorld;
import com.oldstories.harvest.NodeShapes;
import com.oldstories.network.ClientBridge;
import com.oldstories.network.FxPlayPayload;
import com.oldstories.registry.ModBlocks;
import com.oldstories.player.PlayerStatsManager;

import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.Vec3i;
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
import net.minecraft.world.level.LevelReader;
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
import net.minecraft.world.phys.AABB;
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
 *
 * <p>Ponto GRANDE ({@code multiblock} no JSON): este bloco é o centro e tem as regras; as casas vizinhas que o
 * desenho ocupa recebem {@link HarvestPartBlock}. O centro cria as partes ao ser posto (inclusive por
 * {@code /setblock}); posto pelo worldgen, que não chama {@code onPlace}, ele as cria no primeiro tick
 * aleatório ou no primeiro clique.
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
    /** O efeito que o ponto solta sozinho enquanto a chuva cai nele, ou null ("rain" em oldstories_blocks.json). */
    @Nullable
    private final ResourceLocation rain;

    public HarvestNodeBlock(Properties properties, NodeShapes shapes, boolean collision, @Nullable String sparkle,
            @Nullable ResourceLocation rain) {
        super(properties);
        this.shapes = shapes;
        this.collision = collision;
        this.sparkleId = sparkle;
        this.rain = rain;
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
        BlockState placed = defaultBlockState().setValue(FACE, face).setValue(FACING, facing).setValue(STAGE, mature());
        return cellsFree(context.getLevel(), context.getClickedPos(), placed) ? placed : null;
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

    // --- partes (ponto grande)

    public boolean multiblock() {
        return shapes.multiblock();
    }

    boolean solid() {
        return collision;
    }

    VoxelShape partShape(BlockState core, BlockPos corePos, Vec3i offset) {
        return shapes.partShape(core.getValue(STAGE), corePos, core.getValue(FACE), core.getValue(FACING), offset);
    }

    /** As casas vizinhas que este estado ocupa, com o centro em {@code pos}. */
    public List<BlockPos> partPositions(BlockPos pos, BlockState state) {
        return shapes.cells(state.getValue(STAGE), pos, state.getValue(FACE), state.getValue(FACING)).stream()
                .map(pos::offset).toList();
    }

    /** A caixa do desenho inteiro no mundo (cintilância no cliente). */
    public AABB fullBounds(BlockPos pos, BlockState state) {
        return shapes.bounds(state.getValue(STAGE), pos, state.getValue(FACE), state.getValue(FACING)).move(pos);
    }

    /** Todas as casas das partes estão livres (ou já são partes deste centro)? */
    public boolean cellsFree(LevelReader level, BlockPos pos, BlockState state) {
        for (BlockPos p : partPositions(pos, state)) {
            if (level.isOutsideBuildHeight(p) || !takeable(level.getBlockState(p), p, pos)) {
                return false;
            }
        }
        return true;
    }

    private static boolean takeable(BlockState there, BlockPos p, BlockPos core) {
        return HarvestPartBlock.belongsTo(there, p, core)
                || there.isAir() || (there.canBeReplaced() && there.getFluidState().isEmpty());
    }

    /** Põe as partes que faltam (só em casa livre: não destrói nada) e tira as que sobram. */
    private void syncParts(ServerLevel level, BlockPos pos, BlockState state) {
        if (!multiblock()) {
            return;
        }
        List<BlockPos> wanted = partPositions(pos, state);
        removeParts(level, pos, wanted);
        HarvestPartBlock part = ModBlocks.NODE_PART.get();
        for (BlockPos p : wanted) {
            if (!level.isLoaded(p) || level.isOutsideBuildHeight(p)) {
                continue;
            }
            BlockState there = level.getBlockState(p);
            BlockState target = part.at(p.subtract(pos));
            if (!there.equals(target) && takeable(there, p, pos)) {
                level.setBlock(p, target, Block.UPDATE_ALL);
            }
        }
    }

    /** Tira as partes deste centro que não estão em {@code keep}. */
    private static void removeParts(ServerLevel level, BlockPos core, List<BlockPos> keep) {
        for (BlockPos p : BlockPos.betweenClosed(core.offset(-1, -1, -1), core.offset(1, 1, 1))) {
            if (level.isLoaded(p) && !keep.contains(p)
                    && HarvestPartBlock.belongsTo(level.getBlockState(p), p, core)) {
                level.removeBlock(p.immutable(), false);
            }
        }
    }

    @Override
    protected void onPlace(BlockState state, Level level, BlockPos pos, BlockState oldState, boolean movedByPiston) {
        super.onPlace(state, level, pos, oldState, movedByPiston);
        if (level instanceof ServerLevel server) {
            syncParts(server, pos, state);
        }
    }

    // --- coleta

    @Override
    protected ItemInteractionResult useItemOn(ItemStack stack, BlockState state, Level level, BlockPos pos, Player player,
                                              InteractionHand hand, BlockHitResult hit) {
        return interact(stack, state, level, pos, player, hand);
    }

    /** O clique no ponto, venha ele do centro ou de uma parte. {@code pos} é sempre a do centro. */
    ItemInteractionResult interact(ItemStack stack, BlockState state, Level level, BlockPos pos, Player player,
                                   InteractionHand hand) {
        if (hand != InteractionHand.MAIN_HAND) {
            return ItemInteractionResult.SKIP_DEFAULT_BLOCK_INTERACTION;
        }
        if (level.isClientSide()) {
            return ItemInteractionResult.SUCCESS;      // balança o braço; quem decide é o servidor
        }
        ServerPlayer sp = (ServerPlayer) player;
        syncParts((ServerLevel) level, pos, state);
        HarvestNode node = HarvestNode.forBlock(this);
        if (node == null) {
            OldStories.LOGGER.warn("Ponto de coleta {} sem harvest_node: nada a colher",
                    BuiltInRegistries.BLOCK.getKey(this));
            return ItemInteractionResult.CONSUME;
        }
        if (state.getValue(STAGE) < mature()) {
            Cues.refuse(sp, pos, new ItemStack(this));
            return ItemInteractionResult.CONSUME;
        }
        if (node.profession().isPresent() && !ProfessionManager.has(sp, node.profession().get())) {
            ProfessionDefinition def = ProfessionDefinition.get(node.profession().get());
            Cues.refuse(sp, pos, node.toolIcon(), Component.literal(def != null ? def.name() : node.profession().get().toString()));
            return ItemInteractionResult.CONSUME;
        }
        int minLevel = node.gathering().minLevel();
        if (minLevel > 0 && node.profession().isPresent()
                && ProfessionManager.level(sp, node.profession().get()) < minLevel) {
            ProfessionDefinition def = ProfessionDefinition.get(node.profession().get());
            Cues.refuse(sp, pos, node.toolIcon(), Component.literal(def != null ? def.name() : node.profession().get().toString()).append(" " + minLevel));
            return ItemInteractionResult.CONSUME;
        }
        if (Places.managed(sp) && !node.acceptsTool(ItemStack.EMPTY)) {
            stack = Places.holdTool(sp, node::acceptsTool, HarvestNode::tierOf);
        }
        if (!node.acceptsTool(stack)) {
            Cues.refuse(sp, pos, node.toolIcon());
            return ItemInteractionResult.CONSUME;
        }
        int tier = HarvestNode.tierOf(stack);
        if (node.tier() > 0 && tier < node.tier()) {
            Cues.refuse(sp, pos, stack);
            Places.putAway(sp, sp.getInventory().selected);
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
        HarvestNode.Gathering gathering = node.gathering();
        ResourceLocation professionId = node.profession().orElse(null);
        int professionLevel = professionId == null ? 0 : ProfessionManager.level(player, professionId);
        PlayerStats stats = PlayerStatsManager.get(player);
        int dexterity = stats.getAttribute(RpgAttribute.DEXTERITY);

        // Extração delicada (OFICIOS_FERRARIA 13.2): sem sucesso o ponto se estilhaça e rola a tabela de falha.
        boolean whole = gathering.extraction()
                .map(e -> level.random.nextDouble() < e.chance(professionLevel - gathering.minLevel(), dexterity))
                .orElse(true);
        Optional<ResourceLocation> table = whole ? node.lootTable()
                : gathering.extraction().flatMap(HarvestNode.Extraction::failLootTable);

        // Rendimento (revisão O5b): quantas vezes a tabela rola, de nada a vários. Só na extração inteira.
        int rolls = 1;
        if (whole && gathering.yieldRoll() && professionId != null) {
            ProfessionDefinition def = ProfessionDefinition.get(professionId);
            if (def != null && def.yieldRoll().isPresent()) {
                rolls = def.yieldRoll().get().roll(Math.max(1, professionLevel), dexterity,
                        stats.getAttribute(RpgAttribute.LUCK), HarvestNode.tierOf(tool), level.random);
            }
        }
        int times = rolls;
        table.ifPresent(id -> {
            LootTable loot = level.getServer().reloadableRegistries()
                    .getLootTable(ResourceKey.create(Registries.LOOT_TABLE, id));
            LootParams params = new LootParams.Builder(level)
                    .withParameter(LootContextParams.ORIGIN, Vec3.atCenterOf(pos))
                    .withParameter(LootContextParams.BLOCK_STATE, state)
                    .withParameter(LootContextParams.TOOL, tool)
                    .withParameter(LootContextParams.THIS_ENTITY, player)
                    .withLuck(player.getLuck())
                    .create(LootContextParamSets.BLOCK);
            for (int r = 0; r < times; r++) {
                for (ItemStack drop : loot.getRandomItems(params)) {
                    if (!player.getInventory().add(drop) && !drop.isEmpty()) {
                        player.drop(drop, false);
                    }
                }
            }
        });
        double xpFactor = whole ? 1.0 : gathering.extraction().map(HarvestNode.Extraction::failXpFactor).orElse(1.0);
        if (node.xp() > 0) {
            PlayerStatsManager.addXp(player, (int) Math.round(node.xp() * xpFactor));
        }
        if (professionId != null) {
            ProfessionManager.addXp(player, professionId, (int) Math.round(node.professionXp() * xpFactor));
        }
        if (!whole) {
            Cues.refuse(player, pos, new ItemStack(this));
            gathering.extraction().flatMap(HarvestNode.Extraction::failSound).ifPresent(id -> level.playSound(null, pos,
                    SoundEvent.createVariableRangeEvent(id), SoundSource.BLOCKS, 1.0F, 0.8F + level.random.nextFloat() * 0.2F));
        } else if (times == 0) {
            Cues.refuse(player, pos, new ItemStack(this));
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
            if (multiblock()) {
                removeParts(server, pos, List.of());
            }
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
        return multiblock() || state.getValue(STAGE) < mature();
    }

    @Override
    protected void randomTick(BlockState state, ServerLevel level, BlockPos pos, RandomSource random) {
        syncParts(level, pos, state);          // ponto grande posto pelo worldgen ainda sem partes
        if (state.getValue(STAGE) < mature() && !level.getBlockTicks().hasScheduledTick(pos, this)) {
            HarvestNode node = HarvestNode.forBlock(this);
            int ticks = node == null ? 20 : node.growTicks(state.getValue(STAGE));
            level.scheduleTick(pos, this, Math.max(20, ticks));
        }
    }

    /** A chuva acorda o corisco: de longe já se vê e se ouve onde ele está. O jogo chama isto só no cliente, por sorteio. */
    @Override
    public void animateTick(BlockState state, Level level, BlockPos pos, RandomSource random) {
        if (rain != null && random.nextInt(3) == 0 && state.getValue(STAGE) >= mature() && level.isRainingAt(pos.above())) {
            ClientBridge.playFx.accept(new FxPlayPayload(rain, fullBounds(pos, state).getCenter(), new Vec3(0, 0, 1), random.nextLong(),
                    level.getGameTime(), 0F, -1, -1, List.of()));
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
