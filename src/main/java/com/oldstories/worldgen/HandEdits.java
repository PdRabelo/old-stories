package com.oldstories.worldgen;

import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardOpenOption;
import java.util.LinkedHashSet;
import java.util.Set;

import com.oldstories.OldStories;
import com.oldstories.lab.Lab;
import com.oldstories.zone.RegionEvents;
import com.oldstories.zone.RegionManager;

import net.minecraft.commands.CommandSourceStack;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.LevelAccessor;
import net.minecraft.world.level.storage.LevelResource;
import net.neoforged.bus.api.EventPriority;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.neoforge.common.util.TriState;
import net.neoforged.neoforge.event.CommandEvent;
import net.neoforged.neoforge.event.entity.player.AttackEntityEvent;
import net.neoforged.neoforge.event.entity.player.PlayerInteractEvent;
import net.neoforged.neoforge.event.level.BlockEvent;
import net.neoforged.neoforge.event.server.ServerAboutToStartEvent;
import net.neoforged.neoforge.event.server.ServerStoppedEvent;
import net.neoforged.neoforge.event.tick.ServerTickEvent;

/**
 * Diário do que foi feito à mão no mapa (docs/MUNDO_METODO.md, seção 4). A ferramenta apaga e gera de novo as áreas
 * que mudaram; este arquivo é o que diz a ela onde há trabalho de alguém, para não apagar sem recolher antes.
 *
 * <p>{@code <mundo>/oldstories/manual/diario.txt}, uma linha por posição, só do overworld:
 * {@code b x y z} (bloco posto, tirado ou mexido), {@code a cx cz} (chunk inteiro a conferir: comando que muda blocos
 * sem passar pelos eventos, como /fill ou WorldEdit). Só cresce; quem limpa é o {@code mesa recolher}.
 */
public final class HandEdits {
    private HandEdits() {}

    /** Chunks em volta de quem usou um comando que muda blocos. */
    private static final int COMMAND_RADIUS = 3;
    private static final Set<String> BLOCK_COMMANDS = Set.of("fill", "setblock", "clone", "place", "summon");

    private static final Set<String> PENDING = new LinkedHashSet<>();
    /** O que já foi anotado nesta sessão, para o arquivo não repetir a mesma posição. */
    private static final Set<String> WRITTEN = new LinkedHashSet<>();
    private static Path file;

    @SubscribeEvent
    public static void onAboutToStart(ServerAboutToStartEvent event) {
        PENDING.clear();
        WRITTEN.clear();
        file = event.getServer().getWorldPath(LevelResource.ROOT).resolve("oldstories").resolve("manual").resolve("diario.txt");
    }

    @SubscribeEvent
    public static void onStopped(ServerStoppedEvent event) {
        flush();
        file = null;
    }

    @SubscribeEvent
    public static void onTick(ServerTickEvent.Post event) {
        if (!PENDING.isEmpty() && event.getServer().getTickCount() % 20 == 0) flush();
    }

    // LOWEST: depois da proteção do mapa (RegionEvents); o que ela cancelou não chega aqui.

    @SubscribeEvent(priority = EventPriority.LOWEST)
    public static void onBreak(BlockEvent.BreakEvent event) {
        block(event.getLevel(), event.getPos());
    }

    @SubscribeEvent(priority = EventPriority.LOWEST)
    public static void onPlace(BlockEvent.EntityPlaceEvent event) {
        if (event.getEntity() instanceof Player) block(event.getLevel(), event.getPos());
    }

    /**
     * Balde, enxada, quadro, baú: o clique de quem pode construir ali e está no criativo. De mão vazia não conta: abrir a porta
     * para passear não é obra, e cada uma travava a ferramenta com "edição não recolhida".
     */
    @SubscribeEvent(priority = EventPriority.LOWEST)
    public static void onUse(PlayerInteractEvent.RightClickBlock event) {
        if (!builder(event.getEntity(), event.getPos()) || event.getUseItem() == TriState.FALSE || event.getItemStack().isEmpty()) return;
        block(event.getLevel(), event.getPos());
        Direction face = event.getFace();
        if (face != null) block(event.getLevel(), event.getPos().relative(face));
    }

    @SubscribeEvent(priority = EventPriority.LOWEST)
    public static void onUseDecoration(PlayerInteractEvent.EntityInteractSpecific event) {
        if (RegionEvents.isDecoration(event.getTarget()) && builder(event.getEntity(), event.getPos())) {
            block(event.getLevel(), event.getTarget().blockPosition());
        }
    }

    @SubscribeEvent(priority = EventPriority.LOWEST)
    public static void onHitDecoration(AttackEntityEvent event) {
        if (RegionEvents.isDecoration(event.getTarget()) && builder(event.getEntity(), event.getTarget().blockPosition())) {
            block(event.getTarget().level(), event.getTarget().blockPosition());
        }
    }

    /** Comando que muda blocos (do jogo, ou do WorldEdit, que começa com "//"): anota os chunks em volta. */
    @SubscribeEvent(priority = EventPriority.LOWEST)
    public static void onCommand(CommandEvent event) {
        CommandSourceStack source = event.getParseResults().getContext().getSource();
        String text = event.getParseResults().getReader().getString();
        if (text.startsWith("/") && !text.startsWith("//")) text = text.substring(1);
        String root = text.split(" ", 2)[0];
        if (!(source.getEntity() instanceof ServerPlayer player) || !(root.startsWith("/") || BLOCK_COMMANDS.contains(root))) return;
        area(player.level(), player.chunkPosition(), COMMAND_RADIUS);
    }

    private static boolean builder(Player player, BlockPos pos) {
        return player.isCreative() && RegionManager.canBuild(player, pos);
    }

    private static boolean ours(LevelAccessor level) {
        return file != null && !Lab.enabled() && level instanceof Level l && !l.isClientSide() && l.dimension() == Level.OVERWORLD;
    }

    private static void block(LevelAccessor level, BlockPos pos) {
        if (ours(level)) note("b " + pos.getX() + " " + pos.getY() + " " + pos.getZ());
    }

    /** Anota os chunks num raio (em chunks). Devolve quantos, ou 0 fora do overworld. */
    public static int area(Level level, ChunkPos center, int radius) {
        if (!ours(level)) return 0;
        for (int dz = -radius; dz <= radius; dz++) {
            for (int dx = -radius; dx <= radius; dx++) note("a " + (center.x + dx) + " " + (center.z + dz));
        }
        return (2 * radius + 1) * (2 * radius + 1);
    }

    private static void note(String line) {
        if (!WRITTEN.contains(line)) PENDING.add(line);
    }

    private static void flush() {
        if (file == null || PENDING.isEmpty()) return;
        try {
            Files.createDirectories(file.getParent());
            Files.writeString(file, String.join("\n", PENDING) + "\n", StandardCharsets.UTF_8,
                    StandardOpenOption.CREATE, StandardOpenOption.APPEND);
            WRITTEN.addAll(PENDING);
            PENDING.clear();
        } catch (IOException e) {
            OldStories.LOGGER.error("Não anotei as edições à mão em {}: {}", file, e.toString());
        }
    }
}
