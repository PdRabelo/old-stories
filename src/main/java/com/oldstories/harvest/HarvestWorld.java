package com.oldstories.harvest;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.Iterator;
import java.util.List;
import java.util.Map;

import com.oldstories.OldStories;
import com.oldstories.block.HarvestNodeBlock;
import com.oldstories.block.VeinRockBlock;
import com.oldstories.zone.RegionManager;

import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.HolderLookup;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.nbt.ListTag;
import net.minecraft.nbt.Tag;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.util.RandomSource;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.level.ClipContext;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.AttachFace;
import net.minecraft.world.level.saveddata.SavedData;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;
import net.minecraft.world.phys.shapes.CollisionContext;

/**
 * Estado dos pontos de coleta de uma dimensão (salvo no mundo, {@code data/oldstories_harvest.dat}):
 * <ul>
 * <li><b>âncoras</b>: cada ponto renascido lembra a posição ORIGINAL (a do worldgen). O renascimento sorteia
 *     sempre em volta dela, nunca em volta do último lugar: os pontos não andam e a densidade da área fica
 *     constante. Ponto sem registro é a própria âncora.</li>
 * <li><b>renascimentos pendentes</b>: âncora, bloco e a hora (tempo de jogo) em que pode renascer. O relógio
 *     corre com o chunk descarregado; o ponto só nasce quando a área da âncora está carregada.</li>
 * <li><b>veios acesos</b>: a rocha com veio que o ponto acendeu ao nascer (pista sutil, FORJA_ITENS_V3 6.10),
 *     apagada quando ele é colhido.</li>
 * </ul>
 *
 * <p>Lugar válido para renascer: dentro do raio da âncora; ar (ou planta substituível sem líquido); hospedeiro da
 * lista da regra com a face cheia virada para o lugar; numa das faces permitidas; fora de região de construção;
 * <b>alcançável</b> (existe um lugar de pé a até 3 blocos, com o olho a até 4,5 blocos do ponto e nada no meio,
 * então teto alto nunca é sorteado); e, com {@code hidden}, fora da vista dos jogadores (ninguém a menos de 4
 * blocos, e ninguém olhando para ele com linha de visada livre até {@code seen_range}, padrão 20 blocos). Sem lugar, tenta de novo em 10 s.
 */
public final class HarvestWorld extends SavedData {
    private static final String NAME = "oldstories_harvest";
    private static final int ATTEMPTS = 40;
    private static final int RETRY_TICKS = 200;
    private static final double REACH = 4.5;
    private static final double EYE = 1.62;

    private record Pending(long anchor, ResourceLocation block, long due) {}

    private final Map<Long, Long> anchorOf = new HashMap<>();
    private final Map<Long, Long> veinOf = new HashMap<>();
    private final List<Pending> pending = new ArrayList<>();
    /** Pedaços do mapa que o {@link HarvestSky} já olhou, e as âncoras que ele pôs. */
    private final java.util.Set<Long> sown = new java.util.HashSet<>();
    private final Map<Long, ResourceLocation> fallen = new HashMap<>();

    public static HarvestWorld get(ServerLevel level) {
        return level.getDataStorage().computeIfAbsent(new SavedData.Factory<>(HarvestWorld::new, HarvestWorld::load), NAME);
    }

    // ------------------------------------------------------------------ pontos que caem do céu

    boolean isSown(int chunkX, int chunkZ) {
        return sown.contains(net.minecraft.world.level.ChunkPos.asLong(chunkX, chunkZ));
    }

    void sow(int chunkX, int chunkZ) {
        sown.add(net.minecraft.world.level.ChunkPos.asLong(chunkX, chunkZ));
        setDirty();
    }

    /** O chunk acabou de ser gerado (mundo novo, ou refeito em cima da pasta {@code data} de antes): o que se sabia dele não vale mais. */
    void renewed(int chunkX, int chunkZ) {
        boolean known = sown.remove(net.minecraft.world.level.ChunkPos.asLong(chunkX, chunkZ));
        if (fallen.keySet().removeIf(at -> BlockPos.getX(at) >> 4 == chunkX && BlockPos.getZ(at) >> 4 == chunkZ) || known) {
            setDirty();
        }
    }

    /** O mapa foi refeito: tudo será olhado de novo. */
    void resow() {
        sown.clear();
        fallen.clear();
        setDirty();
    }

    void fell(BlockPos pos, ResourceLocation block) {
        fallen.put(pos.asLong(), block);
        setDirty();
    }

    boolean fellNear(BlockPos pos, ResourceLocation block, int spacing) {
        return fallen.entrySet().stream().anyMatch(e -> {
            BlockPos other = BlockPos.of(e.getKey());
            long dx = other.getX() - pos.getX(), dz = other.getZ() - pos.getZ();
            return e.getValue().equals(block) && dx * dx + dz * dz < (long) spacing * spacing;
        });
    }

    List<BlockPos> fallen() {
        return fallen.keySet().stream().map(BlockPos::of).toList();
    }

    // ------------------------------------------------------------------ ciclo de vida de um ponto

    /** Na coleta, antes de remover o bloco: devolve a âncora do ponto e apaga o veio que ele acendeu. */
    public BlockPos release(ServerLevel level, BlockPos pos) {
        long key = pos.asLong();
        Long anchor = anchorOf.remove(key);
        unlight(level, key);
        setDirty();
        return anchor == null ? pos : BlockPos.of(anchor);
    }

    /** O ponto saiu do mundo sem coleta (criativo, comando): esquece, sem renascer. */
    public void forget(ServerLevel level, BlockPos pos) {
        long key = pos.asLong();
        if (anchorOf.remove(key) != null | veinOf.containsKey(key)) {
            unlight(level, key);
            setDirty();
        }
    }

    public void schedule(ServerLevel level, BlockPos anchor, Block block, HarvestNode.Respawn rule) {
        int span = Math.max(0, rule.delayMax() - rule.delayMin());
        long due = level.getGameTime() + rule.delayMin() + (span > 0 ? level.random.nextInt(span + 1) : 0);
        pending.add(new Pending(anchor.asLong(), BuiltInRegistries.BLOCK.getKey(block), due));
        setDirty();
    }

    /** Chamado a cada segundo por dimensão (HarvestEvents). */
    public void tick(ServerLevel level) {
        if (pending.isEmpty()) {
            return;
        }
        long now = level.getGameTime();
        List<Pending> retry = new ArrayList<>();
        for (Iterator<Pending> it = pending.iterator(); it.hasNext(); ) {
            Pending p = it.next();
            BlockPos anchor = BlockPos.of(p.anchor());
            if (p.due() > now || !level.isLoaded(anchor)) {
                continue;
            }
            it.remove();
            setDirty();
            Block block = BuiltInRegistries.BLOCK.get(p.block());
            HarvestNode node = block instanceof HarvestNodeBlock ? HarvestNode.forBlock(block) : null;
            if (node == null) {
                OldStories.LOGGER.warn("Renascimento de {} em {} descartado: bloco ou regra não existem mais", p.block(), anchor);
                continue;
            }
            if (!spawn(level, anchor, (HarvestNodeBlock) block, node)) {
                retry.add(new Pending(p.anchor(), p.block(), now + RETRY_TICKS));
            }
        }
        pending.addAll(retry);
    }

    // ------------------------------------------------------------------ renascimento

    private boolean spawn(ServerLevel level, BlockPos anchor, HarvestNodeBlock block, HarvestNode node) {
        HarvestNode.Respawn rule = node.respawn();
        RandomSource random = level.random;
        int r = rule.radius();
        for (int attempt = 0; attempt < ATTEMPTS; attempt++) {
            int dx = random.nextInt(2 * r + 1) - r;
            int dy = random.nextInt(2 * r + 1) - r;
            int dz = random.nextInt(2 * r + 1) - r;
            if (dx * dx + dy * dy + dz * dz > r * r) {
                continue;
            }
            BlockPos p = anchor.offset(dx, dy, dz);
            if (!level.isLoaded(p) || !isFree(level, p) || RegionManager.allowsBuild(level, p)) {
                continue;
            }
            BlockState state = orient(level, p, block, rule, random);
            if (state == null || !fits(level, p, block, state) || !reachable(level, p, block.partPositions(p, state))
                    || (rule.hidden() && seen(level, p, block.partPositions(p, state), rule.seenRange()))) {
                continue;
            }
            level.setBlock(p, state, Block.UPDATE_ALL);
            long key = p.asLong();
            if (!p.equals(anchor)) {
                anchorOf.put(key, anchor.asLong());
            }
            rule.vein().ifPresent(vein -> light(level, p, vein, rule.veinRadius()));
            int grow = node.growTicks(0);
            if (grow > 0) {
                level.scheduleTick(p, block, grow);
            }
            setDirty();
            return true;
        }
        return false;
    }

    /**
     * Ponto grande: todas as casas livres, fora de região de construção, ninguém dentro delas, e a camada
     * encostada no hospedeiro inteira apoiada (nada de drusa colossal pendurada na beira de um buraco). Ponto pequeno sempre cabe.
     */
    private static boolean fits(ServerLevel level, BlockPos p, HarvestNodeBlock block, BlockState state) {
        if (!block.multiblock()) {
            return true;
        }
        if (!block.cellsFree(level, p, state)) {
            return false;
        }
        Direction toHost = switch (state.getValue(HarvestNodeBlock.FACE)) {
            case FLOOR -> Direction.DOWN;
            case CEILING -> Direction.UP;
            case WALL -> state.getValue(HarvestNodeBlock.FACING).getOpposite();
        };
        for (BlockPos q : block.partPositions(p, state)) {
            if (!level.isLoaded(q) || RegionManager.allowsBuild(level, q)
                    || !level.getEntitiesOfClass(LivingEntity.class, new AABB(q)).isEmpty()) {
                return false;
            }
            BlockPos d = q.subtract(p);
            boolean againstHost = toHost.getAxis().choose(d.getX(), d.getY(), d.getZ()) == 0;
            BlockPos h = q.relative(toHost);
            if (againstHost && !level.getBlockState(h).isFaceSturdy(level, h, toHost.getOpposite())) {
                return false;
            }
        }
        return true;
    }

    static boolean isFree(ServerLevel level, BlockPos p) {
        BlockState s = level.getBlockState(p);
        return s.isAir() || (s.canBeReplaced() && s.getFluidState().isEmpty());
    }

    /** Escolhe face e direção pelo hospedeiro em volta; null se nenhuma face permitida tem hospedeiro. */
    private static BlockState orient(ServerLevel level, BlockPos p, HarvestNodeBlock block, HarvestNode.Respawn rule,
                                     RandomSource random) {
        List<String> faces = new ArrayList<>(rule.faces());
        java.util.Collections.shuffle(faces, new java.util.Random(random.nextLong()));
        for (String face : faces) {
            switch (face) {
                case "floor" -> {
                    if (host(level, p, Direction.DOWN, rule)) {
                        return block.placed(AttachFace.FLOOR, Direction.Plane.HORIZONTAL.getRandomDirection(random));
                    }
                }
                case "ceiling" -> {
                    if (host(level, p, Direction.UP, rule)) {
                        return block.placed(AttachFace.CEILING, Direction.Plane.HORIZONTAL.getRandomDirection(random));
                    }
                }
                case "wall" -> {
                    int start = random.nextInt(4);
                    for (int i = 0; i < 4; i++) {
                        Direction d = Direction.from2DDataValue(start + i);
                        if (host(level, p, d, rule)) {
                            return block.placed(AttachFace.WALL, d.getOpposite());   // aponta para longe da parede
                        }
                    }
                }
                default -> { }
            }
        }
        return null;
    }

    private static boolean host(ServerLevel level, BlockPos p, Direction towardHost, HarvestNode.Respawn rule) {
        BlockPos h = p.relative(towardHost);
        BlockState s = level.getBlockState(h);
        return rule.acceptsHost(s) && s.isFaceSturdy(level, h, towardHost.getOpposite());
    }

    /** Existe um lugar de pé perto de onde o jogador alcança o ponto, sem nada no meio. */
    static boolean reachable(ServerLevel level, BlockPos p, List<BlockPos> parts) {
        Vec3 target = Vec3.atCenterOf(p);
        for (int dy = -4; dy <= 1; dy++) {
            for (int dx = -3; dx <= 3; dx++) {
                for (int dz = -3; dz <= 3; dz++) {
                    BlockPos feet = p.offset(dx, dy, dz);
                    if (feet.equals(p) || parts.contains(feet) || parts.contains(feet.above())
                            || !standable(level, feet)) {
                        continue;
                    }
                    Vec3 eye = new Vec3(feet.getX() + 0.5, feet.getY() + EYE, feet.getZ() + 0.5);
                    if (eye.distanceTo(target) <= REACH && clear(level, eye, target, p)) {
                        return true;
                    }
                }
            }
        }
        return false;
    }

    private static boolean standable(ServerLevel level, BlockPos feet) {
        BlockPos below = feet.below();
        return level.getBlockState(below).isFaceSturdy(level, below, Direction.UP)
                && level.getBlockState(feet).getCollisionShape(level, feet).isEmpty()
                && level.getBlockState(feet.above()).getCollisionShape(level, feet.above()).isEmpty();
    }

    private static boolean clear(ServerLevel level, Vec3 from, Vec3 to, BlockPos target) {
        BlockHitResult hit = level.clip(new ClipContext(from, to, ClipContext.Block.COLLIDER, ClipContext.Fluid.NONE,
                CollisionContext.empty()));
        return hit.getType() == HitResult.Type.MISS || hit.getBlockPos().equals(target);
    }

    /** A regra de vista vale para o centro e para cada casa de parte: nada de uma drusa grande brotar na cara. */
    private static boolean seen(ServerLevel level, BlockPos p, List<BlockPos> parts, int range) {
        return seen(level, p, range) || parts.stream().anyMatch(q -> seen(level, q, range));
    }

    /** Algum jogador perto demais, ou olhando para o lugar com a vista livre. */
    private static boolean seen(ServerLevel level, BlockPos p, int range) {
        Vec3 c = Vec3.atCenterOf(p);
        for (ServerPlayer player : level.players()) {
            if (player.isSpectator()) {
                continue;
            }
            Vec3 eye = player.getEyePosition();
            double d = eye.distanceTo(c);
            if (d < 4.0) {
                return true;
            }
            if (d > range || player.getViewVector(1.0F).dot(c.subtract(eye).normalize()) < 0.35) {
                continue;
            }
            if (clear(level, eye, c, p)) {
                return true;
            }
        }
        return false;
    }

    // ------------------------------------------------------------------ veio aceso

    private void light(ServerLevel level, BlockPos node, ResourceLocation veinId, int radius) {
        Block vein = BuiltInRegistries.BLOCK.get(veinId);
        if (!(vein instanceof VeinRockBlock)) {
            return;
        }
        BlockPos best = null;
        double bestDist = Double.MAX_VALUE;
        for (BlockPos q : BlockPos.betweenClosed(node.offset(-radius, -radius, -radius), node.offset(radius, radius, radius))) {
            BlockState s = level.getBlockState(q);
            if (s.is(vein) && !s.getValue(VeinRockBlock.LIT)) {
                double d = q.distSqr(node);
                if (d < bestDist) {
                    bestDist = d;
                    best = q.immutable();
                }
            }
        }
        if (best != null) {
            level.setBlock(best, level.getBlockState(best).setValue(VeinRockBlock.LIT, true), Block.UPDATE_ALL);
            veinOf.put(node.asLong(), best.asLong());
        }
    }

    private void unlight(ServerLevel level, long nodeKey) {
        Long v = veinOf.remove(nodeKey);
        if (v == null || veinOf.containsValue(v)) {
            return;
        }
        BlockPos vp = BlockPos.of(v);
        BlockState s = level.getBlockState(vp);
        if (s.getBlock() instanceof VeinRockBlock && s.getValue(VeinRockBlock.LIT)) {
            level.setBlock(vp, s.setValue(VeinRockBlock.LIT, false), Block.UPDATE_ALL);
        }
    }

    // ------------------------------------------------------------------ disco

    @Override
    public CompoundTag save(CompoundTag tag, HolderLookup.Provider registries) {
        ListTag nodes = new ListTag();
        java.util.Set<Long> keys = new java.util.HashSet<>(anchorOf.keySet());
        keys.addAll(veinOf.keySet());
        for (long k : keys) {
            CompoundTag n = new CompoundTag();
            n.putLong("pos", k);
            if (anchorOf.containsKey(k)) {
                n.putLong("anchor", anchorOf.get(k));
            }
            if (veinOf.containsKey(k)) {
                n.putLong("vein", veinOf.get(k));
            }
            nodes.add(n);
        }
        tag.put("nodes", nodes);
        ListTag list = new ListTag();
        for (Pending p : pending) {
            CompoundTag n = new CompoundTag();
            n.putLong("anchor", p.anchor());
            n.putString("block", p.block().toString());
            n.putLong("due", p.due());
            list.add(n);
        }
        tag.put("pending", list);
        tag.putLongArray("sown", sown.stream().mapToLong(Long::longValue).toArray());
        ListTag sky = new ListTag();
        fallen.forEach((at, block) -> {
            CompoundTag n = new CompoundTag();
            n.putLong("pos", at);
            n.putString("block", block.toString());
            sky.add(n);
        });
        tag.put("sky", sky);
        return tag;
    }

    private static HarvestWorld load(CompoundTag tag, HolderLookup.Provider registries) {
        HarvestWorld w = new HarvestWorld();
        for (Tag t : tag.getList("nodes", Tag.TAG_COMPOUND)) {
            CompoundTag n = (CompoundTag) t;
            long k = n.getLong("pos");
            if (n.contains("anchor")) {
                w.anchorOf.put(k, n.getLong("anchor"));
            }
            if (n.contains("vein")) {
                w.veinOf.put(k, n.getLong("vein"));
            }
        }
        for (Tag t : tag.getList("pending", Tag.TAG_COMPOUND)) {
            CompoundTag n = (CompoundTag) t;
            ResourceLocation block = ResourceLocation.tryParse(n.getString("block"));
            if (block != null) {
                w.pending.add(new Pending(n.getLong("anchor"), block, n.getLong("due")));
            }
        }
        for (long chunk : tag.getLongArray("sown")) {
            w.sown.add(chunk);
        }
        for (Tag t : tag.getList("sky", Tag.TAG_COMPOUND)) {
            CompoundTag n = (CompoundTag) t;
            ResourceLocation block = ResourceLocation.tryParse(n.getString("block"));
            if (block != null) {
                w.fallen.put(n.getLong("pos"), block);
            }
        }
        return w;
    }
}
