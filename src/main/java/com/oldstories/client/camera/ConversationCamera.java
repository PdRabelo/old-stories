package com.oldstories.client.camera;

import javax.annotation.Nullable;

import com.oldstories.client.render.ConversationPose;
import com.oldstories.client.screen.DialogueScreen;
import com.oldstories.network.OpenDialoguePayload;

import net.minecraft.Util;
import net.minecraft.client.Minecraft;
import net.minecraft.client.player.LocalPlayer;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.level.ClipContext;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;
import net.neoforged.neoforge.client.event.RenderFrameEvent;
import net.neoforged.neoforge.client.event.RenderHandEvent;
import net.neoforged.neoforge.client.event.RenderHighlightEvent;
import net.neoforged.neoforge.client.event.RenderNameTagEvent;
import net.neoforged.neoforge.client.event.ViewportEvent;
import net.neoforged.neoforge.common.util.TriState;

/**
 * A câmera da conversa (docs/CONVERSA.md): sai dos olhos do jogador, vai até quem fala e o enquadra da cintura para cima no espaço à
 * esquerda do texto, com o mundo de verdade atrás. Quem tira o fundo de foco é o {@link ConversationBlur}.
 *
 * <p>Só a imagem muda: o jogador continua onde estava, olhando para onde olhava, e o servidor não fica sabendo.
 *
 * <p>O lugar é escolhido ao abrir: em volta da linha entre os dois, o ângulo sem parede no caminho que tiver mais mundo atrás. Sem
 * lugar nenhum, a câmera fica nos olhos do jogador e só vira e fecha a lente.
 */
public final class ConversationCamera {
    private ConversationCamera() {}

    // o quadro
    private static final float FOV = 40F;
    private static final double DISTANCE = 2.65;
    /** Onde fica o topo da cabeça, do meio (0) ao alto (1) da tela. */
    private static final double HEAD_AT = 0.66;
    private static final double MODEL_HEIGHT = 2.0;
    private static final float CLOSE = 0.80F, WIDE = 1.18F;
    /** Quanto a câmera ainda se aproxima numa fala longa, e em quantos segundos. */
    private static final float CREEP = 0.05F, CREEP_SECONDS = 9F;

    // o caminho, em segundos
    private static final float ENTER = 0.60F, ENTER_AGAIN = 0.32F, LEAVE = 0.40F, LEAVE_HURT = 0.12F;

    // a procura do lugar
    private static final float[] TURNS = {12F, -12F, 24F, -24F, 0F, 38F, -38F, 55F, -55F, 75F, -75F};
    private static final double[] CLOSER = {1.0, 0.85, 0.70};
    private static final double SKIN = 0.14;
    private static final double VIEW = 30.0;

    private static int npcId = -1;
    private static float progress;
    private static float enterSeconds = ENTER;
    private static boolean leaving;
    private static long lastFrame;
    private static boolean handHidden;

    /** De quem fala para a câmera, em graus do jogo; e até onde há espaço nessa linha. */
    private static float side;
    private static double room;
    private static double distance = DISTANCE;
    private static double lift;
    /** Sem lugar para a câmera: ela fica nos olhos do jogador. */
    private static boolean fromEyes;
    private static float zoom = 1F, wantedZoom = 1F;
    private static float shotSeconds;
    /** O meio do espaço livre à esquerda do texto, de -1 a 1. */
    private static float freeCenter = -0.42F;

    // o quadro deste instante
    private static Vec3 feet = Vec3.ZERO;
    private static float scale = 1F;
    private static Vec3 position = Vec3.ZERO;
    private static float yaw, pitch;
    private static float focus = 2F;

    // --- O que os outros perguntam ---

    public static boolean isActive() {
        return npcId != -1;
    }

    /** Quanto da conversa já tomou a tela: 0 = nada, 1 = a câmera chegou. */
    public static float strength() {
        float t = progress;
        return t * t * t * (t * (t * 6F - 15F) + 10F);
    }

    public static boolean isSpeaker(Entity entity) {
        return npcId != -1 && entity.getId() == npcId;
    }

    /** A distância em foco, em blocos à frente da câmera. */
    public static float focus() {
        return focus;
    }

    /** O jogador, e quem parou entre a câmera e quem fala, não são desenhados. */
    public static boolean hides(Entity entity) {
        if (npcId == -1 || entity.getId() == npcId || !CameraConfig.talkCamera) {
            return false;
        }
        if (entity == Minecraft.getInstance().player) {
            return progress > 0.15F;
        }
        if (!(entity instanceof LivingEntity) || strength() < 0.6F) {
            return false;
        }
        AABB box = entity.getBoundingBox().inflate(0.15);
        Vec3 face = feet.add(0, MODEL_HEIGHT * 0.8 * scale, 0);
        Vec3 near = face.add(position.subtract(face).normalize().scale(0.6));
        return box.contains(position) || box.clip(position, near).isPresent();
    }

    /** Para onde quem fala vira o rosto: para o jogador, sem fugir da câmera. */
    public static float facing(LivingEntity npc) {
        LocalPlayer player = Minecraft.getInstance().player;
        float toPlayer = player == null ? npc.getYRot() : yawTo(npc.position(), player.position());
        if (!CameraConfig.talkCamera || fromEyes) {
            return toPlayer;
        }
        return side + Mth.clamp(Mth.wrapDegrees(toPlayer - side), -16F, 16F);
    }

    // --- Abrir e mudar de plano ---

    /** @param again já se falou com essa pessoa há pouco: o caminho é mais curto */
    public static void open(OpenDialoguePayload dialogue, boolean again) {
        Minecraft mc = Minecraft.getInstance();
        if (mc.level == null || mc.player == null || !(mc.level.getEntity(dialogue.npcEntityId()) instanceof LivingEntity npc)) {
            return;
        }
        wantedZoom = switch (dialogue.shot()) {
            case "close" -> CLOSE;
            case "wide" -> WIDE;
            default -> 1F;
        };
        shotSeconds = 0F;
        leaving = false;
        if (npcId == npc.getId()) {
            return;
        }
        npcId = npc.getId();
        enterSeconds = again ? ENTER_AGAIN : ENTER;
        zoom = wantedZoom;
        lift = dialogue.camera().height();
        feet = npc.position();
        scale = npc.getScale();
        ConversationPose.reset();
        choosePlace(mc.player, npc, dialogue.camera().yaw().orElse(null), dialogue.camera().distance());
    }

    /** Onde começa a coluna do texto, de 0 (esquerda da janela) a 1. */
    public static void freeSpace(float textStart) {
        freeCenter = Mth.clamp(textStart - 1F, -0.6F, 0F);
    }

    private static void choosePlace(LocalPlayer player, LivingEntity npc, @Nullable Float authored, float factor) {
        float toPlayer = yawTo(npc.position(), player.position());
        double wanted = DISTANCE * scale * Mth.clamp(factor, 0.6F, 2.5F);
        double best = Double.NEGATIVE_INFINITY;
        fromEyes = true;
        side = toPlayer;
        distance = wanted;
        room = wanted;
        for (int i = authored == null ? 0 : -1; i < TURNS.length; i++) {
            float at = i < 0 ? authored + 180F : toPlayer + TURNS[i];
            for (double closer : CLOSER) {
                double d = wanted * closer;
                double free = clearance(player, at, d);
                if (free < 0) {
                    continue;
                }
                double score = 0.6 * openness(player, at, d) - (i < 0 ? 0 : Math.abs(TURNS[i]) / 150.0) - (1 - closer);
                if (score > best) {
                    best = score;
                    fromEyes = false;
                    side = at;
                    distance = d;
                    room = free;
                }
                break;
            }
            if (i < 0 && !fromEyes) {
                return;                                              // o autor escolheu o fundo, e ele está livre
            }
        }
    }

    /** Até onde a câmera pode ir nesse lado, ou -1 se {@code d} não cabe ou se algo tapa quem fala. */
    private static double clearance(LocalPlayer player, float at, double d) {
        Vec3 dir = Vec3.directionFromRotation(0F, at);
        double fov = Math.tan(Math.toRadians(FOV / 2));
        Vec3 head = feet.add(0, MODEL_HEIGHT * 0.85 * scale, 0);
        double y = feet.y + MODEL_HEIGHT * scale - HEAD_AT * d * fov + lift;
        Vec3 there = new Vec3(feet.x + dir.x * d, y, feet.z + dir.z * d);
        double full = there.distanceTo(head);
        double free = Double.MAX_VALUE;
        Vec3 beyond = head.add(there.subtract(head).scale(WIDE));
        for (int i = 0; i < 8; i++) {
            Vec3 corner = new Vec3((i & 1) == 0 ? -SKIN : SKIN, (i & 2) == 0 ? -SKIN : SKIN, (i & 4) == 0 ? -SKIN : SKIN);
            free = Math.min(free, reach(player, head.add(corner), beyond.add(corner)));
        }
        if (free < full) {
            return -1;
        }
        Vec3 across = Vec3.directionFromRotation(0F, at + 90F).scale(0.38 * scale);
        for (double h : new double[] {0.60, 0.92}) {
            for (int s = -1; s <= 1; s += 2) {
                Vec3 edge = feet.add(across.scale(s)).add(dir.scale(0.3)).add(0, MODEL_HEIGHT * h * scale, 0);
                if (reach(player, there, edge) < there.distanceTo(edge) - 0.01) {
                    return -1;
                }
            }
        }
        return d * Math.min(WIDE, free / full);
    }

    /** Quanto mundo há atrás de quem fala, de 0 (parede colada) a 1. */
    private static double openness(LocalPlayer player, float at, double d) {
        Vec3 from = feet.add(Vec3.directionFromRotation(0F, at).scale(d)).add(0, 1.5 * scale, 0);
        double sum = 0;
        int rays = 0;
        for (float turn : new float[] {-14F, -4F, 6F, 16F, 28F}) {
            for (float up : new float[] {-7F, 3F}) {
                sum += Math.sqrt(reach(player, from, from.add(Vec3.directionFromRotation(up, at + 180F + turn + 12F).scale(VIEW))) / VIEW);
                rays++;
            }
        }
        return sum / rays;
    }

    private static double reach(LocalPlayer player, Vec3 from, Vec3 to) {
        BlockHitResult hit = player.level().clip(new ClipContext(from, to, ClipContext.Block.VISUAL, ClipContext.Fluid.NONE, player));
        return hit.getType() == HitResult.Type.MISS ? from.distanceTo(to) : hit.getLocation().distanceTo(from);
    }

    private static float yawTo(Vec3 from, Vec3 to) {
        return (float) (Mth.atan2(-(to.x - from.x), to.z - from.z) * Mth.RAD_TO_DEG);
    }

    // --- A cada quadro ---

    public static void onRenderFrame(RenderFrameEvent.Pre event) {
        Minecraft mc = Minecraft.getInstance();
        long now = Util.getMillis();
        float seconds = Mth.clamp((now - lastFrame) / 1000F, 0F, 0.05F);
        lastFrame = now;
        if (npcId == -1) {
            return;
        }
        if (mc.level == null || mc.player == null) {
            reset();
            return;
        }
        leaving = !(mc.screen instanceof DialogueScreen);
        float leave = mc.player.hurtTime > 0 ? LEAVE_HURT : LEAVE;
        progress = Mth.clamp(progress + (leaving ? -seconds / leave : seconds / enterSeconds), 0F, 1F);
        if (leaving && progress <= 0F) {
            reset();
            return;
        }
        if (mc.level.getEntity(npcId) instanceof LivingEntity npc) {
            feet = npc.getPosition(event.getPartialTick().getGameTimeDeltaPartialTick(true));
            scale = npc.getScale();
        }
        shotSeconds += seconds;
        float creep = CREEP * Mth.clamp(shotSeconds / CREEP_SECONDS, 0F, 1F);
        zoom += (wantedZoom - creep - zoom) * (1F - (float) Math.exp(-2.2F * seconds));
        ConversationPose.frame(seconds, leaving);
        if (!handHidden) {
            // sem a mão, o jogo também não apaga a profundidade do mundo, que o desfoque precisa ler
            mc.gameRenderer.setRenderHand(false);
            handHidden = true;
        }
    }

    /** O lugar e o giro da câmera neste quadro ({@code CameraMixin}), a partir dos que ela teria. */
    public static Shot apply(Vec3 from, float fromYaw, float fromPitch, float fromFov) {
        if (!CameraConfig.talkCamera) {
            focus = (float) feet.add(0, 1.4 * scale, 0).subtract(from).dot(Vec3.directionFromRotation(fromPitch, fromYaw));
            position = from;
            return new Shot(from, fromYaw, fromPitch, fromFov);
        }
        Minecraft mc = Minecraft.getInstance();
        double aspect = mc.getWindow().getWidth() / (double) Math.max(1, mc.getWindow().getHeight());
        float fov = FOV;
        double d = Math.min(distance * zoom, room);
        Vec3 target;
        if (fromEyes) {
            target = from;
            d = Math.max(0.6, feet.subtract(from).horizontalDistance());
            fov = Mth.clamp((float) Math.toDegrees(2 * Math.atan(DISTANCE * scale * zoom * tan(FOV / 2) / d)), 24F, Math.max(24F, fromFov));
        } else {
            Vec3 dir = Vec3.directionFromRotation(0F, side);
            target = new Vec3(feet.x + dir.x * d, 0, feet.z + dir.z * d);
        }
        // quem fala no meio do espaço livre: a câmera vira para o lado do texto
        double turn = Math.atan(-freeCenter * aspect * tan(fov / 2));
        double depth = d * Math.cos(turn);
        float wantedYaw = yawTo(target, feet) + (float) Math.toDegrees(turn);
        float wantedPitch = 0F;
        double top = feet.y + MODEL_HEIGHT * scale + lift;
        if (fromEyes) {
            double middle = top - HEAD_AT * depth * tan(fov / 2);
            wantedPitch = (float) Math.toDegrees(Math.atan2(from.y - middle, depth));
        } else {
            target = new Vec3(target.x, top - HEAD_AT * depth * tan(fov / 2), target.z);
        }
        // a respiração de quem segura a câmera
        double t = Util.getMillis() / 1000.0;
        target = target.add(Vec3.directionFromRotation(0F, wantedYaw + 90F).scale(Math.sin(t * 0.53) * 0.010))
                .add(0, Math.sin(t * 0.71 + 1.3) * 0.007, 0);

        float s = strength();
        position = from.lerp(target, s);
        yaw = fromYaw + Mth.wrapDegrees(wantedYaw - fromYaw) * s;
        pitch = Mth.lerp(s, fromPitch, wantedPitch);
        focus = (float) Math.max(0.3, feet.add(0, 1.5 * scale, 0).subtract(position).dot(Vec3.directionFromRotation(pitch, yaw)));
        return new Shot(position, yaw, pitch, Mth.lerp(s, fromFov, fov));
    }

    public record Shot(Vec3 position, float yaw, float pitch, float fov) {}

    private static double tan(double degrees) {
        return Math.tan(Math.toRadians(degrees));
    }

    /** A lente do jogo antes da conversa; o {@code CameraMixin} roda antes do evento, então vale a do quadro anterior. */
    private static float ownFov = 70F;

    public static float ownFov() {
        return ownFov;
    }

    private static float shotFov = 70F;

    public static void shotFov(float fov) {
        shotFov = fov;
    }

    public static void onFov(ViewportEvent.ComputeFov event) {
        if (event.usedConfiguredFov()) {
            ownFov = (float) event.getFOV();
            if (npcId != -1 && CameraConfig.talkCamera) {
                event.setFOV(shotFov);
            }
        }
    }

    public static void onRenderHand(RenderHandEvent event) {
        if (npcId != -1) {
            event.setCanceled(true);
        }
    }

    /** O contorno do bloco que ficou debaixo da mira. */
    public static void onHighlight(RenderHighlightEvent.Block event) {
        if (npcId != -1) {
            event.setCanceled(true);
        }
    }

    /** Os nomes em cima das cabeças saem da cena: de perto, o de um vizinho atravessa a tela. */
    public static void onNameTag(RenderNameTagEvent event) {
        if (npcId != -1) {
            event.setCanRender(TriState.FALSE);
        }
    }

    public static void reset() {
        npcId = -1;
        progress = 0F;
        leaving = false;
        ConversationPose.reset();
        if (handHidden) {
            Minecraft.getInstance().gameRenderer.setRenderHand(true);
            handHidden = false;
        }
    }
}
