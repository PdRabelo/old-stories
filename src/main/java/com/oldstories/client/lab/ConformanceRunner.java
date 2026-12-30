package com.oldstories.client.lab;

import java.io.IOException;
import java.io.Reader;
import java.io.Writer;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.List;
import java.util.Locale;

import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import com.oldstories.OldStories;
import com.oldstories.client.ClientKeys;
import com.oldstories.combat.CombatMode;
import com.oldstories.lab.InputFrame;
import com.oldstories.lab.Lab;
import com.oldstories.lab.corpo.Roteiro;

import net.minecraft.client.KeyMapping;
import net.minecraft.client.Minecraft;
import net.minecraft.client.player.Input;
import net.minecraft.client.player.LocalPlayer;
import net.minecraft.world.phys.Vec3;
import net.neoforged.bus.api.EventPriority;
import net.neoforged.neoforge.client.event.ClientTickEvent;
import net.neoforged.neoforge.common.NeoForge;

/**
 * O lado real da suíte de conformidade (docs/LAB_COMBATE.md 4.8). Roda no cliente de laboratório (run
 * {@code labClient}, ligado ao servidor de laboratório): para cada roteiro do pedido, pede a arena ao servidor
 * ({@code /lab corpo preparar}), troca a entrada do jogador por uma que lê o roteiro, aperta as teclas do mod pelo
 * mesmo caminho do teclado (as {@code KeyMapping} da esquiva, das skills e do modo de combate) e grava, a cada tick,
 * o estado do {@code LocalPlayer}. No fim, fecha o jogo.
 *
 * <p>Pedido: {@code <lab>/corpo/pedido-cliente.json} = {@code {"roteiros": ["andar_frente", ...]}}. Rastros:
 * {@code <lab>/corpo/rastros/<roteiro>.cliente.jsonl}, em coordenadas absolutas (a origem está no rastro do
 * servidor).
 */
public final class ConformanceRunner {
    private ConformanceRunner() {}

    private enum Phase { JOIN, PREPARE, RUN, BETWEEN, QUIT }

    private static final int JOIN_TICKS = 100;
    private static final int PREPARE_TICKS = 40;
    private static final int BETWEEN_TICKS = 10;

    private static final ArrayDeque<String> QUEUE = new ArrayDeque<>();
    private static Phase phase = Phase.JOIN;
    private static int wait = JOIN_TICKS;
    private static Roteiro current;
    private static int k;
    private static final List<JsonObject> ROWS = new ArrayList<>();
    private static ScriptedInput scripted;
    private static Input original;

    /** Liga o corredor se o cliente foi aberto para a conformidade ({@code -Doldstories.lab.conformidade}). */
    public static void init() {
        if (PhotoRunner.worldDir() != null) {
            PhotoRunner.start();            // o cliente do fotógrafo do mundo (worldgen/mesa/foto.py)
            return;
        }
        if (System.getProperty("oldstories.lab.conformidade") == null) {
            return;
        }
        Path pedido = Lab.corpoDir().resolve("pedido-cliente.json");
        try (Reader reader = Files.newBufferedReader(pedido, StandardCharsets.UTF_8)) {
            JsonObject o = JsonParser.parseReader(reader).getAsJsonObject();
            if (o.has("foto")) {
                PhotoRunner.start();        // o mesmo cliente, para fotografar uma cena em vez de conferir o corpo
                return;
            }
            for (JsonElement e : o.getAsJsonArray("roteiros")) {
                QUEUE.add(e.getAsString());
            }
        } catch (IOException e) {
            OldStories.LOGGER.error("lab: sem pedido de conformidade em {}", pedido, e);
            return;
        }
        NeoForge.EVENT_BUS.addListener(EventPriority.HIGHEST, ConformanceRunner::onTickPre);
        NeoForge.EVENT_BUS.addListener(ConformanceRunner::onTickPost);
        OldStories.LOGGER.info("lab: conformidade com {} roteiro(s)", QUEUE.size());
    }

    private static void onTickPre(ClientTickEvent.Pre event) {
        Minecraft mc = Minecraft.getInstance();
        LocalPlayer player = mc.player;
        if (player == null || mc.getConnection() == null) {
            return;
        }
        if (player.isDeadOrDying() && phase != Phase.RUN) {
            player.respawn();   // o botão "renascer" da tela de morte
            return;
        }
        switch (phase) {
            case JOIN, BETWEEN -> {
                if (--wait <= 0) {
                    next(mc);
                }
            }
            case PREPARE -> {
                if (--wait <= 0) {
                    k = 0;
                    ROWS.clear();
                    original = player.input;
                    scripted = new ScriptedInput();
                    player.input = scripted;
                    mc.getConnection().sendCommand("lab corpo comecar");
                    play(mc, player);
                }
            }
            case RUN -> play(mc, player);
            case QUIT -> {
            }
        }
    }

    private static void next(Minecraft mc) {
        String id = QUEUE.poll();
        if (id == null) {
            phase = Phase.QUIT;
            OldStories.LOGGER.info("lab: conformidade do cliente terminada");
            mc.stop();
            return;
        }
        try {
            current = Roteiro.read(Lab.corpoDir().resolve("roteiros").resolve(id + ".json"));
        } catch (Exception e) {
            OldStories.LOGGER.error("lab: roteiro {} ilegível", id, e);
            phase = Phase.BETWEEN;
            wait = 1;
            return;
        }
        mc.options.autoJump().set(false);
        mc.getConnection().sendCommand("lab corpo preparar " + id);
        phase = Phase.PREPARE;
        wait = PREPARE_TICKS + current.settle();
    }

    /** As teclas do quadro k: rotação, teclas do mod (cliques) e a entrada de movimento. */
    private static void play(Minecraft mc, LocalPlayer player) {
        phase = Phase.RUN;
        InputFrame frame = current.frame(k);
        player.setYRot(frame.yaw());
        player.setXRot(frame.pitch());
        player.setYHeadRot(frame.yaw());
        scripted.frame = frame;
        mc.options.keySprint.setDown(frame.sprint());
        if (frame.combat() >= 0 && (frame.combat() == 1) != CombatMode.isLocalActive()) {
            KeyMapping.click(ClientKeys.TOGGLE_COMBAT.getKey());
        }
        if (frame.dodge()) {
            KeyMapping.click(ClientKeys.DODGE.getKey());
        }
        if (frame.skill() >= 0) {
            KeyMapping.click(com.oldstories.client.FightKeys.skill(frame.skill()).getKey());
        }
    }

    private static void onTickPost(ClientTickEvent.Post event) {
        if (phase != Phase.RUN) {
            return;
        }
        Minecraft mc = Minecraft.getInstance();
        LocalPlayer player = mc.player;
        if (player == null) {
            return;
        }
        JsonObject o = new JsonObject();
        o.addProperty("lado", "c");
        o.addProperty("k", k);
        Vec3 p = player.position();
        Vec3 v = player.getDeltaMovement();
        o.addProperty("x", p.x);
        o.addProperty("y", p.y);
        o.addProperty("z", p.z);
        o.addProperty("vx", v.x);
        o.addProperty("vy", v.y);
        o.addProperty("vz", v.z);
        o.addProperty("chao", player.onGround());
        o.addProperty("corre", player.isSprinting());
        o.addProperty("pose", player.getPose().name().toLowerCase(Locale.ROOT));
        o.addProperty("yaw", player.getYRot());
        o.addProperty("tempo", player.level().getGameTime());
        ROWS.add(o);
        k++;
        if (k >= current.length() + current.tail()) {
            write(current.id());
            player.input = original;
            mc.options.keySprint.setDown(false);
            phase = Phase.BETWEEN;
            wait = BETWEEN_TICKS;
        }
    }

    private static void write(String id) {
        Path file = Lab.corpoDir().resolve("rastros").resolve(id + ".cliente.jsonl");
        try {
            Files.createDirectories(file.getParent());
            try (Writer writer = Files.newBufferedWriter(file, StandardCharsets.UTF_8)) {
                JsonObject head = new JsonObject();
                head.addProperty("lado", "cabecalho");
                head.addProperty("roteiro", id);
                head.addProperty("sujeito", "cliente");
                writer.write(head + "\n");
                for (JsonObject row : ROWS) {
                    writer.write(row + "\n");
                }
            }
        } catch (IOException e) {
            OldStories.LOGGER.error("lab: não deu para gravar {}", file, e);
        }
    }

    /** {@code KeyboardInput} lendo o quadro do roteiro em vez do teclado. */
    private static final class ScriptedInput extends Input {
        InputFrame frame = InputFrame.idle(0, 0F, 0F);

        @Override
        public void tick(boolean isSneaking, float sneakingSpeedMultiplier) {
            this.up = frame.up();
            this.down = frame.down();
            this.left = frame.left();
            this.right = frame.right();
            this.forwardImpulse = impulse(this.up, this.down);
            this.leftImpulse = impulse(this.left, this.right);
            this.jumping = frame.jump();
            this.shiftKeyDown = frame.sneak();
            if (isSneaking) {
                this.leftImpulse *= sneakingSpeedMultiplier;
                this.forwardImpulse *= sneakingSpeedMultiplier;
            }
        }

        private static float impulse(boolean input, boolean other) {
            return input == other ? 0F : input ? 1F : -1F;
        }
    }
}
