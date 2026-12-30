package com.oldstories.client.camera;

import javax.annotation.Nullable;

import com.oldstories.client.ClientSmithing;
import com.oldstories.combat.CombatMode;
import com.oldstories.combat.melee.MeleeStrike;
import com.oldstories.combat.melee.WeaponFamilies;

import net.minecraft.Util;
import net.minecraft.client.CameraType;
import net.minecraft.client.Minecraft;
import net.minecraft.client.player.LocalPlayer;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.projectile.ProjectileUtil;
import net.minecraft.world.level.ClipContext;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.EntityHitResult;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;
import net.neoforged.neoforge.client.event.ClientTickEvent;
import net.neoforged.neoforge.client.event.RenderFrameEvent;
import net.neoforged.neoforge.client.event.ViewportEvent;

/**
 * A câmera de ombro (docs/CAMERA_OMBRO.md): a terceira pessoa de costas (F5) sai de trás do jogador e fica por cima de um ombro, com a
 * mira no meio da tela.
 *
 * <p><b>A mira não mente.</b> Golpes, projéteis e skills saem dos olhos do jogador, para onde ele olha; a câmera está ao
 * lado. Então o mouse gira só a câmera, e o jogador é virado, a cada quadro e a cada tick, para o ponto que está debaixo
 * da mira. O servidor lê o olhar de sempre: nenhuma regra muda. Andar continua sendo em relação à câmera
 * ({@code EntityMixin}, {@code LivingEntityMixin}).
 *
 * <p>Montado, planando, dormindo ou morto, a câmera volta para trás do jogador e o mouse volta a girar o olhar.
 */
public final class ShoulderCamera {
    private ShoulderCamera() {}

    /** Até onde a mira procura um bloco ou uma entidade; sem nada, o olhar converge aqui. */
    private static final double RANGE = 64.0;
    /** Bloco debaixo da mira mais perto que isto não vira mais o corpo: em combate, a parede ao lado não torce o golpe. */
    private static final double NEAR = 0.5;
    private static final double NEAR_COMBAT = 2.5;
    private static final double NEAR_ENTITY = 1.2;
    /** Em combate, a mira que passa raspando num mob converge na distância dele: cheio até o primeiro ângulo, nada no segundo. */
    private static final double FOCUS_RANGE = 24.0;
    private static final double FOCUS_FULL = 4.0;
    private static final double FOCUS_NONE = 14.0;

    private static final float CENTERED_DISTANCE = 4.0F;
    /** Meia largura do cubo da câmera ao procurar parede: para o lado e para trás (menor, para não raspar na primeira). */
    private static final double SIDE_SKIN = 0.2;
    private static final double BACK_SKIN = 0.12;
    /** Blocos por segundo com que a câmera volta depois de uma parede (na ida, é na hora). */
    private static final double SIDE_RETURN = 4.0;
    private static final double BACK_RETURN = 8.0;

    /** A terceira pessoa de costas é nossa agora. */
    private static boolean active;
    /** O mouse gira a câmera e o olhar segue a mira. */
    private static boolean steering;
    private static float yaw;
    private static float pitch;
    /** O último olhar que saiu daqui: se mudou por fora (teleporte, comando), a câmera acompanha. */
    private static float lookYaw;
    private static float lookPitch;

    private static float side;
    private static float height;
    private static float distance;
    private static double sideRoom;
    private static double backRoom;
    private static float eyeHeight;
    private static float eyeHeightO;
    private static long lastFrame;

    private static Vec3 position = Vec3.ZERO;
    /** O bloco ao alcance debaixo da mira, ou null. */
    @Nullable
    private static BlockHitResult block;
    /** Onde o caminho dos olhos até a mira bate antes da hora, ou null com ele livre. */
    @Nullable
    private static Vec3 obstacle;

    // --- O que os outros perguntam ---

    public static boolean isActive() {
        return active;
    }

    /** A câmera está solta do olhar (a mira aparece, o mouse e o andar são dela). */
    public static boolean isSteering() {
        return steering;
    }

    public static boolean steers(Entity entity) {
        return steering && entity == Minecraft.getInstance().player;
    }

    /** A direção de andar: a da câmera, se ela está solta. */
    public static float moveYaw(Entity entity, float own) {
        return steers(entity) ? yaw : own;
    }

    public static Vec3 position() {
        return position;
    }

    @Nullable
    static Vec3 obstacle() {
        return steering ? obstacle : null;
    }

    /** A câmera ficou dentro do corpo (canto apertado): ele não é desenhado. */
    public static boolean hidesBody(Entity entity) {
        return active && entity == Minecraft.getInstance().player
                && entity.getBoundingBox().inflate(0.2).contains(position);
    }

    // --- Entrada ---

    public static void swapSide() {
        if (active) {
            CameraConfig.swapSide();
        }
    }

    /** O mouse, na escala de {@code Entity.turn}. */
    public static void turn(double dYaw, double dPitch) {
        yaw += (float) dYaw * 0.15F;
        pitch = Mth.clamp(pitch + (float) dPitch * 0.15F, -90F, 90F);
    }

    // --- Quadro e tick ---

    /** Antes de o jogo e o combate lerem o olhar neste tick. */
    public static void onClientTickPre(ClientTickEvent.Pre event) {
        Minecraft mc = Minecraft.getInstance();
        refresh(mc, 1F);
        if (steering && !mc.isPaused()) {
            place(mc.player, 1F);
            aim(mc.player, 1F);
        }
    }

    public static void onClientTickPost(ClientTickEvent.Post event) {
        Minecraft mc = Minecraft.getInstance();
        if (mc.player != null && !mc.isPaused()) {
            eyeHeightO = eyeHeight;
            eyeHeight += (mc.player.getEyeHeight() - eyeHeight) * 0.5F;       // a mesma suavização da câmera do jogo
        }
    }

    public static void onRenderFrame(RenderFrameEvent.Pre event) {
        Minecraft mc = Minecraft.getInstance();
        long now = Util.getMillis();
        float seconds = Mth.clamp((now - lastFrame) / 1000F, 0F, 0.1F);
        lastFrame = now;
        LocalPlayer player = mc.player;
        float partial = player != null && mc.level != null && mc.level.tickRateManager().isEntityFrozen(player) ? 1F
                : event.getPartialTick().getGameTimeDeltaPartialTick(true);
        refresh(mc, partial);
        if (!active) {
            return;
        }
        ease(player, seconds);
        place(player, partial);
        if (steering) {
            aim(player, partial);
        }
    }

    /** O giro da câmera; o tremor dos efeitos soma depois. */
    public static void onCameraAngles(ViewportEvent.ComputeCameraAngles event) {
        if (steering) {
            event.setYaw(yaw);
            event.setPitch(pitch);
        }
    }

    private static void refresh(Minecraft mc, float partial) {
        LocalPlayer player = mc.player;
        boolean was = active;
        active = CameraConfig.enabled && player != null && mc.level != null && !player.isSpectator()
                && mc.getCameraEntity() == player && mc.options.getCameraType() == CameraType.THIRD_PERSON_BACK;
        if (!active) {
            steering = false;
            return;
        }
        boolean free = !centered(player) && !ClientSmithing.isViewLocked();
        if (free && steering) {
            yaw += Mth.wrapDegrees(player.getYRot() - lookYaw);
            pitch = Mth.clamp(pitch + player.getXRot() - lookPitch, -90F, 90F);
        } else {
            yaw = player.getViewYRot(partial);
            pitch = player.getViewXRot(partial);
        }
        steering = free;
        lookYaw = player.getYRot();
        lookPitch = player.getXRot();
        if (!was) {
            eyeHeight = eyeHeightO = player.getEyeHeight();
            side = wantedSide(player);
            height = wantedHeight(player);
            distance = wantedDistance(player);
            sideRoom = backRoom = RANGE;
        }
    }

    /** Sem combate possível: a câmera de costas do jogo serve melhor, e o olhar conduz a montaria e o planar. */
    private static boolean centered(LocalPlayer player) {
        return player.isPassenger() || player.isFallFlying() || player.isSleeping() || !player.isAlive();
    }

    static boolean inCombat(LocalPlayer player) {
        return CombatMode.isLocalActive() || WeaponFamilies.holdsMelee(player);
    }

    // --- Lugar ---

    private static float wantedSide(LocalPlayer player) {
        return centered(player) ? 0F : CameraConfig.side.sign * CameraConfig.shift;
    }

    private static float wantedHeight(LocalPlayer player) {
        return centered(player) ? 0F : CameraConfig.height;
    }

    private static float wantedDistance(LocalPlayer player) {
        return centered(player) ? CENTERED_DISTANCE
                : inCombat(player) ? CameraConfig.combatDistance : CameraConfig.distance;
    }

    private static void ease(LocalPlayer player, float seconds) {
        float k = 1F - (float) Math.exp(-10F * seconds);
        side += (wantedSide(player) - side) * k;
        height += (wantedHeight(player) - height) * k;
        distance += (wantedDistance(player) - distance) * k;
        sideRoom += SIDE_RETURN * seconds;
        backRoom += BACK_RETURN * seconds;
    }

    private static Vec3 eye(LocalPlayer player, float partial) {
        return new Vec3(Mth.lerp(partial, player.xo, player.getX()),
                Mth.lerp(partial, player.yo, player.getY()) + Mth.lerp(partial, eyeHeightO, eyeHeight),
                Mth.lerp(partial, player.zo, player.getZ()));
    }

    /**
     * Dos olhos para o lado e só depois para trás, cada trecho até onde há espaço: com uma parede nas costas a câmera chega
     * perto mas continua ao lado, e o corpo não entra na frente da mira.
     */
    private static void place(LocalPlayer player, float partial) {
        float scale = player.getScale();
        Vec3 eye = eye(player, partial);
        Vec3 shift = Vec3.directionFromRotation(0F, yaw + 90F).scale(side * scale).add(0, height * scale, 0);
        double wide = shift.length();
        Vec3 shoulder = eye;
        if (wide > 1.0E-3) {
            sideRoom = Math.min(sideRoom, room(player, eye, shift, wide, SIDE_SKIN));
            shoulder = eye.add(shift.scale(sideRoom / wide));
        }
        Vec3 back = Vec3.directionFromRotation(pitch, yaw).scale(-1);
        backRoom = Math.min(backRoom, room(player, shoulder, back, distance * scale, BACK_SKIN));
        position = shoulder.add(back.scale(backRoom));
    }

    /** Quanto um cubo de meia largura {@code skin} anda de {@code from} em {@code dir} antes de encostar num bloco. */
    private static double room(LocalPlayer player, Vec3 from, Vec3 dir, double length, double skin) {
        Vec3 unit = dir.normalize();
        double best = length;
        for (int i = 0; i < 9; i++) {                       // os oito cantos e o meio
            Vec3 a = i == 8 ? from : from.add((i & 1) == 0 ? -skin : skin, (i & 2) == 0 ? -skin : skin,
                    (i & 4) == 0 ? -skin : skin);
            BlockHitResult hit = player.level().clip(new ClipContext(a, a.add(unit.scale(length)),
                    ClipContext.Block.VISUAL, ClipContext.Fluid.NONE, player));
            if (hit.getType() != HitResult.Type.MISS) {
                best = Math.min(best, hit.getLocation().subtract(a).dot(unit) - (i == 8 ? skin : 0));
            }
        }
        return Math.max(0, best);
    }

    // --- Mira ---

    /**
     * Vira o jogador para o ponto debaixo da mira. O raio da câmera começa na altura do ombro: o que está entre ela e o
     * jogador não conta.
     */
    private static void aim(LocalPlayer player, float partial) {
        Vec3 eye = eye(player, partial);
        Vec3 dir = Vec3.directionFromRotation(pitch, yaw);
        Vec3 start = position.add(dir.scale(Math.max(0, eye.subtract(position).dot(dir))));
        boolean combat = inCombat(player);

        double depth = clip(player, start, dir, RANGE, ClipContext.Block.COLLIDER);
        double reach = player.blockInteractionRange();
        BlockHitResult near = player.level().clip(new ClipContext(start, start.add(dir.scale(reach + 1)),
                ClipContext.Block.OUTLINE, ClipContext.Fluid.NONE, player));
        block = near.getType() != HitResult.Type.MISS && near.getLocation().closerThan(eye, reach) ? near : null;
        if (block != null && !combat) {
            depth = Math.min(depth, near.getLocation().distanceTo(start));   // fora de combate, capim e flor também
        }

        Vec3 end = start.add(dir.scale(depth));
        EntityHitResult hit = ProjectileUtil.getEntityHitResult(player, start, end, new AABB(start, end).inflate(1.0),
                e -> !e.isSpectator() && e.isPickable() && !(e instanceof LivingEntity l && !l.isAlive()), depth * depth);
        Vec3 target;
        if (hit != null) {
            depth = hit.getLocation().distanceTo(start);
            if (block != null && near.getLocation().distanceTo(start) > depth) {
                block = null;
            }
            target = onEntity(eye, start.add(dir.scale(Math.max(depth, NEAR_ENTITY))), hit.getEntity().getBoundingBox());
        } else {
            double inverse = 1.0 / Math.max(depth, combat ? NEAR_COMBAT : NEAR);
            target = start.add(dir.scale(1.0 / (combat ? focus(player, start, dir, depth, inverse) : inverse)));
        }
        look(player, target.subtract(eye));
        obstacle = combat ? obstacle(player, eye, target, start, dir, depth) : null;
    }

    private static double clip(LocalPlayer player, Vec3 start, Vec3 dir, double range, ClipContext.Block shape) {
        BlockHitResult hit = player.level().clip(new ClipContext(start, start.add(dir.scale(range)), shape,
                ClipContext.Fluid.NONE, player));
        return hit.getType() == HitResult.Type.MISS ? range : hit.getLocation().distanceTo(start);
    }

    /** O ponto da mira na entidade; colado nela, o raio dos olhos pode passar ao lado: aí vale o meio do corpo. */
    private static Vec3 onEntity(Vec3 eye, Vec3 target, AABB box) {
        Vec3 to = target.subtract(eye);
        if (box.contains(eye) || box.clip(eye, eye.add(to.scale(1 + 4 / Math.max(0.1, to.length())))).isPresent()) {
            return target;
        }
        Vec3 center = box.getCenter();
        return new Vec3(center.x, Mth.clamp(target.y, box.minY, box.maxY), center.z);
    }

    /**
     * A mira ao lado de um mob (adiantando o tiro, ou o golpe largo que não precisa do centro) converge na distância dele, não
     * na da parede do fundo, senão o projétil passaria afastado da mira justo onde ele está. A passagem é gradual com o
     * ângulo, na inversa da distância (o desvio do olhar é proporcional a ela): o corpo não dá tranco.
     */
    private static double focus(LocalPlayer player, Vec3 start, Vec3 dir, double depth, double inverse) {
        Vec3 right = Vec3.directionFromRotation(0F, yaw + 90F);
        Vec3 up = Vec3.directionFromRotation(pitch - 90F, yaw);
        AABB box = new AABB(start, start.add(dir.scale(Math.min(depth, FOCUS_RANGE)))).inflate(6.0);
        double best = 0;
        double result = inverse;
        for (LivingEntity e : player.level().getEntitiesOfClass(LivingEntity.class, box,
                e -> MeleeStrike.isTarget(player, e))) {
            Vec3 to = e.getBoundingBox().getCenter().subtract(start);
            double far = to.dot(dir);
            double front = Math.max(NEAR_ENTITY, far - e.getBbWidth() / 2.0);
            if (far < 0.5 || front > depth) {
                continue;
            }
            double x = Math.max(0, Math.abs(to.dot(right)) - e.getBbWidth() / 2.0);
            double y = Math.max(0, Math.abs(to.dot(up)) - e.getBbHeight() / 2.0);
            double off = Math.toDegrees(Math.atan2(Math.sqrt(x * x + y * y), far));
            double weight = 1.0 - Mth.smoothstep(Mth.clamp((off - FOCUS_FULL) / (FOCUS_NONE - FOCUS_FULL), 0, 1));
            if (weight > best && player.hasLineOfSight(e)) {
                best = weight;
                result = Mth.lerp(weight, inverse, 1.0 / front);
            }
        }
        return result;
    }

    private static void look(LocalPlayer player, Vec3 to) {
        double flat = to.horizontalDistance();
        if (flat > 1.0E-4) {
            float wanted = (float) (Mth.atan2(-to.x, to.z) * Mth.RAD_TO_DEG);
            player.setYRot(player.getYRot() + Mth.wrapDegrees(wanted - player.getYRot()));
        }
        player.setXRot(Mth.clamp((float) (-Mth.atan2(to.y, flat) * Mth.RAD_TO_DEG), -90F, 90F));
        lookYaw = player.getYRot();
        lookPitch = player.getXRot();
    }

    /** A câmera vê por cima de um canto que os olhos não vencem: onde o golpe bateria de verdade. */
    @Nullable
    private static Vec3 obstacle(LocalPlayer player, Vec3 eye, Vec3 target, Vec3 start, Vec3 dir, double depth) {
        BlockHitResult hit = player.level().clip(new ClipContext(eye, target, ClipContext.Block.COLLIDER,
                ClipContext.Fluid.NONE, player));
        return hit.getType() != HitResult.Type.MISS && hit.getLocation().subtract(start).dot(dir) < depth - 0.5
                ? hit.getLocation() : null;
    }

    /**
     * O bloco para usar e quebrar é o que está debaixo da mira, se os olhos também o veem. Quase sempre é o que o olhar já
     * dá; muda de muito perto, onde o corpo não vira tudo ({@link #NEAR_COMBAT}).
     */
    @Nullable
    public static BlockHitResult pickedBlock(float partial) {
        LocalPlayer player = Minecraft.getInstance().player;
        if (!steering || block == null || player == null) {
            return null;
        }
        Vec3 eye = player.getEyePosition(partial);
        Vec3 to = block.getLocation().subtract(eye);
        BlockHitResult seen = player.level().clip(new ClipContext(eye, eye.add(to.scale(1 + 0.05 / Math.max(0.05, to.length()))),
                ClipContext.Block.OUTLINE, ClipContext.Fluid.NONE, player));
        return seen.getType() == HitResult.Type.BLOCK && seen.getBlockPos().equals(block.getBlockPos()) ? block : null;
    }

    public static void reset() {
        active = false;
        steering = false;
        block = null;
        obstacle = null;
    }
}
