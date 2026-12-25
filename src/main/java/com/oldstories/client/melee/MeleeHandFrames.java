package com.oldstories.client.melee;

import java.util.HashMap;
import java.util.Map;

import javax.annotation.Nullable;

import org.joml.Matrix4f;
import org.joml.Vector3f;
import org.joml.Vector4f;

import com.mojang.blaze3d.systems.RenderSystem;
import com.mojang.blaze3d.vertex.PoseStack;
import com.oldstories.combat.melee.BoneFx;
import com.oldstories.combat.melee.MeleeTrails;
import com.oldstories.combat.melee.ShieldBlock;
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

    /**
     * @param world para o mundo; na mão em primeira pessoa ({@code own}), para o espaço da câmera (ela é desenhada depois do
     *              mundo: a posição é a do quadro anterior, e a câmera de agora a corrige)
     * @param scale a escala tirada da matriz
     * @param lens  a projeção com que a mão foi desenhada (só {@code own}): FOV fixo, diferente da do mundo
     */
    private record Frame(Matrix4f world, long tick, boolean own, float scale, @Nullable Matrix4f lens) {}

    /** A inversa da projeção do mundo no último quadro (FOV do jogador, balanço da câmera, tontura), ou null. */
    @Nullable
    private static Matrix4f worldLens;

    /** Chamado a cada quadro, antes de qualquer efeito: a projeção com que o mundo está sendo desenhado. */
    public static void worldProjection(Matrix4f projection) {
        worldLens = new Matrix4f(projection).invert();
    }

    /**
     * A arma deste osso está sendo desenhada pela mão da primeira pessoa? Ela sai depois do mundo e por cima dele, então o
     * que fica colado nela tem de sair junto ({@link WeaponPoints#draw}).
     */
    public static boolean inHandPass(Player player, String bone) {
        if (!bone.startsWith(BoneFx.BLADE) && !bone.startsWith(BoneFx.EDGE)) {
            return false;
        }
        Frame[] hands = FRAMES.get(player.getId());
        Frame hand = hands == null ? null : hands[bone.endsWith("_off") ? 1 : 0];
        return fresh(hand, Minecraft.getInstance()) && hand.own;
    }

    /** Por jogador: [mão principal, mão secundária]. */
    private static final Map<Integer, Frame[]> FRAMES = new HashMap<>();

    private static final int HEAD = 0;
    private static final int ARM = 1;
    private static final int ARM_OFF = 2;
    /** Por jogador: a cabeça e os braços do modelo ({@link BodyAnchorLayer}), em blocos do modelo. */
    private static final Map<Integer, Frame[]> BODY = new HashMap<>();

    /** Chamado pela camada do corpo: a matriz de uma parte do modelo já posada. */
    static void captureBody(Player player, int part, PoseStack pose) {
        Minecraft mc = Minecraft.getInstance();
        if (mc.level == null || mc.screen != null && player == mc.player && mc.options.getCameraType().isFirstPerson()) {
            return;                                     // o boneco do inventário não está no mundo
        }
        Vec3 cam = mc.gameRenderer.getMainCamera().getPosition();
        BODY.computeIfAbsent(player.getId(), k -> new Frame[3])[part] = new Frame(new Matrix4f().translation((float) cam.x,
                (float) cam.y, (float) cam.z).mul(pose.last().pose()), mc.level.getGameTime(), false, 1F, null);
    }

    static void captureModel(Player player, net.minecraft.client.model.HumanoidModel<?> model, PoseStack pose) {
        boolean left = player.getMainArm() == HumanoidArm.LEFT;
        net.minecraft.client.model.geom.ModelPart[] parts = {model.head, left ? model.leftArm : model.rightArm,
            left ? model.rightArm : model.leftArm};
        for (int i = 0; i < parts.length; i++) {
            pose.pushPose();
            parts[i].translateAndRotate(pose);
            captureBody(player, i, pose);
            pose.popPose();
        }
    }

    /** O item é desenhado na mão, no mundo: não numa tela, nem no boneco do inventário. */
    static boolean inWorld(Player player, ItemDisplayContext ctx) {
        Minecraft mc = Minecraft.getInstance();
        if (mc.level == null) {
            return false;
        }
        return ctx.firstPerson() || (ctx == ItemDisplayContext.THIRD_PERSON_RIGHT_HAND
                || ctx == ItemDisplayContext.THIRD_PERSON_LEFT_HAND) && !(mc.screen != null && player == mc.player
                && mc.options.getCameraType().isFirstPerson() && MeleeAnimator.swingNow(player, 0F) == null);
    }

    /** Chamado pelo mixin no começo do {@code ItemInHandRenderer.renderItem}. */
    public static void capture(LivingEntity entity, ItemStack stack, ItemDisplayContext ctx, boolean leftHand,
                               PoseStack pose) {
        if (!(entity instanceof Player player) || stack.isEmpty()
                || WeaponFamilies.familyOf(stack) == null && ShieldBlock.shieldOf(stack) == null) {
            return;
        }
        if (!inWorld(player, ctx)) {
            return;
        }
        boolean own = ctx.firstPerson();
        Minecraft mc = Minecraft.getInstance();
        BakedModel model = mc.getItemRenderer().getModel(stack, mc.level, entity, entity.getId());
        PoseStack copy = new PoseStack();
        copy.last().pose().set(pose.last().pose());
        model.applyTransform(ctx, copy, leftHand);
        copy.translate(-0.5F, -0.5F, -0.5F);
        copy.translate(GRIP.x, GRIP.y, GRIP.z);
        Vec3 cam = mc.gameRenderer.getMainCamera().getPosition();
        Matrix4f world = own
                ? new Matrix4f().rotation(mc.gameRenderer.getMainCamera().rotation()).invert().mul(copy.last().pose())
                : new Matrix4f().translation((float) cam.x, (float) cam.y, (float) cam.z).mul(copy.last().pose());
        // sem a escala (item e modelo): os deslocamentos do rastro são em pixels do mundo (1/16 de bloco)
        float s = world.getScale(new Vector3f()).x;
        if (s > 1.0E-4F) {
            world.scale(1F / s);
        }
        boolean mainHand = leftHand == (player.getMainArm() == HumanoidArm.LEFT);
        FRAMES.computeIfAbsent(player.getId(), k -> new Frame[2])[mainHand ? 0 : 1] =
                new Frame(world, mc.level.getGameTime(), own, s,
                        own ? new Matrix4f(RenderSystem.getProjectionMatrix()) : null);
    }

    /** O ponto {@code px} (pixels) do espaço guardado, no mundo de agora. */
    private static Vec3 at(Frame f, Vec3 px) {
        Vector3f p = f.world.transformPosition(new Vector3f((float) px.x, (float) px.y, (float) px.z).div(16F));
        if (!f.own) {
            return new Vec3(p.x, p.y, p.z);
        }
        if (f.lens != null && worldLens != null) {
            // a mão tem FOV e balanço próprios: o ponto do mundo que aparece no mesmo lugar da tela
            Vector4f q = worldLens.transform(f.lens.transform(new Vector4f(p, 1F)));
            if (q.w > 1.0E-6F && q.z / q.w < 0F) {
                p.set(q.x / q.w, q.y / q.w, q.z / q.w);
            }
        }
        var camera = Minecraft.getInstance().gameRenderer.getMainCamera();
        camera.rotation().transform(p);
        return camera.getPosition().add(p.x, p.y, p.z);
    }

    private static boolean fresh(@Nullable Frame f, Minecraft mc) {
        return f != null && mc.level != null && mc.level.getGameTime() - f.tick <= 2;
    }

    /** A origem do arquivo do modelo, em relação ao punho ({@link #GRIP}), em pixels. */
    private static final Vec3 MODEL_ORIGIN = new Vec3(-4, -4, -8);
    /** Do ombro ao punho no modelo do jogador, e o passo para o lado de fora (pixels). */
    private static final double ARM_LENGTH = 10.0;
    private static final double MODEL_SCALE = 0.9375;

    /** Os pontos do corpo que valem o tempo todo ({@code com.oldstories.combat.melee.BoneFx}); null = não dá para saber agora. */
    @Nullable
    private static Vec3 body(Player player, String bone, Vec3 px, float partial) {
        Minecraft mc = Minecraft.getInstance();
        boolean off = bone.endsWith("_off") || bone.equals(BoneFx.SHIELD) || bone.startsWith(BoneFx.RIVET);
        Frame[] hands = FRAMES.get(player.getId());
        Frame hand = hands == null ? null : hands[off ? 1 : 0];
        Frame[] body = BODY.get(player.getId());
        if (bone.startsWith(BoneFx.BLADE) || bone.startsWith(BoneFx.EDGE)) {
            Vec3 p = WeaponPoints.at(player, off ? player.getOffhandItem() : player.getMainHandItem(),
                    bone.startsWith(BoneFx.EDGE), px.length() / 16.0);
            return fresh(hand, mc) ? at(hand, p.add(MODEL_ORIGIN).scale(hand.scale)) : null;
        }
        if (bone.startsWith(BoneFx.RIVET)) {
            var points = ShieldPoints.of(player.getOffhandItem(), bone);
            return fresh(hand, mc) && !points.isEmpty() ? at(hand, points.get(0).add(MODEL_ORIGIN).scale(hand.scale)) : null;
        }
        if (bone.equals(BoneFx.SHIELD)) {
            return fresh(hand, mc) ? at(hand, px.add(MODEL_ORIGIN).scale(hand.scale)) : null;
        }
        float yaw = Mth.rotLerp(partial, player.yBodyRotO, player.yBodyRot);
        if (bone.startsWith(BoneFx.ARM)) {
            double k = px.length() / 16.0;
            Frame arm = body == null ? null : body[off ? ARM_OFF : ARM];
            boolean right = off == (player.getMainArm() == HumanoidArm.LEFT);
            if (fresh(arm, mc)) {
                return at(arm, new Vec3(right ? -1 : 1, ARM_LENGTH * k, 0));
            }
            if (!fresh(hand, mc)) {
                return null;
            }
            Vec3 shoulder = player.getPosition(partial).add(0, 22.0 / 16.0 * MODEL_SCALE, 0)
                    .add(Vec3.directionFromRotation(0F, yaw + (right ? 90F : -90F)).scale(6.0 / 16.0 * MODEL_SCALE));
            return shoulder.lerp(at(hand, Vec3.ZERO), Math.min(1.0, k));
        }
        if (bone.equals(BoneFx.HEAD)) {
            Frame head = body == null ? null : body[HEAD];
            if (fresh(head, mc)) {
                return at(head, px);
            }
            float headYaw = player.getViewYRot(partial);
            float pitch = player.getViewXRot(partial);
            Vec3 p = Vec3.directionFromRotation(0F, headYaw - 90F).scale(px.x)
                    .add(Vec3.directionFromRotation(pitch - 90F, headYaw).scale(-px.y))
                    .add(Vec3.directionFromRotation(pitch, headYaw).scale(-px.z)).scale(MODEL_SCALE / 16.0);
            return player.getPosition(partial).add(0, 1.5 * MODEL_SCALE - (player.isCrouching() ? 0.35 : 0.0), 0).add(p);
        }
        return null;
    }

    /** A ponta da arma, para a direção do rastro: a esta distância do punho, ao longo da lâmina (blocos). */
    private static final float TIP = 0.8F;
    /** O peito do jogador (fração da altura), de onde o alcance é medido para o rastro. */
    private static final double CHEST = 0.72;
    /** O rastro não sobe nem desce além disto (graus): o golpe acerta na altura do corpo. A skill abre com {@code sweep}. */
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
        if (bone.equals(BoneFx.BODY)) {
            return player.getPosition(partial).add(0, offsetPx.y / 16.0, 0);
        }
        if (bone.startsWith(BoneFx.BLADE) || bone.startsWith(BoneFx.EDGE) || bone.startsWith(BoneFx.ARM) || bone.equals(BoneFx.SHIELD)
                || bone.startsWith(BoneFx.RIVET) || bone.equals(BoneFx.HEAD)) {
            return body(player, bone, offsetPx, partial);
        }
        Frame[] frames = FRAMES.get(player.getId());
        Minecraft mc = Minecraft.getInstance();
        if (frames == null || mc.level == null) {
            return null;
        }
        boolean off = MeleeTrails.OFF_HAND.equals(bone) || MeleeTrails.GLINT_OFF.equals(bone);
        Frame f = frames[off ? 1 : 0];
        if (f == null || f.own || mc.level.getGameTime() - f.tick > 2) {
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
        var sweep = s.sweep();
        if (sweep != null ? e < sweep.from() || e > sweep.to() : e < start - LEAD || e > start + s.a() + TRAIL) {
            return null;
        }
        WeaponFamily.Shape shape = s.move().shape();
        double total = MeleeTrails.length(s.family(), s.move());
        double frac = Mth.clamp(offsetPx.length() / 16.0 / Math.max(0.01, total), 0.0, 1.0);
        Vec3 chest = player.getPosition(partial).add(0, player.getBbHeight() * CHEST, 0);
        float yaw = player.getViewYRot(partial);
        float pitch = player.getViewXRot(partial);
        Vector3f gripW = f.world.transformPosition(new Vector3f());

        if (shape.type().equals("line") && sweep == null) {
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
        double turn = Mth.wrapDegrees(uYaw - yaw);
        if (sweep != null && Math.abs(turn) > 90.0 && uPitch > 0.0) {
            turn = Mth.wrapDegrees(turn + 180.0);           // a ponta passou por cima da cabeça
            uPitch = 180.0 - uPitch;
        }
        double rel = Mth.clamp(turn, -half, half);
        double py = sweep != null ? Mth.clamp(uPitch, -sweep.down(), sweep.up()) : Mth.clamp(uPitch, PITCH_DOWN, PITCH_UP);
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
        BODY.clear();
        worldLens = null;
    }
}
