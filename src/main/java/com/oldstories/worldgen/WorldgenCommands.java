package com.oldstories.worldgen;

import java.io.IOException;
import java.io.Reader;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;

import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import com.mojang.brigadier.arguments.IntegerArgumentType;
import com.mojang.brigadier.arguments.StringArgumentType;
import com.mojang.brigadier.builder.LiteralArgumentBuilder;

import net.minecraft.ChatFormatting;
import net.minecraft.commands.CommandSourceStack;
import net.minecraft.commands.Commands;
import net.minecraft.core.BlockPos;
import net.minecraft.network.chat.ClickEvent;
import net.minecraft.network.chat.Component;
import net.minecraft.network.chat.HoverEvent;
import net.minecraft.network.chat.MutableComponent;
import net.minecraft.network.chat.Style;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.levelgen.Heightmap;

/**
 * Comandos do gerador de mundo (GM):
 *   /oldstories wg onde    o que o pacote diz sobre onde você está (lugar, lote, estrada, rio, câmara, túnel,
 *                          província de minério), com botão de copiar
 *   /oldstories wg check   confere altura e bioma com golden.json e o vão (câmaras, túneis, cavernas) com
 *                          golden_caves.json e as ilhas voadoras com golden_sky.json (Python e Java iguais?)
 *   /oldstories wg anotar [raio]   marca os chunks em volta como editados à mão (ver HandEdits)
 *   /oldstories wg gerar cx,cz ... gera esses chunks até o fim (usado pela ferramenta)
 */
public final class WorldgenCommands {
    private WorldgenCommands() {}

    private static final int GM_PERMISSION = 2;

    public static LiteralArgumentBuilder<CommandSourceStack> wg() {
        return Commands.literal("wg")
                .requires(source -> source.hasPermission(GM_PERMISSION))
                .then(Commands.literal("onde").executes(ctx -> where(ctx.getSource())))
                .then(Commands.literal("check").executes(ctx -> check(ctx.getSource())))
                .then(Commands.literal("anotar")
                        .executes(ctx -> note(ctx.getSource(), 2))
                        .then(Commands.argument("raio", IntegerArgumentType.integer(0, 32))
                                .executes(ctx -> note(ctx.getSource(), IntegerArgumentType.getInteger(ctx, "raio")))))
                .then(Commands.literal("gerar").then(Commands.argument("chunks", StringArgumentType.greedyString())
                        .executes(ctx -> generate(ctx.getSource(), StringArgumentType.getString(ctx, "chunks")))));
    }

    private static int note(CommandSourceStack source, int radius) {
        int n = HandEdits.area(source.getLevel(), new ChunkPos(BlockPos.containing(source.getPosition())), radius);
        if (n == 0) {
            source.sendFailure(Component.literal("Só dá para anotar no mapa principal."));
            return 0;
        }
        source.sendSuccess(() -> Component.literal(n + " chunk(s) em volta anotados como editados à mão."), false);
        return n;
    }

    /** Gera (ou carrega) os chunks "cx,cz cx,cz ..." até o fim. É o que faz o mundo-gabarito do mesa recolher. */
    private static int generate(CommandSourceStack source, String chunks) {
        int n = 0;
        for (String c : chunks.trim().split("\\s+")) {
            String[] xz = c.split(",");
            try {
                source.getLevel().getChunk(Integer.parseInt(xz[0]), Integer.parseInt(xz[1]));
            } catch (RuntimeException e) {
                source.sendFailure(Component.literal("Chunk inválido: " + c));
                return n;
            }
            n++;
        }
        int total = n;
        source.sendSuccess(() -> Component.literal("gerados " + total), false);
        return n;
    }

    private static int where(CommandSourceStack source) {
        WorldData d = WorldData.get();
        if (!d.present) {
            source.sendFailure(Component.literal("Este mundo não tem pacote de mundo (oldstories/worldgen)."));
            return 0;
        }
        BlockPos p = BlockPos.containing(source.getPosition());
        int x = p.getX(), z = p.getZ();
        RegionVectors rv = d.region(x, z);
        StringBuilder sb = new StringBuilder();
        sb.append("mundo ").append(d.id).append(" | r.").append(Math.floorDiv(x, d.region)).append('.')
                .append(Math.floorDiv(z, d.region)).append(" | ").append(x).append(' ').append(p.getY()).append(' ').append(z);
        int bi = d.biomeIndex(x, z);
        if (bi >= 0 && bi < d.biomeIds.size()) sb.append(" | bioma ").append(d.biomeIds.get(bi));

        for (RegionVectors.Piece piece : rv.pieces()) {
            if (piece.containsColumn(x, z)) sb.append(" | peça ").append(piece.id()).append(" (").append(piece.template()).append(')');
        }
        for (RegionVectors.Pad pad : rv.pads()) {
            if (x >= pad.x0() && x <= pad.x1() && z >= pad.z0() && z <= pad.z1()) sb.append(" | lote ").append(pad.id());
        }
        double[] out = new double[3];
        for (RegionVectors.Road r : rv.roads()) {
            Geom.polylineNearest(x + 0.5, z + 0.5, r.xs(), r.zs(), out);
            if (out[0] < r.width() / 2 + 3) {
                sb.append(" | estrada ").append(r.id()).append(" trecho ").append((int) out[2]);
                if (r.bridge((int) out[2])) sb.append(" (ponte)");
            }
        }
        for (RegionVectors.River r : rv.rivers()) {
            Geom.polylineNearest(x + 0.5, z + 0.5, r.xs(), r.zs(), out);
            if (out[0] < r.width() / 2 + TerrainModel.RIVER_BANK) {
                sb.append(" | rio ").append(r.id()).append(" trecho ").append((int) out[2])
                        .append(" nível ").append(r.levels()[(int) out[2]]);
            }
        }
        for (RegionVectors.Lake l : rv.lakes()) {
            if (Geom.pointInPolygon(x + 0.5, z + 0.5, l.xs(), l.zs())) sb.append(" | lago ").append(l.id());
        }
        for (RegionVectors.Chamber c : rv.chambers()) {
            if (c.touchesColumn(x, z)) sb.append(" | câmara ").append(c.id()).append(" piso ").append(c.floor());
        }
        for (RegionVectors.Tunnel t : rv.tunnels()) {
            if (t.xs().length < 2) continue;
            Geom.polylineNearest(x + 0.5, z + 0.5, t.xs(), t.zs(), out);
            if (out[0] < t.width() / 2) sb.append(" | túnel ").append(t.id());
        }
        for (RegionVectors.Abyss a : rv.abysses()) {
            if (a.inBox(x + 0.5, z + 0.5) && Geom.pointInPolygon(x + 0.5, z + 0.5, a.xs(), a.zs())) {
                sb.append(" | abismo ").append(a.id());
            }
        }
        for (RegionVectors.Island i : rv.islands()) {
            if (i.touchesColumn(x, z)) {
                double ex = (x + 0.5 - i.cx()) / i.rx(), ez = (z + 0.5 - i.cz()) / i.rz();
                if (ex * ex + ez * ez < 1.0) sb.append(" | ilha voadora ").append(i.id());
            }
        }
        int province = d.oreProvince(x, z);
        if (province >= 0) sb.append(" | minério: província ").append(province);
        if (CaveModel.carved(d, x, p.getY(), z)) sb.append(" | no vão");
        double h = TerrainModel.height(d, x, z);
        int actual = source.getLevel().getHeight(Heightmap.Types.OCEAN_FLOOR, x, z);
        sb.append(String.format(" | chão pacote %.1f, jogo %d", h - 1, actual - 1));

        String text = sb.toString();
        MutableComponent msg = Component.literal(text).withStyle(Style.EMPTY
                .withClickEvent(new ClickEvent(ClickEvent.Action.COPY_TO_CLIPBOARD, text))
                .withHoverEvent(new HoverEvent(HoverEvent.Action.SHOW_TEXT, Component.literal("Clique para copiar"))));
        source.sendSuccess(() -> msg, false);
        source.sendSuccess(() -> Component.literal("[copiar]").withStyle(ChatFormatting.AQUA).withStyle(Style.EMPTY
                .withClickEvent(new ClickEvent(ClickEvent.Action.COPY_TO_CLIPBOARD, text))), false);
        return 1;
    }

    private static int check(CommandSourceStack source) {
        WorldData d = WorldData.get();
        if (!d.present) {
            source.sendFailure(Component.literal("Este mundo não tem pacote de mundo."));
            return 0;
        }
        Path golden = d.dir.resolve("golden.json");
        if (!Files.isRegularFile(golden)) {
            source.sendFailure(Component.literal("golden.json não encontrado no pacote."));
            return 0;
        }
        int total = 0, bad = 0, badBiome = 0;
        double worst = 0;
        String biomeAt = "-";
        String worstAt = "-";
        try (Reader r = Files.newBufferedReader(golden, StandardCharsets.UTF_8)) {
            for (JsonElement e : JsonParser.parseReader(r).getAsJsonArray()) {
                JsonObject o = e.getAsJsonObject();
                int x = o.get("x").getAsInt(), z = o.get("z").getAsInt();
                double diff = Math.abs(TerrainModel.height(d, x, z) - o.get("h").getAsDouble());
                total++;
                if (diff > 0.01) bad++;
                if (o.has("b") && d.biomeIndex(x, z) != o.get("b").getAsInt()) {
                    badBiome++;
                    biomeAt = x + " " + z;
                }
                if (diff > worst) {
                    worst = diff;
                    worstAt = x + " " + z;
                }
            }
        } catch (IOException | RuntimeException ex) {
            source.sendFailure(Component.literal("golden.json ilegível: " + ex));
            return 0;
        }
        // vão: câmaras, túneis e cavernas (golden_caves.json)
        int caveTotal = 0, caveBad = 0;
        String caveAt = "-";
        Path goldenCaves = d.dir.resolve("golden_caves.json");
        if (Files.isRegularFile(goldenCaves)) {
            try (Reader r = Files.newBufferedReader(goldenCaves, StandardCharsets.UTF_8)) {
                for (JsonElement e : JsonParser.parseReader(r).getAsJsonArray()) {
                    JsonObject o = e.getAsJsonObject();
                    int x = o.get("x").getAsInt(), y = o.get("y").getAsInt(), z = o.get("z").getAsInt();
                    boolean want = o.get("a").getAsInt() != 0;
                    caveTotal++;
                    if (CaveModel.carved(d, x, y, z) != want) {
                        caveBad++;
                        caveAt = x + " " + y + " " + z;
                    }
                }
            } catch (IOException | RuntimeException ex) {
                source.sendFailure(Component.literal("golden_caves.json ilegível: " + ex));
                return 0;
            }
        }
        // ilhas voadoras (golden_sky.json, W7)
        int skyTotal = 0, skyBad = 0;
        String skyAt = "-";
        Path goldenSky = d.dir.resolve("golden_sky.json");
        if (Files.isRegularFile(goldenSky)) {
            try (Reader r = Files.newBufferedReader(goldenSky, StandardCharsets.UTF_8)) {
                for (JsonElement e : JsonParser.parseReader(r).getAsJsonArray()) {
                    JsonObject o = e.getAsJsonObject();
                    int x = o.get("x").getAsInt(), y = o.get("y").getAsInt(), z = o.get("z").getAsInt();
                    boolean want = o.get("s").getAsInt() != 0;
                    skyTotal++;
                    if (SkyModel.solid(d, x, y, z) != want) {
                        skyBad++;
                        skyAt = x + " " + y + " " + z;
                    }
                }
            } catch (IOException | RuntimeException ex) {
                source.sendFailure(Component.literal("golden_sky.json ilegível: " + ex));
                return 0;
            }
        }
        String msg = String.format("golden: %d pontos, %d alturas diferentes (> 0.01), maior diferença %.4f em %s; "
                + "%d biomas diferentes (ex.: %s); vão: %d blocos, %d diferentes (ex.: %s); ilhas: %d blocos, "
                + "%d diferentes (ex.: %s)", total, bad, worst, worstAt,
                badBiome, biomeAt, caveTotal, caveBad, caveAt, skyTotal, skyBad, skyAt);
        int ok = bad == 0 && badBiome == 0 && caveBad == 0 && skyBad == 0 ? 1 : 0;
        source.sendSuccess(() -> Component.literal(msg).withStyle(ok == 1 ? ChatFormatting.GREEN : ChatFormatting.RED), false);
        return ok;
    }
}
