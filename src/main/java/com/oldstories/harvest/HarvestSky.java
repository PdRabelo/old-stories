package com.oldstories.harvest;

import java.util.ArrayList;
import java.util.List;

import org.jetbrains.annotations.Nullable;

import com.oldstories.block.HarvestNodeBlock;
import com.oldstories.zone.RegionManager;

import net.minecraft.commands.Commands;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.util.RandomSource;
import net.minecraft.world.entity.LightningBolt;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.AttachFace;
import net.minecraft.world.level.levelgen.Heightmap;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.neoforge.event.RegisterCommandsEvent;
import net.neoforged.neoforge.event.entity.EntityJoinLevelEvent;
import net.neoforged.neoforge.event.level.ChunkEvent;

/**
 * O ponto de coleta que cai do céu (docs/REFINO.md 2; campo {@code sky} do {@link HarvestNode}): onde cai raio.
 *
 * <ul>
 * <li><b>Cume:</b> cada pedaço do mapa é olhado uma vez só, longe dos jogadores. Se o ponto mais alto dele fica acima de quase
 * tudo em volta, a céu aberto e em chão de hospedeiro, pode nascer um ponto ali. O sorteio sai da semente do mundo: o mesmo mapa
 * dá sempre os mesmos lugares, e nenhum gerador ou obra precisa saber disso.
 * <li><b>Raio:</b> quando um raio de verdade cai numa tempestade, pode ficar um ponto onde ele bateu.
 * </ul>
 *
 * Os dois respeitam a distância mínima entre pontos ({@code spacing}) e não entram em lugar sem mobs (cidade) nem em lote.
 * Depois de colhido, ele renasce em volta da âncora como qualquer outro.
 */
public final class HarvestSky {
    private HarvestSky() {}

    /** Perto disto (em chunks) o jogador veria a pedra aparecer. */
    private static final int NEAR = 3, FAR = 10;
    private static final int PER_SECOND = 12;
    /** De cada 16 lados olhados, quantos têm de estar mais baixos. */
    private static final int SIDES = 16, LOWER = 13;

    /** Uma vez por segundo, por dimensão ({@link HarvestEvents}). */
    static void tick(ServerLevel level) {
        if (!level.dimensionType().hasSkyLight() || level.players().isEmpty()) {
            return;
        }
        List<HarvestNode> nodes = nodes();
        if (nodes.isEmpty()) {
            return;
        }
        HarvestWorld world = HarvestWorld.get(level);
        int left = PER_SECOND;
        int reach = Math.min(FAR, level.getServer().getPlayerList().getViewDistance() - 1);
        for (ServerPlayer player : level.players()) {
            ChunkPos at = player.chunkPosition();
            for (int dx = -reach; dx <= reach && left > 0; dx++) {
                for (int dz = -reach; dz <= reach && left > 0; dz++) {
                    int x = at.x + dx, z = at.z + dz;
                    if (Math.max(Math.abs(dx), Math.abs(dz)) < NEAR || world.isSown(x, z) || !around(level, x, z) || crowded(level, x, z)) {
                        continue;
                    }
                    left--;
                    world.sow(x, z);
                    for (HarvestNode node : nodes) {
                        RandomSource random = RandomSource.create(level.getSeed() ^ ChunkPos.asLong(x, z) * 0x9E3779B97F4A7C15L ^ node.block().hashCode());
                        if (random.nextDouble() < node.sky().get().chance()) {
                            BlockPos top = summit(level, x, z, node);
                            if (top != null) {
                                place(level, world, top, node, random);
                            }
                        }
                    }
                }
            }
        }
    }

    private static List<HarvestNode> nodes() {
        return HarvestNode.DEFINITIONS.all().stream().filter(node -> node.sky().isPresent()).toList();
    }

    private static boolean around(ServerLevel level, int x, int z) {
        for (int i = 0; i < 9; i++) {
            if (!level.hasChunk(x + i % 3 - 1, z + i / 3 - 1)) {
                return false;
            }
        }
        return true;
    }

    private static boolean crowded(ServerLevel level, int x, int z) {
        for (ServerPlayer player : level.players()) {
            ChunkPos at = player.chunkPosition();
            if (!player.isSpectator() && Math.max(Math.abs(at.x - x), Math.abs(at.z - z)) < NEAR) {
                return true;
            }
        }
        return false;
    }

    /** O lugar mais alto do chunk a céu aberto, se ele for mesmo um cume; senão, null. */
    @Nullable
    private static BlockPos summit(ServerLevel level, int chunkX, int chunkZ, HarvestNode node) {
        BlockPos best = null;
        for (int i = 0; i < 256; i++) {
            int x = (chunkX << 4) + (i & 15), z = (chunkZ << 4) + (i >> 4);
            int y = level.getHeight(Heightmap.Types.MOTION_BLOCKING, x, z);
            if ((best == null || y > best.getY()) && stands(level, new BlockPos(x, y, z), node)) {
                best = new BlockPos(x, y, z);
            }
        }
        if (best == null) {
            return null;
        }
        HarvestNode.Sky sky = node.sky().get();
        int lower = 0;
        for (int i = 0; i < SIDES; i++) {
            double angle = 2 * Math.PI * i / SIDES;
            int x = best.getX() + (int) Math.round(Math.cos(angle) * sky.radius()), z = best.getZ() + (int) Math.round(Math.sin(angle) * sky.radius());
            if (level.getHeight(Heightmap.Types.MOTION_BLOCKING_NO_LEAVES, x, z) <= best.getY() - sky.drop()) {
                lower++;
            }
        }
        return lower >= LOWER ? best : null;
    }

    /** Chão de hospedeiro com o céu em cima, e o chão continua em volta (nem telhado de torre, nem ponta de pedra). */
    private static boolean stands(ServerLevel level, BlockPos p, HarvestNode node) {
        BlockPos under = p.below();
        BlockState ground = level.getBlockState(under);
        if (!node.respawn().acceptsHost(ground) || !ground.isFaceSturdy(level, under, Direction.UP) || !HarvestWorld.isFree(level, p)) {
            return false;
        }
        for (Direction d : Direction.Plane.HORIZONTAL) {
            if (Math.abs(level.getHeight(Heightmap.Types.MOTION_BLOCKING_NO_LEAVES, p.getX() + d.getStepX(), p.getZ() + d.getStepZ()) - p.getY()) > 2) {
                return false;
            }
        }
        return true;
    }

    private static boolean place(ServerLevel level, HarvestWorld world, BlockPos p, HarvestNode node, RandomSource random) {
        if (!(BuiltInRegistries.BLOCK.get(node.block()) instanceof HarvestNodeBlock block) || RegionManager.allowsBuild(level, p)
                || !RegionManager.allowsMobSpawns(level, p) || world.fellNear(p, node.block(), node.sky().get().spacing())
                || !HarvestWorld.reachable(level, p, List.of())) {
            return false;
        }
        level.setBlock(p, block.placed(AttachFace.FLOOR, Direction.Plane.HORIZONTAL.getRandomDirection(random)), Block.UPDATE_ALL);
        world.fell(p, node.block());
        return true;
    }

    /** Refazer o mundo apaga as regiões e guarda a pasta {@code data}: sem isto, o cume refeito ficaria sem drusa. */
    @SubscribeEvent
    public static void onChunk(ChunkEvent.Load event) {
        if (event.isNewChunk() && event.getLevel() instanceof ServerLevel level && level.dimensionType().hasSkyLight()) {
            HarvestWorld.get(level).renewed(event.getChunk().getPos().x, event.getChunk().getPos().z);
        }
    }

    /** O raio da tempestade (o de efeito, sem dano, não conta). */
    @SubscribeEvent
    public static void onLightning(EntityJoinLevelEvent event) {
        if (!(event.getEntity() instanceof LightningBolt bolt) || !(event.getLevel() instanceof ServerLevel level) || event.loadedFromDisk()) {
            return;
        }
        BlockPos at = bolt.blockPosition();
        List<HarvestNode> nodes = nodes().stream().filter(node -> level.random.nextDouble() < node.sky().get().strike()).toList();
        if (nodes.isEmpty()) {
            return;
        }
        // no tique seguinte: a entidade ainda está entrando no mundo
        level.getServer().tell(new net.minecraft.server.TickTask(level.getServer().getTickCount() + 1, () -> strike(level, at, nodes)));
    }

    private static void strike(ServerLevel level, BlockPos at, List<HarvestNode> nodes) {
        HarvestWorld world = HarvestWorld.get(level);
        for (HarvestNode node : nodes) {
            for (BlockPos q : BlockPos.withinManhattan(at, 3, 2, 3)) {
                BlockPos p = q.immutable();
                if (level.isLoaded(p) && level.canSeeSky(p) && stands(level, p, node)) {
                    place(level, world, p, node, level.random);
                    break;
                }
            }
        }
    }

    /** {@code /oldstories harvest sky}: onde os pontos do céu estão, do mais perto ao mais longe; {@code resow}: olhar o mapa de novo. */
    @SubscribeEvent
    public static void onCommands(RegisterCommandsEvent event) {
        event.getDispatcher().register(Commands.literal("oldstories").requires(source -> source.hasPermission(2))
                .then(Commands.literal("harvest").then(Commands.literal("sky").executes(context -> {
                    BlockPos at = BlockPos.containing(context.getSource().getPosition());
                    List<BlockPos> all = new ArrayList<>(HarvestWorld.get(context.getSource().getLevel()).fallen());
                    all.sort((a, b) -> Double.compare(a.distSqr(at), b.distSqr(at)));
                    String list = String.join("  ", all.stream().limit(10).map(BlockPos::toShortString).toList());
                    context.getSource().sendSuccess(() -> Component.literal(all.size() + ": " + list), false);
                    return all.size();
                })).then(Commands.literal("resow").executes(context -> {
                    HarvestWorld.get(context.getSource().getLevel()).resow();
                    return 1;
                }))));
    }
}
