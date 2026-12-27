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
 */
final class PhotoRunner {
    private PhotoRunner() {}

    private static JsonObject pending;

    static Path dir() {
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
                if (pending.has("olhar")) {
                    var at = pending.getAsJsonArray("olhar");
                    player.lookAt(EntityAnchorArgument.Anchor.EYES,
                            new Vec3(at.get(0).getAsDouble(), at.get(1).getAsDouble(), at.get(2).getAsDouble()));
                    player.xRotO = player.getXRot();
                    player.yRotO = player.getYRot();
                }
            }
        } catch (IOException | RuntimeException e) {
            OldStories.LOGGER.error("lab: a foto falhou", e);
            pending = null;
        }
    }
}
