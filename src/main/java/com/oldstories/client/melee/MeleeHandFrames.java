package com.oldstories.client.melee;

import java.util.HashMap;
import java.util.Map;

import javax.annotation.Nullable;

import org.joml.Matrix4f;
import org.joml.Vector3f;

import com.mojang.blaze3d.vertex.PoseStack;
import com.oldstories.combat.melee.MeleeTrails;
import com.oldstories.combat.melee.WeaponFamilies;
import com.oldstories.combat.melee.WeaponFamily;

import net.minecraft.client.Minecraft;
import net.minecraft.client.resources.model.BakedModel;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.HumanoidArm;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemDisplayContext;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.phys.Vec3;

/**
 * Onde está a arma na mão de cada jogador, para o rastro (camada {@code blade}, ossos {@code player:main} e
 * {@code player:off}). Em vez de refazer a conta da animação, o desenho conta: logo antes do jogo desenhar o item na
 * mão em terceira pessoa (mixin {@code ItemInHandRendererMixin}; a primeira pessoa do golpe também desenha o modelo de
 * terceira), guarda a matriz do item já com a transformação de exibição dele, levada para o mundo.
 *
 * <p>O espaço do osso é o do modelo do item, com a origem no punho ({@link #GRIP}), sem escala. O rastro não estica a
 * lâmina (ela vai na frente do giro e apontaria para o lado e para trás): ele sai do peito na direção da ponta da arma
 * até o alcance, dentro da forma do golpe ({@link #world}).
 */
public final class MeleeHandFrames {
    private MeleeHandFrames() {}

    /** O punho no modelo do item de mão (o sprite em diagonal, cabo embaixo à esquerda). */
    public static final Vector3f GRIP = new Vector3f(4F / 16F, 4F / 16F, 0.5F);

    private record Frame(Matrix4f world, long tick) {}

    /** Por jogador: [mão principal, mão secundária]. */
    private static final Map<Integer, Frame[]> FRAMES = new HashMap<>();

    /** Chamado pelo mixin no começo do {@code ItemInHandRenderer.renderItem}. */
    public static void capture(LivingEntity entity, ItemStack stack, ItemDisplayContext ctx, boolean leftHand,
                               PoseStack pose) {
        if (!(entity instanceof Player player) || stack.isEmpty() || WeaponFamilies.familyOf(stack) == null
                || (ctx != ItemDisplayContext.THIRD_PERSON_RIGHT_HAND && ctx != ItemDisplayContext.THIRD_PERSON_LEFT_HAND)) {
            return;
        }
        Minecraft mc = Minecraft.getInstance();
        if (mc.level == null) {
            return;
        }
        BakedModel model = mc.getItemRenderer().getModel(stack, mc.level, entity, entity.getId());
        PoseStack copy = new PoseStack();
        copy.last().pose().set(pose.last().pose());
        model.applyTransform(ctx, copy, leftHand);
        copy.translate(-0.5F, -0.5F, -0.5F);
        copy.translate(GRIP.x, GRIP.y, GRIP.z);
        Vec3 cam = mc.gameRenderer.getMainCamera().getPosition();
        Matrix4f world = new Matrix4f().translation((float) cam.x, (float) cam.y, (float) cam.z)
                .mul(copy.last().pose());
        // sem a escala (item e modelo): os deslocamentos do rastro são em pixels do mundo (1/16 de bloco)
        float s = world.getScale(new Vector3f()).x;
        if (s > 1.0E-4F) {
            world.scale(1F / s);
        }
        boolean mainHand = leftHand == (player.getMainArm() == HumanoidArm.LEFT);
        FRAMES.computeIfAbsent(player.getId(), k -> new Frame[2])[mainHand ? 0 : 1] =
                new Frame(world, mc.level.getGameTime());
    }

    /** A ponta da arma, para a direção do rastro: a esta distância do punho, ao longo da lâmina (blocos). */
    private static final float TIP = 0.8F;
    /** O peito do jogador (fração da altura), de onde o alcance é medido para o rastro. */
    private static final double CHEST = 0.72;
    /** O rastro não sobe nem desce além disto (graus): o golpe acerta na altura do corpo. */
    private static final double PITCH_UP = 40.0;
    private static final double PITCH_DOWN = -30.0;
    /** Folga de gravação em volta do ativo (ticks). */
    private static final float LEAD = 0.25F;
    private static final float TRAIL = 0.6F;

    /**
     * O ponto do rastro no mundo (docs/COMBATE_CORPO_A_CORPO.md 15.6), ou null quando não é para gravar (fora do ativo
     * do golpe, ou a arma não foi desenhada há pouco).
     *
     * <p>{@code offsetPx} é um ponto ao longo da lâmina, em pixels, a partir do punho ({@code inner} e {@code outer} da
     * camada vezes a ponta do pacote, {@link MeleeTrails#tip}): só a distância conta. Arco e círculo: do peito na
     * direção da ponta da arma, até essa distância mais a mão (a ponta do pacote é o alcance), com o desvio para os
     * lados preso ao ângulo da forma e a inclinação presa à altura do corpo; a faixa varre a área que acerta. Linha
     * (estocada): uma faixa atravessada, da largura da forma, que avança do punho até o alcance no ativo.
     */
    @Nullable
    public static Vec3 world(Player player, String bone, Vec3 offsetPx, float partial) {
        Frame[] frames = FRAMES.get(player.getId());
        Minecraft mc = Minecraft.getInstance();
        if (frames == null || mc.level == null) {
            return null;
        }
        boolean off = MeleeTrails.OFF_HAND.equals(bone) || MeleeTrails.GLINT_OFF.equals(bone);
        Frame f = frames[off ? 1 : 0];
        if (f == null || mc.level.getGameTime() - f.tick > 2) {
            return null;
        }
        if (MeleeTrails.GLINT_MAIN.equals(bone) || MeleeTrails.GLINT_OFF.equals(bone)) {
            // o brilho do golpe carregado anda na própria lâmina, do punho à ponta
            float k = ClientWindup.glint(player, partial);
            if (k < 0F) {
                return null;
            }
            Vector3f at = f.world.transformPosition(new Vector3f((float) offsetPx.x, (float) offsetPx.y,
                    (float) offsetPx.z).mul(k / 16F));
            return new Vec3(at.x, at.y, at.z);
        }
        MeleeAnimator.SwingNow s = MeleeAnimator.swingNow(player, partial);
        if (s == null) {
            return null;
        }
        float start = s.w() + (off ? s.move().offhand().map(WeaponFamily.Offhand::delay).orElse(0) : 0);
        float e = s.elapsed();
        if (e < start - LEAD || e > start + s.a() + TRAIL) {
            return null;
        }
        WeaponFamily.Shape shape = s.move().shape();
        double total = MeleeTrails.length(s.family(), s.move());
        double frac = Mth.clamp(offsetPx.length() / 16.0 / Math.max(0.01, total), 0.0, 1.0);
        Vec3 chest = player.getPosition(partial).add(0, player.getBbHeight() * CHEST, 0);
        float yaw = player.getViewYRot(partial);
        float pitch = player.getViewXRot(partial);
        Vector3f gripW = f.world.transformPosition(new Vector3f());

        if (shape.type().equals("line")) {
            // a faixa atravessada avança do punho até o alcance ao longo do ativo
            double p = Mth.clamp((e - start) / Math.max(1F, s.a()), 0.0, 1.0);
            p = 1.0 - (1.0 - p) * (1.0 - p);
            Vec3 look = Vec3.directionFromRotation(pitch, yaw);
            double handDist = new Vec3(gripW.x, gripW.y, gripW.z).subtract(chest).dot(look);
            double dist = Mth.lerp(p, Math.max(0.3, handDist), shape.reach());
            Vec3 side = Vec3.directionFromRotation(0F, yaw - 90F);
            double lateral = (frac * 2.0 - 1.0) * shape.width() / 2.0;
            return chest.add(look.scale(dist)).add(side.scale(lateral));
        }

        Vector3f tipW = f.world.transformPosition(new Vector3f((float) MeleeTrails.BLADE.x, (float) MeleeTrails.BLADE.y,
                (float) MeleeTrails.BLADE.z).mul(TIP));
        Vec3 u = new Vec3(tipW.x, tipW.y, tipW.z).subtract(chest);
        double horiz = Math.sqrt(u.x * u.x + u.z * u.z);
        double uYaw = Math.toDegrees(Math.atan2(-u.x, u.z));
        double uPitch = Math.toDegrees(Math.atan2(u.y, Math.max(1.0E-4, horiz)));
        double half = halfAngle(shape);
        double rel = Mth.clamp(Mth.wrapDegrees(uYaw - yaw), -half, half);
        double py = Mth.clamp(uPitch, PITCH_DOWN, PITCH_UP);
        Vec3 dir = Vec3.directionFromRotation((float) -py, (float) (yaw + rel));
        return chest.add(dir.scale(frac * total + MeleeTrails.HAND));
    }

    /** Metade do ângulo da forma, vista de cima (graus). */
    private static double halfAngle(WeaponFamily.Shape shape) {
        return switch (shape.type()) {
            case "arc" -> shape.angle() / 2.0;
            case "circle" -> shape.offset() <= shape.radius() ? 90.0
                    : Math.toDegrees(Math.asin(shape.radius() / shape.offset()));
            default -> Math.toDegrees(Math.atan2(shape.width() / 2.0, Math.max(0.1, shape.reach())));
        };
    }

    /** O osso é do jogador ({@code player:main}, {@code player:off})? */
    public static boolean isPlayerBone(String bone) {
        return bone.startsWith("player:");
    }

    public static void reset() {
        FRAMES.clear();
    }
}
