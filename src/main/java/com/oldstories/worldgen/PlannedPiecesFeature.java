package com.oldstories.worldgen;

import java.nio.file.Files;
import java.nio.file.Path;
import java.util.Optional;

import com.mojang.serialization.Codec;
import com.oldstories.OldStories;
import com.oldstories.entity.NpcEntity;
import com.oldstories.registry.ModEntities;

import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.Registries;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.nbt.NbtAccounter;
import net.minecraft.nbt.NbtIo;
import net.minecraft.nbt.NbtUtils;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.util.RandomSource;
import net.minecraft.util.datafix.DataFixTypes;
import net.minecraft.util.datafix.DataFixers;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.WorldGenLevel;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.levelgen.feature.Feature;
import net.minecraft.world.level.levelgen.feature.FeaturePlaceContext;
import net.minecraft.world.level.levelgen.feature.configurations.NoneFeatureConfiguration;
import net.minecraft.world.level.levelgen.structure.BoundingBox;
import net.minecraft.world.level.levelgen.structure.templatesystem.LiquidSettings;
import net.minecraft.world.level.levelgen.structure.templatesystem.StructurePlaceSettings;
import net.minecraft.world.level.levelgen.structure.templatesystem.StructureTemplate;

/**
 * Coloca as construções do pacote (templates .nbt), cada chunk colocando só o pedaço que cai dentro dele.
 * Assim uma construção pode ter qualquer tamanho e cruzar quantas bordas de chunk quiser.
 * Formas de bloco (escadas, vidraças, cercas) já vêm resolvidas no .nbt; nada é recalculado aqui.
 * Depois das peças, cria os NPCs do pacote cuja posição cai neste chunk (cada NPC nasce uma vez só,
 * no chunk dele; regenerar a região apaga o arquivo de entidades e cria de novo).
 */
public final class PlannedPiecesFeature extends Feature<NoneFeatureConfiguration> {

    public PlannedPiecesFeature(Codec<NoneFeatureConfiguration> codec) {
        super(codec);
    }

    @Override
    public boolean place(FeaturePlaceContext<NoneFeatureConfiguration> ctx) {
        WorldGenLevel level = ctx.level();
        ChunkPos cp = new ChunkPos(ctx.origin());
        WorldData d = WorldData.get();
        RegionVectors rv = d.region(cp.getMinBlockX(), cp.getMinBlockZ());
        if (rv.pieces().isEmpty() && rv.npcs().isEmpty()) return false;

        boolean placed = placePieces(ctx, false);
        for (RegionVectors.Npc n : rv.npcs()) {
            int bx = (int) Math.floor(n.x()), bz = (int) Math.floor(n.z());
            if (bx < cp.getMinBlockX() || bx > cp.getMaxBlockX() || bz < cp.getMinBlockZ() || bz > cp.getMaxBlockZ()) continue;
            ResourceLocation id = ResourceLocation.tryParse(n.npc());
            if (id == null) {
                OldStories.LOGGER.error("NPC com id inválido no pacote: {}", n.npc());
                continue;
            }
            NpcEntity npc = ModEntities.NPC.get().create(level.getLevel());
            if (npc == null) continue;
            npc.moveTo(n.x(), n.y(), n.z(), n.yaw(), 0F);
            npc.setYHeadRot(n.yaw());
            npc.setYBodyRot(n.yaw());
            npc.setNpcId(id);
            npc.setPersistenceRequired();
            level.addFreshEntity(npc);
            placed = true;
        }
        return placed;
    }

    /** Coloca neste chunk as peças da ferramenta (manual = false) ou as da camada manual (manual = true). */
    static boolean placePieces(FeaturePlaceContext<NoneFeatureConfiguration> ctx, boolean manual) {
        WorldGenLevel level = ctx.level();
        ChunkPos cp = new ChunkPos(ctx.origin());
        WorldData d = WorldData.get();
        BoundingBox chunkBox = new BoundingBox(cp.getMinBlockX(), level.getMinBuildHeight(), cp.getMinBlockZ(),
                cp.getMaxBlockX(), level.getMaxBuildHeight() - 1, cp.getMaxBlockZ());
        boolean placed = false;
        for (RegionVectors.Piece p : d.region(cp.getMinBlockX(), cp.getMinBlockZ()).pieces()) {
            if (p.manual() != manual) continue;
            if (!p.overlaps(cp.getMinBlockX(), cp.getMinBlockZ(), cp.getMaxBlockX(), cp.getMaxBlockZ())) continue;
            StructureTemplate t = template(d, level, p.template());
            if (t == null) continue;
            StructurePlaceSettings settings = new StructurePlaceSettings()
                    .setBoundingBox(chunkBox)
                    .setKnownShape(true)
                    .setIgnoreEntities(!manual);
            // o que foi recolhido já vem com a água no lugar: bloco seco dentro d'água continua seco
            if (manual) settings.setLiquidSettings(LiquidSettings.IGNORE_WATERLOGGING);
            BlockPos origin = new BlockPos(p.x(), p.y(), p.z());
            RandomSource random = RandomSource.create(p.id().hashCode());
            placed |= t.placeInWorld(level, origin, origin, settings, random, Block.UPDATE_CLIENTS);
        }
        return placed;
    }

    @SuppressWarnings("unchecked")
    private static StructureTemplate template(WorldData d, WorldGenLevel level, String name) {
        Object cached = d.templateCache.computeIfAbsent(name, n -> load(d, level, n));
        return ((Optional<StructureTemplate>) cached).orElse(null);
    }

    private static Optional<StructureTemplate> load(WorldData d, WorldGenLevel level, String name) {
        Path path = d.templatePath(name);
        if (path == null || !Files.isRegularFile(path)) {
            OldStories.LOGGER.error("Template {} não existe no pacote de mundo", name);
            return Optional.empty();
        }
        try {
            CompoundTag tag = NbtIo.readCompressed(path, NbtAccounter.unlimitedHeap());
            int version = NbtUtils.getDataVersion(tag, 500);
            tag = DataFixTypes.STRUCTURE.updateToCurrentVersion(DataFixers.getDataFixer(), tag, version);
            StructureTemplate t = new StructureTemplate();
            t.load(level.holderLookup(Registries.BLOCK), tag);
            return Optional.of(t);
        } catch (Exception e) {
            OldStories.LOGGER.error("Template {} ilegível: {}", name, e.toString());
            return Optional.empty();
        }
    }
}
