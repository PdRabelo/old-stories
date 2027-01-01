package com.oldstories.client.lab;

import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.Locale;

import com.google.gson.JsonArray;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import com.google.gson.JsonPrimitive;
import com.mojang.blaze3d.platform.NativeImage;
import com.oldstories.OldStories;
import com.oldstories.client.ClientSmithing;
import com.oldstories.client.ClientSkillState;
import com.oldstories.client.ClientSkillTree;
import com.oldstories.client.ClientTarget;
import com.oldstories.client.hud.AimHud;
import com.oldstories.client.hud.SkillBarHud;
import com.oldstories.combat.CombatMode;
import com.oldstories.lab.Lab;
import com.oldstories.player.ClassDefinition;

import net.minecraft.client.CameraType;
import net.minecraft.client.KeyMapping;
import net.minecraft.client.Minecraft;
import net.minecraft.client.Screenshot;
import net.minecraft.client.player.LocalPlayer;
import net.minecraft.commands.arguments.EntityAnchorArgument;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;
import net.neoforged.neoforge.client.event.ClientTickEvent;
import net.neoforged.neoforge.client.event.RenderFrameEvent;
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
 *
 * <p>Para conferir a câmera ({@code lab foto camera_ombro}): {@code "camera"} ({@code first_person}, {@code third_person_back},
 * {@code third_person_front}), {@code "girar": [guinada, inclinação]} em graus, pelo mesmo caminho do mouse, {@code "virar"} (o mesmo, por
 * segundo, até a foto), {@code "teclas"}
 * seguradas até o próximo pedido, {@code "clicar"} (nomes das teclas), {@code "espera"} em ticks antes da foto e
 * {@code "medir": true}, que grava {@code <nome>.json} com a câmera, os olhos, o olhar, o que está sob a mira, a tela aberta, o
 * item em uso, a barra de skills, as teclas brilhando e o verbo da tecla de usar. {@code "sem_foto": true} só grava a medida,
 * sem esperar quadros de renderização. {@code "brilhar": ticks} espera, até esse
 * limite, uma skill da barra voltar da recarga e brilhar. {@code "fechar": true} fecha a tela antes de apertar. Numa tela aberta, {@code "mouse": [x, y]}
 * põe o cursor do jogo ali (o de verdade não se mexe) e {@code "arrastar": [x, y, x2, y2]} arrasta de um ponto ao outro, na
 * escala da interface; com {@code "segurar": true}, sem soltar. {@code "clique": [x, y, botão]} clica, {@code "tecla_tela"} aperta uma
 * tecla do GLFW na tela e {@code "janela": [largura, altura]} muda o tamanho da janela, em px. {@code "digitar"} escreve um
 * texto nela. Numa tela da folha (o caderno, a loja, a conversa...), a medida traz em {@code "caderno"} onde está cada coisa
 * clicável. {@code "ferraria"} começa um mini-jogo da oficina só no cliente ({@code passada}, {@code mergulho}, {@code amolar}, {@code fim}).
 * {@code "bater": [ms, ms, ms]} dá as três batidas da bancada da bigorna com esse erro em cada uma.
 * {@code "rastro": true} grava na medida, quadro a quadro desde o pedido, [ms, x, y, x, y, graus] da caixa da oficina e da ferramenta dentro dela.
 */
final class PhotoRunner {
    private PhotoRunner() {}

    /** Ticks seguidos sem nada novo para desenhar antes de a paisagem contar como pronta. */
    private static final int STILL_TICKS = 30;

    private static JsonObject pending;
    private static int delay;
    /** Quadros desenhados desde o pedido: um engasgo do jogo roda vários ticks sem desenhar nada. */
    private static long lastFrame;
    private static int frames;
    private static final JsonArray TRACE = new JsonArray();
    private static final int MIN_FRAMES = 3;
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
        NeoForge.EVENT_BUS.addListener((RenderFrameEvent.Post event) -> {
            frames++;
            LocalPlayer self = Minecraft.getInstance().player;
            long nanos = net.minecraft.Util.getNanos();
            if (pending != null && pending.has("virar") && self != null) {
                var by = pending.getAsJsonArray("virar");
                double dt = Math.min(0.1, (nanos - lastFrame) / 1e9);
                self.turn(by.get(0).getAsDouble() * dt / 0.15, by.get(1).getAsDouble() * dt / 0.15);
            }
            lastFrame = nanos;
            if (pending != null && pending.has("bater") && Minecraft.getInstance().screen instanceof com.oldstories.client.screen.RefineScreen bench) {
                int[] off = new int[3];
                for (int i = 0; i < off.length; i++) {
                    off[i] = pending.getAsJsonArray("bater").get(i).getAsInt();
                }
                bench.strikeForLab(off);
            }
            if (pending != null && pending.has("rastro")) {
                JsonArray at = new JsonArray();
                at.add(net.minecraft.Util.getNanos() / 1e6);
                for (double v : com.oldstories.client.hud.WorkshopMarker.DRAWN) {
                    at.add(v);
                }
                TRACE.add(at);
            }
        });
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
                boolean screenshot = !pending.has("sem_foto");
                if (--delay > 0 || (screenshot && frames < MIN_FRAMES)) {
                    return;
                }
                if (pending.has("brilhar") && delay > -pending.get("brilhar").getAsInt() && !flashing(mc)) {
                    return;                                     // o brilho de uma skill que voltou dura meia dúzia de ticks
                }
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
                if (screenshot) {
                    try (NativeImage image = Screenshot.takeScreenshot(mc.getMainRenderTarget())) {
                        image.writeToFile(dir().resolve(pending.get("nome").getAsString() + ".png"));
                    }
                }
                if (pending.has("medir")) {
                    Files.writeString(dir().resolve(pending.get("nome").getAsString() + ".json"),
                            measure(mc, player).toString(), StandardCharsets.UTF_8);
                }
                pending = null;
                Files.deleteIfExists(dir().resolve("pedir.json"));
                return;
            }
            Path ask = dir().resolve("pedir.json");
            if (Files.exists(ask)) {
                pending = JsonParser.parseString(Files.readString(ask, StandardCharsets.UTF_8)).getAsJsonObject();
                frames = 0;
                while (!TRACE.isEmpty()) {
                    TRACE.remove(0);
                }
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
                if (pending.has("camera")) {
                    mc.options.setCameraType(CameraType.valueOf(pending.get("camera").getAsString().toUpperCase(Locale.ROOT)));
                }
                delay = pending.has("espera") ? pending.get("espera").getAsInt() : 0;
                mc.getToasts().clear();
                look(player);
                keys(mc, player);
            }
        } catch (IOException | RuntimeException e) {
            OldStories.LOGGER.error("lab: a foto falhou", e);
            pending = null;
        }
    }

    private static boolean flashing(Minecraft mc) {
        for (boolean on : SkillBarHud.flashing(mc.level.getGameTime())) {
            if (on) {
                return true;
            }
        }
        return false;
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

    private static void keys(Minecraft mc, LocalPlayer player) {
        if (pending.has("renascer")) {
            player.respawn();
        }
        if (pending.has("fechar")) {
            mc.setScreen(null);
        }
        if (pending.has("janela")) {
            var size = pending.getAsJsonArray("janela");
            mc.getWindow().setWindowed(size.get(0).getAsInt(), size.get(1).getAsInt());
        }
        if (mc.screen != null && pending.has("clique")) {
            var at = pending.getAsJsonArray("clique");
            double x = at.get(0).getAsDouble();
            double y = at.get(1).getAsDouble();
            int button = at.get(2).getAsInt();
            cursor(mc, x, y);
            mc.screen.mouseClicked(x, y, button);
            if (mc.screen != null) {
                mc.screen.mouseReleased(x, y, button);
            }
        }
        if (mc.screen != null && pending.has("tecla_tela")) {
            mc.screen.keyPressed(pending.get("tecla_tela").getAsInt(), 0, 0);
        }
        if (mc.screen != null && pending.has("digitar")) {
            pending.get("digitar").getAsString().chars().forEach(letter -> mc.screen.charTyped((char) letter, 0));
        }
        if (pending.has("ferraria")) {
            smithing(player, pending.get("ferraria").getAsString());
        }
        if (mc.screen != null && pending.has("arrastar")) {
            var way = pending.getAsJsonArray("arrastar");
            double x = way.get(2).getAsDouble();
            double y = way.get(3).getAsDouble();
            mc.screen.mouseClicked(way.get(0).getAsDouble(), way.get(1).getAsDouble(), 0);
            mc.screen.mouseDragged(x, y, 0, x - way.get(0).getAsDouble(), y - way.get(1).getAsDouble());
            if (!pending.has("segurar")) {
                mc.screen.mouseReleased(x, y, 0);
            }
            cursor(mc, x, y);
        }
        if (pending.has("mochila")) {                   // [ação, lugar]: o pedido da mochila, sem passar pela tela
            var bag = pending.getAsJsonArray("mochila");
            net.neoforged.neoforge.network.PacketDistributor.sendToServer(new com.oldstories.network.BagActionPayload(
                    bag.get(0).getAsInt(), bag.get(1).getAsInt()));
        }
        if (pending.has("mouse")) {
            cursor(mc, pending.getAsJsonArray("mouse").get(0).getAsDouble(), pending.getAsJsonArray("mouse").get(1).getAsDouble());
        }
        if (pending.has("girar")) {
            var by = pending.getAsJsonArray("girar");
            player.turn(by.get(0).getAsDouble() / 0.15, by.get(1).getAsDouble() / 0.15);
        }
        for (KeyMapping key : mc.options.keyMappings) {
            JsonPrimitive name = new JsonPrimitive(key.getName());
            if (pending.has("teclas")) {
                key.setDown(pending.getAsJsonArray("teclas").contains(name));
            }
            if (pending.has("clicar") && pending.getAsJsonArray("clicar").contains(name)) {
                KeyMapping.click(key.getKey());
            }
        }
    }

    private static void smithing(LocalPlayer player, String game) {
        var ahead = player.blockPosition().relative(player.getDirection(), 2);
        switch (game) {
            case "passada" -> ClientSmithing.startPass(new com.oldstories.network.StartPassPayload(ahead,
                    java.util.List.of((byte) 0, (byte) 1, (byte) 0, (byte) 1, (byte) 0), java.util.List.of(-0.7F, 0.1F, 0.7F, -0.3F, 0.4F),
                    16, 18, 9, 70, 140, 240));
            case "mergulho" -> ClientSmithing.beginQuench(new com.oldstories.network.BeginQuenchPayload(ahead));
            case "amolar" -> ClientSmithing.beginSharpen(new com.oldstories.network.BeginSharpenPayload(ahead, 100, 0.3F, 0.08F, 0.02F, 7L));
            default -> ClientSmithing.end();
        }
    }

    /** O cursor que o jogo desenha, sem mexer no do sistema (o nome dos campos é o do ambiente de desenvolvimento). */
    private static void cursor(Minecraft mc, double x, double y) {
        try {
            for (String axis : new String[] {"xpos", "ypos"}) {
                var field = net.minecraft.client.MouseHandler.class.getDeclaredField(axis);
                field.setAccessible(true);
                field.setDouble(mc.mouseHandler, (axis.equals("xpos") ? x : y) * mc.getWindow().getGuiScale());
            }
        } catch (ReflectiveOperationException e) {
            OldStories.LOGGER.error("lab: não deu para mover o cursor do jogo", e);
        }
    }

    private static JsonObject measure(Minecraft mc, LocalPlayer player) {
        var camera = mc.gameRenderer.getMainCamera();
        JsonObject o = new JsonObject();
        var step = com.oldstories.client.ClientWorkshop.state().step();
        o.addProperty("passo", step.gesture() + step.at().map(p -> " " + p.getX() + " " + p.getY() + " " + p.getZ()).orElse(""));
        if (pending.has("rastro")) {
            o.add("rastro", TRACE.deepCopy());
        }
        o.add("camera", vec(camera.getPosition()));
        o.addProperty("camera_yaw", camera.getYRot());
        o.addProperty("camera_pitch", camera.getXRot());
        o.add("olhos", vec(player.getEyePosition()));
        o.add("pes", vec(player.position()));
        o.addProperty("yaw", player.getYRot());
        o.addProperty("pitch", player.getXRot());
        HitResult hit = mc.hitResult;
        o.addProperty("alvo", hit == null ? "" : hit.getType().name().toLowerCase(Locale.ROOT));
        if (hit instanceof BlockHitResult block && hit.getType() == HitResult.Type.BLOCK) {
            o.add("bloco", vec(Vec3.atLowerCornerOf(block.getBlockPos())));
        }
        // as teclas de luta ({@code lab foto teclas_luta})
        o.addProperty("tela", mc.screen == null ? "" : mc.screen.getClass().getSimpleName());
        if (mc.screen instanceof com.oldstories.client.ui.SheetScreen sheet) {
            o.add("caderno", sheet.measure());
        }
        o.addProperty("combate", CombatMode.isLocalActive());
        o.addProperty("casa", player.getInventory().selected);
        o.addProperty("usando", !player.isUsingItem() ? "" : player.getUsedItemHand().name().toLowerCase(Locale.ROOT));
        JsonArray cooldowns = new JsonArray();
        for (int place = 0; place < ClassDefinition.SKILL_PLACES; place++) {
            cooldowns.add(ClientSkillState.cooldownRemaining(place));
        }
        o.add("recargas", cooldowns);
        JsonArray shown = new JsonArray();              // o lugar que cada tecla mostra, e o estado que a acendeu
        JsonArray lit = new JsonArray();
        for (int key = 0; key < ClassDefinition.SKILL_BAR_SIZE; key++) {
            shown.add(ClientSkillState.shown(key));
            var status = ClientTarget.litBy(ClientSkillState.shown(key));
            lit.add(status == null ? "" : status.getPath());
        }
        o.add("mostra", shown);
        o.add("acesas", lit);
        JsonArray bar = new JsonArray();
        for (int place = 0; place < ClassDefinition.SKILL_PLACES; place++) {
            var id = ClientSkillTree.barSlot(place);
            bar.add(id == null ? "" : id.getPath());
        }
        o.add("barra", bar);
        JsonArray flashing = new JsonArray();
        for (boolean on : SkillBarHud.flashing(mc.level.getGameTime())) {
            flashing.add(on);
        }
        o.add("brilho", flashing);
        o.addProperty("usar", AimHud.shownVerb(mc));
        JsonObject keys = new JsonObject();
        for (KeyMapping key : mc.options.keyMappings) {
            if (key.getName().startsWith("key.oldstories.")) {
                keys.addProperty(key.getName(), key.saveString());
            }
        }
        o.add("teclas", keys);
        o.addProperty("largura", mc.getWindow().getGuiScaledWidth());
        o.addProperty("altura", mc.getWindow().getGuiScaledHeight());
        return o;
    }

    private static JsonArray vec(Vec3 v) {
        JsonArray a = new JsonArray();
        a.add(v.x);
        a.add(v.y);
        a.add(v.z);
        return a;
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
