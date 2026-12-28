package com.oldstories.client.lab;

import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;

import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import com.mojang.blaze3d.platform.NativeImage;
import com.oldstories.OldStories;
import com.oldstories.lab.Lab;

import net.minecraft.client.KeyMapping;
import net.minecraft.client.Minecraft;
import net.minecraft.client.Screenshot;
import net.minecraft.client.player.LocalPlayer;
import net.minecraft.commands.arguments.EntityAnchorArgument;
import net.minecraft.world.phys.Vec3;
import net.neoforged.neoforge.client.event.ClientTickEvent;
import net.neoforged.neoforge.common.NeoForge;

/**
 * O fotógrafo do laboratório ({@code python -m forge lab foto}): o cliente de laboratório entra no servidor, o Python
 * monta a cena por RCON e pede as fotos por arquivo, e isto tira cada uma do quadro que o jogador vê (com a interface:
 * o chat, as falas, a barra do chefe). Serve para conferir no jogo de verdade o que o servidor sem tela não mostra.
 *
 * <p>{@code <lab>/foto/pedir.json} = {@code {"nome": "fita_1", "olhar": [x, y, z]}}: vira o rosto para o ponto e, no
 * tick seguinte, grava {@code <lab>/foto/fita_1.png} e apaga o pedido. {@code <lab>/foto/sair}: fecha o jogo.
 *
 * <p>O fotógrafo do mundo ({@code python -m mesa foto}) usa o mesmo pedido em outra pasta
 * ({@code -Doldstories.foto.dir}) e com mais campos: {@code "limpo": true} esconde a interface e a mão, {@code "fov"}
 * muda a lente, {@code "visao"} a distância em chunks e {@code "paisagem": segundos} espera, até esse limite, a paisagem inteira aparecer. Se o limite chega
 * antes, a foto sai assim mesmo e {@code <nome>.falta} diz quantos chunks faltavam.
 */
final class PhotoRunner {
    private PhotoRunner() {}

    /** Ticks seguidos sem nada novo para desenhar antes de a paisagem contar como pronta. */
    private static final int STILL_TICKS = 30;

    private static JsonObject pending;
    private static int waited, still, lastLoaded, lastRendered, missing;

    static Path worldDir() {
        String dir = System.getProperty("oldstories.foto.dir");
        return dir == null || dir.isBlank() ? null : Path.of(dir);
    }

    static Path dir() {
        if (worldDir() != null) {
            return worldDir();
        }
        return Lab.corpoDir().resolveSibling("foto");
    }

    static void start() {
        NeoForge.EVENT_BUS.addListener(PhotoRunner::onTickPost);
        OldStories.LOGGER.info("lab: fotógrafo pronto em {}", dir());
    }

    private static void onTickPost(ClientTickEvent.Post event) {
        Minecraft mc = Minecraft.getInstance();
        LocalPlayer player = mc.player;
        if (player == null) {
            return;
        }
        try {
            if (Files.exists(dir().resolve("sair"))) {
                Files.delete(dir().resolve("sair"));
                mc.stop();
                return;
            }
            if (pending != null) {
                if (pending.has("paisagem")) {
                    hold(mc, player);
                    if (!landscapeReady(mc, player, pending.get("paisagem").getAsInt() * 20)) {
                        return;
                    }
                    if (missing > 0) {
                        Files.writeString(dir().resolve(pending.get("nome").getAsString() + ".falta"),
                                Integer.toString(missing), StandardCharsets.UTF_8);
                    }
                }
                try (NativeImage image = Screenshot.takeScreenshot(mc.getMainRenderTarget())) {
                    image.writeToFile(dir().resolve(pending.get("nome").getAsString() + ".png"));
                }
                pending = null;
                Files.deleteIfExists(dir().resolve("pedir.json"));
                return;
            }
            Path ask = dir().resolve("pedir.json");
            if (Files.exists(ask)) {
                pending = JsonParser.parseString(Files.readString(ask, StandardCharsets.UTF_8)).getAsJsonObject();
                waited = still = lastLoaded = lastRendered = 0;
                if (pending.has("limpo")) {
                    mc.options.hideGui = pending.get("limpo").getAsBoolean();
                }
                if (pending.has("fov")) {
                    mc.options.fov().set(pending.get("fov").getAsInt());
                }
                if (pending.has("visao")) {
                    mc.options.renderDistance().set(pending.get("visao").getAsInt());
                }
                look(player);
            }
        } catch (IOException | RuntimeException e) {
            OldStories.LOGGER.error("lab: a foto falhou", e);
            pending = null;
        }
    }

    private static void look(LocalPlayer player) {
        if (pending.has("olhar")) {
            var at = pending.getAsJsonArray("olhar");
            player.lookAt(EntityAnchorArgument.Anchor.EYES,
                    new Vec3(at.get(0).getAsDouble(), at.get(1).getAsDouble(), at.get(2).getAsDouble()));
            player.xRotO = player.getXRot();
            player.yRotO = player.getYRot();
        }
    }

    /** Quem usa o computador durante a espera não estraga a foto: fecha o menu, solta teclas e mouse e refaz a mira. */
    private static void hold(Minecraft mc, LocalPlayer player) {
        if (mc.screen != null) {
            mc.setScreen(null);
            still = 0;
        }
        mc.mouseHandler.releaseMouse();
        KeyMapping.releaseAll();
        look(player);
    }

    /** Todos os chunks da vista chegaram e tudo o que está nela já foi desenhado (ou o tempo acabou). */
    private static boolean landscapeReady(Minecraft mc, LocalPlayer player, int limit) {
        int loaded = mc.level.getChunkSource().getLoadedChunksCount();
        int rendered = mc.levelRenderer.countRenderedSections();
        missing = missingChunks(mc, player);
        boolean same = missing == 0 && loaded == lastLoaded && rendered == lastRendered
                && mc.levelRenderer.hasRenderedAllSections();
        still = same ? still + 1 : 0;
        lastLoaded = loaded;
        lastRendered = rendered;
        return still >= STILL_TICKS || ++waited >= limit;
    }

    private static int missingChunks(Minecraft mc, LocalPlayer player) {
        int radius = mc.options.getEffectiveRenderDistance() - 1;
        var center = player.chunkPosition();
        int count = 0;
        for (int dx = -radius; dx <= radius; dx++) {
            for (int dz = -radius; dz <= radius; dz++) {
                if (dx * dx + dz * dz <= radius * radius
                        && !mc.level.getChunkSource().hasChunk(center.x + dx, center.z + dz)) {
                    count++;
                }
            }
        }
        return count;
    }
}
