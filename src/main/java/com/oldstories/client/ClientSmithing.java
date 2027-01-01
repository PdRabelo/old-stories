package com.oldstories.client;

import java.util.ArrayList;
import java.util.List;

import javax.annotation.Nullable;

import com.oldstories.block.AnvilBlock;
import com.oldstories.network.BeginQuenchPayload;
import com.oldstories.network.BeginSharpenPayload;
import com.oldstories.network.QuenchReleasePayload;
import com.oldstories.network.SharpenResultPayload;
import com.oldstories.network.StartPassPayload;
import com.oldstories.network.StrikePayload;

import net.minecraft.client.Minecraft;
import net.minecraft.client.player.LocalPlayer;
import net.minecraft.core.BlockPos;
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
 * que se fecha; a batida certa é quando o anel encosta. Quadrado de cobre = golpe plano (botão esquerdo), losango azul = de borda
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

    private static Mode mode = Mode.NONE;
    private static float lockYaw, lockPitch;
    private static boolean locked;

    // passada
    private static StartPassPayload pass;
    private static long passStart;
    private static int[] judged = new int[0];
    private static final List<Popup> POPUPS = new ArrayList<>();

    /** A nota de uma batida: 0 perfeita, 1 boa, 2 ruim, 3 errou, 4 golpe errado. */
    public record Popup(float position, int judgment, boolean edge, long at) {}

    /** Quanto dura o clarão de uma batida. */
    public static final int POPUP_TICKS = 16;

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
        POPUPS.add(new Popup(pass.positions().get(index), judgment, pass.types().get(index) != 0, Minecraft.getInstance().level.getGameTime()));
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

    // --- O que a tela mostra (SmithingHud)

    /** Um ponto da passada à espera da batida: onde na peça (-1 a 1), se é de borda, e quanto o anel ainda está aberto (1 a 0). */
    public record Target(float position, boolean edge, float closing) {}

    /** O ângulo do rebolo (-1 a 1), meia faixa boa, a parte do tempo dentro dela e a parte do tempo que já correu. */
    public record Angle(float marker, float band, float inside, float done) {}

    public static boolean isQuenching() {
        return mode == Mode.QUENCH;
    }

    public static List<Target> targets(float partial) {
        List<Target> targets = new ArrayList<>();
        double now = now(partial);
        for (int i = 0; mode == Mode.PASS && i < judged.length; i++) {
            if (judged[i] < 0 && now >= target(i) - pass.ring()) {
                targets.add(new Target(pass.positions().get(i), pass.types().get(i) != 0,
                        (float) Mth.clamp((target(i) - now) / pass.ring(), 0.0, 1.0)));
            }
        }
        return targets;
    }

    /** As notas das últimas batidas. */
    public static List<Popup> popups() {
        long tick = Minecraft.getInstance().level.getGameTime();
        POPUPS.removeIf(p -> tick - p.at() > POPUP_TICKS);
        return POPUPS;
    }

    /** null fora da amolação. */
    @Nullable
    public static Angle angle() {
        return mode != Mode.SHARPEN ? null : new Angle(marker, sharpen.band(), insideTicks / (float) Math.max(1, sharpenTicks),
                Math.min(1F, sharpenTicks / (float) Math.max(1, sharpen.ticks())));
    }
}
