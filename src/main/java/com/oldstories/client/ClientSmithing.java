package com.oldstories.client;

import java.util.ArrayList;
import java.util.List;

import com.oldstories.block.AnvilBlock;
import com.oldstories.network.BeginQuenchPayload;
import com.oldstories.network.BeginSharpenPayload;
import com.oldstories.network.QuenchReleasePayload;
import com.oldstories.network.SharpenResultPayload;
import com.oldstories.network.StartPassPayload;
import com.oldstories.network.StrikePayload;

import net.minecraft.client.DeltaTracker;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.Font;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.client.player.LocalPlayer;
import net.minecraft.core.BlockPos;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.util.Mth;
import net.minecraft.util.RandomSource;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.Vec3;
import net.neoforged.neoforge.client.event.ClientTickEvent;
import net.neoforged.neoforge.client.event.ComputeFovModifierEvent;
import net.neoforged.neoforge.client.event.InputEvent;
import net.neoforged.neoforge.client.event.RenderFrameEvent;
import net.neoforged.neoforge.network.PacketDistributor;

/**
 * Os mini-jogos da ferraria no cliente (docs/OFICIOS_FERRARIA.md 8.2, 8.4 e 8.5).
 *
 * <ul>
 * <li><b>Passada</b> (bigorna): a câmera aproxima e trava na peça. Cada golpe é um ponto ao longo da peça com um anel
 * que se fecha; a batida certa é quando o anel encosta. Laranja = golpe plano (botão esquerdo), azul = de borda
 * (direito). Cada batida é julgada aqui pelo relógio do jogo e a nota vai ao servidor; o ponto que passa sem batida
 * vai como "errou".
 * <li><b>Mergulho</b> (barril): o jogador segura o botão de usar; ao soltar, o cliente avisa. A dica é o chiado e o
 * vapor, que o servidor manda; não há barra.
 * <li><b>Amolação</b> (rebolo): começa no clique e dura o tempo da amolação (barra de tempo embaixo), sem precisar
 * segurar; a câmera trava na roda, o mouse na vertical move o marcador de ângulo, que deriva sozinho, e o tempo dentro
 * da faixa vira a nota.
 * </ul>
 */
public final class ClientSmithing {
    private ClientSmithing() {}

    private enum Mode { NONE, PASS, QUENCH, SHARPEN }

    private static final int COLOR_FLAT = 0xFFFFA040;
    private static final int COLOR_EDGE = 0xFF60C8FF;
    private static final int COLOR_LINE = 0x90FFFFFF;
    private static final int COLOR_TEXT = 0xFFE8D5A3;

    private static Mode mode = Mode.NONE;
    private static float lockYaw, lockPitch;
    private static boolean locked;

    // passada
    private static StartPassPayload pass;
    private static long passStart;
    private static int[] judged = new int[0];
    private static final List<Popup> POPUPS = new ArrayList<>();

    private record Popup(float position, int judgment, long at) {}

    // mergulho
    private static boolean released;

    // amolação
    private static BeginSharpenPayload sharpen;
    private static RandomSource drift;
    private static float marker, velocity;
    private static int sharpenTicks, insideTicks;
    private static boolean sent;

    public static boolean isActive() {
        return mode != Mode.NONE;
    }

    // --- começar e acabar (pacotes do servidor)

    public static void startPass(StartPassPayload payload) {
        Minecraft mc = Minecraft.getInstance();
        if (mc.level == null || mc.player == null) {
            return;
        }
        pass = payload;
        passStart = mc.level.getGameTime();
        judged = new int[payload.types().size()];
        java.util.Arrays.fill(judged, -1);
        POPUPS.clear();
        mode = Mode.PASS;
        BlockState state = mc.level.getBlockState(payload.pos());
        Vec3 target = state.getBlock() instanceof AnvilBlock anvil ? anvil.slotPosition(payload.pos(), state)
                : Vec3.atCenterOf(payload.pos());
        lockOn(mc.player, target);
    }

    public static void beginQuench(BeginQuenchPayload payload) {
        mode = Mode.QUENCH;
        released = false;
        locked = false;
    }

    public static void beginSharpen(BeginSharpenPayload payload) {
        Minecraft mc = Minecraft.getInstance();
        if (mc.player == null) {
            return;
        }
        sharpen = payload;
        drift = RandomSource.create(payload.seed());
        marker = 0F;
        velocity = 0F;
        sharpenTicks = 0;
        insideTicks = 0;
        sent = false;
        mode = Mode.SHARPEN;
        lockOn(mc.player, Vec3.atCenterOf(payload.pos()).add(0, 0.3, 0));
    }

    public static void end() {
        mode = Mode.NONE;
        locked = false;
        pass = null;
        sharpen = null;
    }

    public static void reset() {
        end();
        POPUPS.clear();
    }

    private static void lockOn(LocalPlayer player, Vec3 target) {
        Vec3 d = target.subtract(player.getEyePosition());
        lockYaw = (float) (Mth.atan2(d.z, d.x) * Mth.RAD_TO_DEG) - 90F;
        lockPitch = (float) -(Mth.atan2(d.y, Math.sqrt(d.x * d.x + d.z * d.z)) * Mth.RAD_TO_DEG);
        locked = true;
    }

    // --- tempo

    private static double now(float partial) {
        Minecraft mc = Minecraft.getInstance();
        return mc.level == null ? 0 : mc.level.getGameTime() + partial;
    }

    private static double target(int i) {
        return passStart + pass.lead() + (double) i * pass.gap() + pass.ring();
    }

    // --- eventos

    public static void onClientTick(ClientTickEvent.Post event) {
        Minecraft mc = Minecraft.getInstance();
        if (mode == Mode.NONE || mc.player == null || mc.level == null) {
            return;
        }
        switch (mode) {
            case PASS -> {
                double now = now(0F);
                double badTicks = pass.badMs() / 50.0;
                boolean open = false;
                for (int i = 0; i < judged.length; i++) {
                    if (judged[i] < 0 && now > target(i) + badTicks) {
                        judge(i, 3);                                    // passou sem batida: errou
                    }
                    open |= judged[i] < 0;
                }
                if (!open && now > target(judged.length - 1) + 40) {
                    end();                                              // o servidor não respondeu: solta
                }
            }
            case QUENCH -> {
                if (!released && !mc.options.keyUse.isDown()) {
                    released = true;
                    PacketDistributor.sendToServer(QuenchReleasePayload.INSTANCE);
                }
            }
            case SHARPEN -> {
                if (sent) {
                    return;
                }
                velocity = (velocity + (drift.nextFloat() * 2F - 1F) * sharpen.drift()) * 0.92F;
                marker = Mth.clamp(marker + velocity, -1F, 1F);
                sharpenTicks++;
                if (Math.abs(marker) <= sharpen.band()) {
                    insideTicks++;
                }
                if (sharpenTicks >= sharpen.ticks()) {             // corre o tempo todo: soltar não encerra
                    sent = true;
                    PacketDistributor.sendToServer(new SharpenResultPayload(insideTicks / (float) Math.max(1,
                            sharpenTicks)));
                }
            }
            default -> {
            }
        }
    }

    /** Os cliques: na passada, cada um é uma batida (e não ataca nem usa); no mergulho e na amolação, nada passa. */
    public static void onInput(InputEvent.InteractionKeyMappingTriggered event) {
        if (mode == Mode.NONE) {
            return;
        }
        event.setCanceled(true);
        event.setSwingHand(false);
        if (mode != Mode.PASS || !(event.isAttack() || event.isUseItem())) {
            return;
        }
        int type = event.isAttack() ? 0 : 1;
        double now = now(Minecraft.getInstance().getTimer().getGameTimeDeltaPartialTick(false));
        int best = -1;
        double bestDt = Double.MAX_VALUE;
        for (int i = 0; i < judged.length; i++) {
            double dt = Math.abs(now - target(i));
            if (judged[i] < 0 && dt < bestDt) {
                bestDt = dt;
                best = i;
            }
        }
        double ms = bestDt * 50.0;
        if (best < 0 || ms > pass.badMs()) {
            return;                                                     // batida fora de qualquer ponto: não conta
        }
        int judgment = pass.types().get(best) != type ? 4 : ms <= pass.perfectMs() ? 0 : ms <= pass.goodMs() ? 1 : 2;
        judge(best, judgment);
    }

    private static void judge(int index, int judgment) {
        judged[index] = judgment;
        POPUPS.add(new Popup(pass.positions().get(index), judgment, Minecraft.getInstance().level.getGameTime()));
        PacketDistributor.sendToServer(new StrikePayload(index, judgment));
    }

    /** A câmera está travada na peça (a câmera de ombro solta o olhar enquanto isso). */
    public static boolean isViewLocked() {
        return locked;
    }

    /** A câmera travada; na amolação, o mouse na vertical move o marcador antes de a câmera voltar. */
    public static void onFrame(RenderFrameEvent.Pre event) {
        Minecraft mc = Minecraft.getInstance();
        LocalPlayer player = mc.player;
        if (!locked || player == null) {
            return;
        }
        if (mode == Mode.SHARPEN && sharpen != null && !sent) {
            float dPitch = player.getXRot() - lockPitch;
            marker = Mth.clamp(marker - dPitch * sharpen.sensitivity(), -1F, 1F);
        }
        player.setYRot(lockYaw);
        player.setXRot(lockPitch);
        player.yRotO = lockYaw;
        player.xRotO = lockPitch;
        player.setYHeadRot(lockYaw);
    }

    public static void onFov(ComputeFovModifierEvent event) {
        if (mode == Mode.PASS) {
            event.setNewFovModifier(event.getNewFovModifier() * 0.75F);   // aproxima na peça
        }
    }

    // --- HUD

    public static final ResourceLocation HUD = ResourceLocation.fromNamespaceAndPath("oldstories", "smithing_minigame");

    public static void render(GuiGraphics graphics, DeltaTracker delta) {
        Minecraft mc = Minecraft.getInstance();
        if (mode == Mode.NONE || mc.level == null) {
            return;
        }
        Font font = mc.font;
        int cx = graphics.guiWidth() / 2, cy = graphics.guiHeight() / 2;
        switch (mode) {
            case PASS -> renderPass(graphics, font, cx, cy + 18, now(delta.getGameTimeDeltaPartialTick(false)));
            case QUENCH -> graphics.drawCenteredString(font, Component.translatable("hud.oldstories.smithing.quench"),
                    cx, cy + 30, COLOR_TEXT);
            case SHARPEN -> renderSharpen(graphics, font, cx, cy);
            default -> {
            }
        }
    }

    private static void renderPass(GuiGraphics graphics, Font font, int cx, int cy, double now) {
        int half = 80;
        graphics.fill(cx - half, cy, cx + half, cy + 1, COLOR_LINE);           // a peça
        for (int i = 0; i < judged.length; i++) {
            if (judged[i] >= 0) {
                continue;
            }
            double ringStart = passStart + pass.lead() + (double) i * pass.gap();
            if (now < ringStart) {
                continue;
            }
            float closing = (float) Mth.clamp((target(i) - now) / pass.ring(), 0.0, 1.0);
            int x = cx + Math.round(pass.positions().get(i) * half);
            int color = pass.types().get(i) == 0 ? COLOR_FLAT : COLOR_EDGE;
            graphics.fill(x - 2, cy - 2, x + 3, cy + 3, color);
            ring(graphics, x, cy, 4F + 26F * closing, color);
        }
        long tick = Minecraft.getInstance().level.getGameTime();
        POPUPS.removeIf(p -> tick - p.at() > 16);
        for (Popup p : POPUPS) {
            int x = cx + Math.round(p.position() * half);
            int rise = (int) (tick - p.at());
            graphics.drawCenteredString(font, Component.translatable("hud.oldstories.smithing.judgment." + p.judgment()),
                    x, cy - 22 - rise, judgmentColor(p.judgment()));
        }
        graphics.drawCenteredString(font, Component.translatable("hud.oldstories.smithing.pass_hint"), cx, cy + 34,
                0xFFAAAAAA);
    }

    private static int judgmentColor(int judgment) {
        return switch (judgment) {
            case 0 -> 0xFFFFF1B0;
            case 1 -> 0xFF9BE07A;
            case 2 -> 0xFFE0A050;
            default -> 0xFFE05050;
        };
    }

    private static void ring(GuiGraphics graphics, int x, int y, float radius, int color) {
        int dots = Math.max(16, Math.round(radius * 2.2F));
        for (int k = 0; k < dots; k++) {
            double a = k * Math.PI * 2 / dots;
            int px = x + (int) Math.round(Math.cos(a) * radius), py = y + (int) Math.round(Math.sin(a) * radius);
            graphics.fill(px, py, px + 1, py + 1, color);
        }
    }

    private static void renderSharpen(GuiGraphics graphics, Font font, int cx, int cy) {
        int height = 90, width = 10;
        int left = cx + 40, top = cy - height / 2;
        graphics.fill(left - 1, top - 1, left + width + 1, top + height + 1, 0xFF000000);
        graphics.fill(left, top, left + width, top + height, 0xC0202428);
        int bandHalf = Math.round(sharpen.band() * height / 2F);
        graphics.fill(left, cy - bandHalf, left + width, cy + bandHalf, 0x8060C060);
        int y = cy - Math.round(marker * height / 2F);
        boolean in = Math.abs(marker) <= sharpen.band();
        graphics.fill(left - 3, y - 1, left + width + 3, y + 1, in ? 0xFFFFF1B0 : 0xFFE05050);
        int pct = Math.round(100F * insideTicks / Math.max(1, sharpenTicks));
        graphics.drawString(font, pct + "%", left + width + 5, cy - 4, COLOR_TEXT, true);
        int barWidth = 80, barY = top + height + 8;                  // o tempo da amolação
        float done = Math.min(1F, sharpenTicks / (float) Math.max(1, sharpen.ticks()));
        graphics.fill(cx - barWidth / 2 - 1, barY - 1, cx + barWidth / 2 + 1, barY + 4, 0xFF000000);
        graphics.fill(cx - barWidth / 2, barY, cx - barWidth / 2 + Math.round(barWidth * done), barY + 3, 0xFFE8D5A3);
        graphics.drawCenteredString(font, Component.translatable("hud.oldstories.smithing.sharpen_hint"), cx,
                barY + 8, 0xFFAAAAAA);
    }
}
