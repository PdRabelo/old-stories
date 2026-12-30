package com.oldstories.lab.corpo;

import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.UUID;

import com.mojang.authlib.GameProfile;
import com.oldstories.combat.CombatMode;
import com.oldstories.combat.DodgeImpulse;
import com.oldstories.combat.melee.DashMotion;
import com.oldstories.combat.melee.DashServer;
import com.oldstories.combat.melee.LeapMotion;
import com.oldstories.combat.melee.LeapServer;
import com.oldstories.combat.melee.WindupMotion;
import com.oldstories.combat.melee.MeleeLunge;
import com.oldstories.combat.melee.MeleeMachine;
import com.oldstories.combat.melee.MeleeRules;
import com.oldstories.combat.melee.MeleeServer;
import com.oldstories.combat.melee.ShieldBlock;
import com.oldstories.combat.melee.WeaponFamilies;
import com.oldstories.lab.InputFrame;
import com.oldstories.network.DashPayload;
import com.oldstories.network.DashStopPayload;
import com.oldstories.network.SkillAnimPayload;
import com.oldstories.network.LeapPayload;
import com.oldstories.network.WindupPayload;
import com.oldstories.network.SyncStatsPayload;
import com.oldstories.skill.SkillManager;

import io.netty.channel.embedded.EmbeddedChannel;
import net.minecraft.network.DisconnectionDetails;
import net.minecraft.network.chat.Component;
import net.minecraft.network.protocol.Packet;
import net.minecraft.network.protocol.common.ClientboundCustomPayloadPacket;
import net.minecraft.network.protocol.common.ClientboundKeepAlivePacket;
import net.minecraft.network.protocol.common.ServerboundKeepAlivePacket;
import net.minecraft.network.protocol.game.ClientboundExplodePacket;
import net.minecraft.network.protocol.game.ClientboundPlayerPositionPacket;
import net.minecraft.network.protocol.game.ClientboundSetEntityMotionPacket;
import net.minecraft.network.protocol.game.ClientboundUpdateAttributesPacket;
import net.minecraft.network.protocol.game.ServerboundAcceptTeleportationPacket;
import net.minecraft.network.protocol.game.ServerboundMovePlayerPacket;
import net.minecraft.network.protocol.game.ServerboundPlayerActionPacket;
import net.minecraft.network.protocol.game.ServerboundPlayerCommandPacket;
import net.minecraft.network.protocol.game.ServerboundUseItemPacket;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.world.InteractionHand;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ClientInformation;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.server.network.CommonListenerCookie;
import net.minecraft.tags.FluidTags;
import net.minecraft.core.Holder;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.util.Mth;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntitySelector;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.Pose;
import net.minecraft.world.entity.RelativeMovement;
import net.minecraft.world.entity.ai.attributes.Attribute;
import net.minecraft.world.entity.ai.attributes.AttributeInstance;
import net.minecraft.world.entity.ai.attributes.AttributeModifier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.GameType;
import net.minecraft.world.phys.Vec3;
import net.neoforged.neoforge.common.NeoForgeMod;
import net.neoforged.neoforge.fluids.FluidType;
import net.neoforged.neoforge.network.registration.NetworkRegistry;

/**
 * O jogador falso do laboratório de combate (docs/LAB_COMBATE.md 4.2 e 4.3).
 *
 * <p><b>O fantasma e o corpo (conferido no código do motor, 2026-12-18).</b> No servidor, um jogador real é um
 * "fantasma": o {@code ServerGamePacketListenerImpl.tick()} roda o {@code doTick()} dele com entrada zero (física
 * sem teclas, mais toda a lógica de jogador do servidor) e depois o devolve à última posição que o cliente mandou.
 * Quem anda de verdade é o corpo no cliente. O empurrão de um golpe é aplicado à velocidade do fantasma; o
 * {@code ServerEntity} só manda essa velocidade ao cliente no tick seguinte, depois de um passo de física do
 * fantasma, e ela substitui a velocidade que o corpo tinha. Por isso este bot não roda o {@code doTick()} com as
 * teclas: ele refaz as três partes, cada uma na fase em que acontece no jogo real.
 * <ol>
 *   <li><b>A, a rede do servidor</b> ({@link #serverNetworkTick}, no fim do tick): o {@code tick()} real do
 *       {@code ServerGamePacketListenerImpl}: fantasma, lógica do servidor, volta à posição, keep-alive.</li>
 *   <li><b>B, o tick do cliente</b> ({@link #clientTick}, antes do tick seguinte): os pacotes que o cliente recebeu,
 *       as teclas do mod (esquiva por {@link DodgeImpulse}, skill, modo de combate), a entrada
 *       ({@link ClientInputPort}) e a física do corpo com a velocidade do corpo.</li>
 *   <li><b>C, os pacotes do cliente</b> ({@link #deliverToServer}): o que o cliente mandou entra pelos handlers reais
 *       do servidor (movimento, comandos de correr e agachar, teleporte aceito, keep-alive) ou pelos mesmos
 *       pontos de entrada que os payloads do mod chamam ({@code SkillManager.tryUse}, {@code tryDodge},
 *       {@code CombatMode.setActive}).</li>
 * </ol>
 * Fora do tick B, a velocidade da entidade é a do fantasma (a que o servidor vê); a do corpo fica guardada aqui.
 */
public class BotPlayer extends ServerPlayer {
    private final BotConnection botConnection;
    private final ClientInputPort input = new ClientInputPort();
    private final DodgeImpulse.Gate dodgeGate = new DodgeImpulse.Gate();
    private boolean autoJump;   // opção do jogador; desligada por padrão no bot
    /** Experimento de interferência entre bots (LabRunner/SpeedTest): roda o B sem a física do corpo. */
    public boolean skipPhysicsForExperiment;
    /** Experimento: o que o cliente manda nunca chega ao servidor (sem C). */
    public boolean dropPacketsForExperiment;
    private int pingTicks;      // atraso de cada sentido, em ticks (4.4)

    // A visão do cliente (o que a última sincronia contou)
    /**
     * Os atributos como o cliente os conhece: o servidor só manda o pacote de atributos no intervalo de atualização
     * do jogador ({@code ServerEntity.sendChanges}, a cada 2 ticks) e o cliente aplica a corrida na hora. A física do
     * corpo lê daqui (conferido na suíte: a lentidão de conjurar chega 1 tick depois ao cliente).
     */
    private final Map<Holder<Attribute>, AttributeInstance> viewAttributes = new HashMap<>();
    private boolean inBody;
    private static final AttributeModifier SPRINT_MODIFIER = new AttributeModifier(
            ResourceLocation.withDefaultNamespace("sprinting"), 0.3F, AttributeModifier.Operation.ADD_MULTIPLIED_TOTAL);
    private float viewStamina;
    private float viewDodgeDistance;
    /** Os números do personagem como o cliente os conhece (velocidade de ataque do corpo a corpo). */
    private Map<String, Float> viewStats = Map.of();

    // O corpo a corpo do lado do cliente (ClientMelee): a mesma máquina, as mesmas entradas
    private final MeleeMachine melee = new MeleeMachine();
    /** A corrida de uma skill em andamento (ClientDash), ou null. */
    private DashMotion dash;
    /** O golpe carregado em andamento (ClientWindup), ou null. */
    private WindupMotion windup;
    private LeapMotion leap;
    private boolean attackHeld;
    private boolean blockHeld;
    private int useSequence;
    private final MeleeMachine.Listener meleeListener = new MeleeMachine.Listener() {
        @Override
        public void activeTick(MeleeMachine.Swing swing, int group, int tick) {
            if (group == 0 && tick == 0) {
                MeleeMachine.applyStep(BotPlayer.this, swing.move().step());     // o passo é do corpo
            }
        }

        @Override
        public void started(MeleeMachine.Swing swing) {
            MeleeLunge.apply(BotPlayer.this, swing.move());                       // o puxão também
        }
    };
    private boolean viewCombatMode;

    // O corpo (lado do cliente)
    private Vec3 bodyPos;
    private Vec3 bodyVel = Vec3.ZERO;
    private boolean bodyOnGround;
    private boolean bodyHorizontalCollision;
    private boolean bodyMinorHorizontalCollision;
    private boolean bodyVerticalCollision;
    private boolean bodyVerticalCollisionBelow;
    private Pose bodyPose = Pose.STANDING;
    // o "olho na água" do corpo: o cliente lê o do próprio tick anterior no começo do Player.tick
    private FluidType bodyFluidOnEyes = NeoForgeMod.EMPTY_TYPE.value();
    private boolean bodyWasEyeInWater;
    private boolean bodyWasUnderwater;
    private int bodyNoJumpDelay;
    private float bodyYaw;
    private float bodyPitch;
    private boolean bodySprinting;

    // O que o cliente já contou ao servidor (LocalPlayer.wasSprinting, wasShiftKeyDown, xLast...)
    private boolean sentSprinting;
    private boolean sentShift;
    private double xLast;
    private double yLast;
    private double zLast;
    private float yRotLast;
    private float xRotLast;
    private int positionReminder;
    private boolean lastOnGround;

    // As filas de rede (o tick em que cada coisa chega do outro lado)
    private final ArrayDeque<Timed<Packet<?>>> down = new ArrayDeque<>();
    private final ArrayDeque<Timed<Runnable>> up = new ArrayDeque<>();
    private long clientTicks;

    private record Timed<T>(long due, T value) {}

    /** Eventos do último tick de cliente, para o rastro (velocidade recebida, teleporte, esquiva). */
    private final List<String> tickEvents = new ArrayList<>();

    protected BotPlayer(MinecraftServer server, ServerLevel level, GameProfile profile, ClientInformation info,
                        BotConnection connection) {
        super(server, level, profile, info);
        this.botConnection = connection;
    }

    /** Cria o bot e o faz entrar pelo caminho normal de login (eventos do mod montam classe, stats e skills). */
    public static BotPlayer join(MinecraftServer server, ServerLevel level, String name, UUID uuid) {
        forgetSavedData(server, uuid);   // todo bot entra limpo: nada da passada anterior (efeitos, vida, stats)
        GameProfile profile = new GameProfile(uuid, name);
        CommonListenerCookie cookie = CommonListenerCookie.createInitial(profile, false);
        BotConnection connection = new BotConnection();
        new EmbeddedChannel(connection);
        NetworkRegistry.configureMockConnection(connection);   // o par "cliente" fala o protocolo do mod
        BotPlayer bot = new BotPlayer(server, level, profile, cookie.clientInformation(), connection);
        server.getPlayerList().placeNewPlayer(connection, bot, cookie);
        bot.setGameMode(GameType.SURVIVAL);
        bot.bodyPos = bot.position();
        bot.bodyYaw = bot.getYRot();
        bot.bodyPitch = bot.getXRot();
        for (AttributeInstance instance : bot.getAttributes().getSyncableAttributes()) {
            AttributeInstance copy = new AttributeInstance(instance.getAttribute(), i -> {});
            copy.replaceFrom(instance);
            bot.viewAttributes.put(instance.getAttribute(), copy);
        }
        bot.xLast = bot.getX();
        bot.yLast = bot.getY();
        bot.zLast = bot.getZ();
        return bot;
    }

    /** Sai do jogo como um jogador que fechou a conexão (e não deixa arquivo de jogador no mundo). */
    public void leave() {
        connection.onDisconnect(new DisconnectionDetails(Component.literal("laboratório")));
        botConnection.channel().close();
        forgetSavedData(server, getUUID());
    }

    private static void forgetSavedData(MinecraftServer server, UUID uuid) {
        java.nio.file.Path dir = server.getWorldPath(net.minecraft.world.level.storage.LevelResource.PLAYER_DATA_DIR);
        try {
            java.nio.file.Files.deleteIfExists(dir.resolve(uuid + ".dat"));
            java.nio.file.Files.deleteIfExists(dir.resolve(uuid + ".dat_old"));
        } catch (java.io.IOException e) {
            com.oldstories.OldStories.LOGGER.warn("lab: não deu para apagar o arquivo do bot {}", uuid, e);
        }
    }

    public void setPingTicks(int ticks) {
        this.pingTicks = Math.max(0, ticks);
    }

    public void setAutoJump(boolean autoJump) {
        this.autoJump = autoJump;
    }

    // --- A: a rede do servidor --------------------------------------------------------------------------------

    /** O tick de rede do jogador, como o {@code ServerConnectionListener} faria com uma conexão de verdade. */
    public void serverNetworkTick() {
        this.xxa = 0F;
        this.zza = 0F;
        this.jumping = false;
        connection.tick();
    }

    // --- B: o tick do cliente ---------------------------------------------------------------------------------

    /**
     * Um tick do cliente: recebe pacotes, aplica as teclas do mod e roda a física do corpo. O que o cliente mandaria
     * ao servidor vai para a fila e entra em {@link #deliverToServer}.
     */
    public void clientTick(InputFrame frame) {
        clientTicks++;
        tickEvents.clear();
        long now = clientTicks;
        while (!down.isEmpty() && down.peekFirst().due() <= now) {
            receive(down.pollFirst().value());
        }
        for (Packet<?> packet : botConnection.drain()) {
            if (pingTicks == 0) {
                receive(packet);
            } else {
                down.addLast(new Timed<>(now + pingTicks, packet));
            }
        }

        // a visão do servidor, guardada para C
        Vec3 serverPos = position();
        Vec3 ghostVel = getDeltaMovement();
        boolean serverOnGround = onGround();
        boolean sHC = horizontalCollision, sMHC = minorHorizontalCollision;
        boolean sVC = verticalCollision, sVCB = verticalCollisionBelow;
        float serverFall = fallDistance;
        float serverYaw = getYRot(), serverPitch = getXRot();
        boolean serverSprinting = isSprinting();
        boolean serverShift = isShiftKeyDown();
        Pose serverPose = getPose();
        FluidType serverFluidOnEyes = getEyeInFluidType();
        boolean serverWasEyeInWater = wasEyeInWater;
        boolean serverWasUnderwater = wasUnderwater;

        // entra o corpo
        inBody = true;
        setPose(bodyPose);
        setFluidOnEyes(bodyFluidOnEyes);
        wasEyeInWater = bodyWasEyeInWater;
        wasUnderwater = bodyWasUnderwater;
        setPos(bodyPos);
        setDeltaMovement(bodyVel);
        setOnGround(bodyOnGround);
        horizontalCollision = bodyHorizontalCollision;
        minorHorizontalCollision = bodyMinorHorizontalCollision;
        verticalCollision = bodyVerticalCollision;
        verticalCollisionBelow = bodyVerticalCollisionBelow;
        fallDistance = 0F;   // o dano de queda é do servidor (C), nunca da física do corpo
        setSprinting(bodySprinting);
        setShiftKeyDown(input.shiftKeyDown);

        // ClientTickEvent.Pre: o mouse já girou; teclas do mod (ClientKeys.onClientTickPre, na mesma ordem)
        bodyYaw = frame.yaw();
        bodyPitch = Mth.clamp(frame.pitch(), -90F, 90F);
        setYRot(bodyYaw);
        setXRot(bodyPitch);
        setYHeadRot(bodyYaw);
        if (frame.combat() >= 0 && (frame.combat() == 1) != viewCombatMode) {
            viewCombatMode = frame.combat() == 1;
            boolean active = viewCombatMode;
            send(() -> CombatMode.setActive(this, active));
        }
        if (frame.dodge() && viewStats.getOrDefault("can_dodge", 0F) > 0F && melee.canDodge(0) && (dash == null || dash.canDodge())
                && (windup == null || windup.canDodge()) && (leap == null || leap.canDodge()) && DodgeImpulse.tryApply(this, dodgeGate, input.forwardImpulse,
                input.leftImpulse, getYRot(), viewStamina, viewDodgeDistance,
                viewStats.getOrDefault("dodge_cost_reduction", 0F))) {
            tickEvents.add("esquiva");
            melee.dodged(meleeListener);
            dash = null;
            windup = null;
            leap = null;
            send(() -> MeleeServer.handleDodge(this));
        }
        if (frame.item() >= 0) {
            // a tecla do número e o botão direito: fora do modo de combate usa o item; no modo, só troca o item da mão
            int slot = frame.item();
            boolean use = !viewCombatMode;
            send(() -> {
                getInventory().selected = slot;
                if (use && !isUsingItem()) {
                    gameMode.useItem(this, level(), getInventory().getSelected(), net.minecraft.world.InteractionHand.MAIN_HAND);
                }
            });
        }
        if (frame.skill() >= 0 && viewCombatMode) {
            int slot = frame.skill();
            int ahead = (int) Math.signum(input.forwardImpulse);
            int left = (int) Math.signum(input.leftImpulse);
            send(() -> SkillManager.tryUse(this, slot, ahead, left, false));       // a de segurar solta cheia sozinha
        }
        dashClientTick();
        meleeClientTick(frame);

        if (!skipPhysicsForExperiment) {
            bodyPhysics(frame);
        }
        leyClientTick();

        // guarda o corpo
        bodyPos = position();
        bodyVel = getDeltaMovement();
        bodyOnGround = onGround();
        bodyHorizontalCollision = horizontalCollision;
        bodyMinorHorizontalCollision = minorHorizontalCollision;
        bodyVerticalCollision = verticalCollision;
        bodyVerticalCollisionBelow = verticalCollisionBelow;
        bodyPose = getPose();
        bodySprinting = isSprinting();
        bodyFluidOnEyes = getEyeInFluidType();
        bodyWasEyeInWater = wasEyeInWater;
        bodyWasUnderwater = wasUnderwater;

        // volta a visão do servidor (C parte dela, como o servidor real)
        inBody = false;
        setPose(serverPose);
        setFluidOnEyes(serverFluidOnEyes);
        wasEyeInWater = serverWasEyeInWater;
        wasUnderwater = serverWasUnderwater;
        setPos(serverPos);
        setDeltaMovement(ghostVel);
        setOnGround(serverOnGround);
        horizontalCollision = sHC;
        minorHorizontalCollision = sMHC;
        verticalCollision = sVC;
        verticalCollisionBelow = sVCB;
        fallDistance = serverFall;
        setSprinting(serverSprinting);
        setShiftKeyDown(serverShift);
        setYRot(serverYaw);
        setXRot(serverPitch);
        setYHeadRot(serverYaw);
        this.xxa = 0F;
        this.zza = 0F;
        this.jumping = false;

        sendPosition();
    }

    /** A física do corpo, na ordem do tick do {@code LocalPlayer} (só o que mexe no movimento). */
    private void bodyPhysics(InputFrame frame) {
        // Player.tick (começo)
        this.noPhysics = isSpectator();
        updateIsUnderwater();
        // Entity.baseTick: estado de fluido e correnteza (empurra a velocidade do corpo), olho na água, nado
        updateInWaterStateAndDoFluidPushing();
        updateFluidOnEyesReflect();
        updateSwimming();
        // LocalPlayer.aiStep: a entrada
        input.aiStepInput(this, frame);
        // LivingEntity.aiStep: a física
        if (bodyNoJumpDelay > 0) {
            bodyNoJumpDelay--;
        }
        Vec3 v = getDeltaMovement();
        setDeltaMovement(Math.abs(v.x) < 0.003 ? 0.0 : v.x, Math.abs(v.y) < 0.003 ? 0.0 : v.y,
                Math.abs(v.z) < 0.003 ? 0.0 : v.z);
        this.xxa = input.leftImpulse;      // LocalPlayer.serverAiStep
        this.zza = input.forwardImpulse;
        this.jumping = input.jumping;
        jumpStep();
        this.xxa *= 0.98F;
        this.zza *= 0.98F;
        if (hasEffect(MobEffects.SLOW_FALLING) || hasEffect(MobEffects.LEVITATION)) {
            resetFallDistance();
        }
        travel(new Vec3(this.xxa, this.yya, this.zza));
        // Player.tick (fim)
        updatePlayerPose();
        // os mobs do lado do cliente empurram o jogador local (LivingEntity.pushEntities, ramo do cliente)
        pushedByMobs();
    }

    /** O bloco "jump" de {@code LivingEntity.aiStep}, com o atraso de pulo do corpo. */
    private void jumpStep() {
        if (this.jumping && isAffectedByFluids()) {
            double d3;
            FluidType fluidType = getMaxHeightFluidType();
            if (!fluidType.isAir()) {
                d3 = getFluidTypeHeight(fluidType);
            } else if (isInLava()) {
                d3 = getFluidHeight(FluidTags.LAVA);
            } else {
                d3 = getFluidHeight(FluidTags.WATER);
            }
            boolean flag = isInWater() && d3 > 0.0;
            double d4 = getFluidJumpThreshold();
            if (!flag || onGround() && !(d3 > d4)) {
                if (!isInLava() || onGround() && !(d3 > d4)) {
                    if (fluidType.isAir() || onGround() && !(d3 > d4)) {
                        if ((onGround() || flag && d3 <= d4) && bodyNoJumpDelay == 0) {
                            jumpFromGround();
                            bodyNoJumpDelay = 10;
                        }
                    } else {
                        jumpInFluid(fluidType);
                    }
                } else {
                    jumpInFluid(NeoForgeMod.LAVA_TYPE.value());
                }
            } else {
                jumpInFluid(NeoForgeMod.WATER_TYPE.value());
            }
        } else {
            bodyNoJumpDelay = 0;
        }
    }

    /** {@code Entity.push(Entity)} visto do jogador local: cada mob encostado o afasta (no cliente, todo tick). */
    private void pushedByMobs() {
        if (this.noPhysics || isPassenger()) {
            return;
        }
        for (Entity entity : level().getEntities(this, getBoundingBox(), e -> e instanceof LivingEntity
                && !(e instanceof Player) && e.isAlive())) {
            if (!EntitySelector.pushableBy(entity).test(this) || entity.noPhysics) {
                continue;
            }
            double d0 = entity.getX() - getX();
            double d1 = entity.getZ() - getZ();
            double d2 = Mth.absMax(d0, d1);
            if (d2 >= 0.01F) {
                d2 = Math.sqrt(d2);
                d0 /= d2;
                d1 /= d2;
                double d3 = 1.0 / d2;
                if (d3 > 1.0) {
                    d3 = 1.0;
                }
                d0 *= d3 * 0.05F;
                d1 *= d3 * 0.05F;
                if (!isVehicle() && isPushable()) {
                    setDeltaMovement(getDeltaMovement().add(-d0, 0.0, -d1));
                }
            }
        }
    }

    /** {@code LocalPlayer.sendPosition}: o que o cliente conta ao servidor depois do tick. */
    private void sendPosition() {
        if (bodySprinting != sentSprinting) {
            sentSprinting = bodySprinting;
            ServerboundPlayerCommandPacket.Action action = bodySprinting
                    ? ServerboundPlayerCommandPacket.Action.START_SPRINTING
                    : ServerboundPlayerCommandPacket.Action.STOP_SPRINTING;
            send(() -> connection.handlePlayerCommand(new ServerboundPlayerCommandPacket(this, action)));
        }
        boolean shift = input.shiftKeyDown;
        if (shift != sentShift) {
            sentShift = shift;
            ServerboundPlayerCommandPacket.Action action = shift
                    ? ServerboundPlayerCommandPacket.Action.PRESS_SHIFT_KEY
                    : ServerboundPlayerCommandPacket.Action.RELEASE_SHIFT_KEY;
            send(() -> connection.handlePlayerCommand(new ServerboundPlayerCommandPacket(this, action)));
        }
        double d4 = bodyPos.x - xLast;
        double d0 = bodyPos.y - yLast;
        double d1 = bodyPos.z - zLast;
        double d2 = bodyYaw - yRotLast;
        double d3 = bodyPitch - xRotLast;
        positionReminder++;
        boolean moved = Mth.lengthSquared(d4, d0, d1) > Mth.square(2.0E-4) || positionReminder >= 20;
        boolean turned = d2 != 0.0 || d3 != 0.0;
        double x = bodyPos.x, y = bodyPos.y, z = bodyPos.z;
        float yaw = bodyYaw, pitch = bodyPitch;
        boolean ground = bodyOnGround;
        if (moved && turned) {
            send(() -> connection.handleMovePlayer(new ServerboundMovePlayerPacket.PosRot(x, y, z, yaw, pitch, ground)));
        } else if (moved) {
            send(() -> connection.handleMovePlayer(new ServerboundMovePlayerPacket.Pos(x, y, z, ground)));
        } else if (turned) {
            send(() -> connection.handleMovePlayer(new ServerboundMovePlayerPacket.Rot(yaw, pitch, ground)));
        } else if (lastOnGround != ground) {
            send(() -> connection.handleMovePlayer(new ServerboundMovePlayerPacket.StatusOnly(ground)));
        }
        if (moved) {
            xLast = x;
            yLast = y;
            zLast = z;
            positionReminder = 0;
        }
        if (turned) {
            yRotLast = yaw;
            xRotLast = pitch;
        }
        lastOnGround = ground;
    }

    /** O cliente trata um pacote do servidor (ClientPacketListener), só o que mexe no corpo e na visão. */
    private void receive(Packet<?> packet) {
        if (packet instanceof ClientboundSetEntityMotionPacket motion) {
            if (motion.getId() == getId()) {
                bodyVel = new Vec3(motion.getXa(), motion.getYa(), motion.getZa());
                tickEvents.add("velocidade");
            }
        } else if (packet instanceof ClientboundPlayerPositionPacket tp) {
            boolean rx = tp.getRelativeArguments().contains(RelativeMovement.X);
            boolean ry = tp.getRelativeArguments().contains(RelativeMovement.Y);
            boolean rz = tp.getRelativeArguments().contains(RelativeMovement.Z);
            bodyPos = new Vec3(rx ? bodyPos.x + tp.getX() : tp.getX(), ry ? bodyPos.y + tp.getY() : tp.getY(),
                    rz ? bodyPos.z + tp.getZ() : tp.getZ());
            bodyVel = new Vec3(rx ? bodyVel.x : 0.0, ry ? bodyVel.y : 0.0, rz ? bodyVel.z : 0.0);
            bodyPitch = tp.getRelativeArguments().contains(RelativeMovement.X_ROT) ? bodyPitch + tp.getXRot()
                    : tp.getXRot();
            bodyYaw = tp.getRelativeArguments().contains(RelativeMovement.Y_ROT) ? bodyYaw + tp.getYRot()
                    : tp.getYRot();
            int id = tp.getId();
            double x = bodyPos.x, y = bodyPos.y, z = bodyPos.z;
            float yaw = bodyYaw, pitch = bodyPitch;
            send(() -> connection.handleAcceptTeleportPacket(new ServerboundAcceptTeleportationPacket(id)));
            send(() -> connection.handleMovePlayer(
                    new ServerboundMovePlayerPacket.PosRot(x, y, z, yaw, pitch, false)));
            tickEvents.add("teleporte");
        } else if (packet instanceof ClientboundUpdateAttributesPacket attributes) {
            if (attributes.getEntityId() == getId()) {
                for (ClientboundUpdateAttributesPacket.AttributeSnapshot snap : attributes.getValues()) {
                    AttributeInstance view = viewAttributes.computeIfAbsent(snap.attribute(),
                            h -> new AttributeInstance(h, i -> {}));
                    view.setBaseValue(snap.base());
                    view.removeModifiers();
                    for (AttributeModifier modifier : snap.modifiers()) {
                        view.addTransientModifier(modifier);
                    }
                }
            }
        } else if (packet instanceof ClientboundExplodePacket explode) {
            bodyVel = bodyVel.add(explode.getKnockbackX(), explode.getKnockbackY(), explode.getKnockbackZ());
            tickEvents.add("explosao");
        } else if (packet instanceof ClientboundKeepAlivePacket keepAlive) {
            long id = keepAlive.getId();
            send(() -> connection.handleKeepAlive(new ServerboundKeepAlivePacket(id)));
        } else if (packet instanceof ClientboundCustomPayloadPacket custom
                && custom.payload() instanceof SyncStatsPayload stats) {
            viewStamina = stats.stamina();
            viewDodgeDistance = stats.stats().getOrDefault("dodge_distance", 0F);
            viewStats = Map.copyOf(stats.stats());
        } else if (packet instanceof ClientboundCustomPayloadPacket custom && custom.payload() instanceof DashPayload plan) {
            dash = new DashMotion(plan);
            tickEvents.add("investida");
        } else if (packet instanceof ClientboundCustomPayloadPacket custom
                && custom.payload() instanceof DashStopPayload stop && dash != null) {
            dash.stop(this, stop.freeze());
        } else if (packet instanceof ClientboundCustomPayloadPacket custom && custom.payload() instanceof WindupPayload plan
                && plan.entity() == getId()) {
            windup = new WindupMotion(plan);
            dash = null;
            tickEvents.add("golpe_carregado");
        } else if (packet instanceof ClientboundCustomPayloadPacket custom
                && custom.payload() instanceof SkillAnimPayload anim && anim.entity() == getId() && anim.anim().isEmpty()) {
            windup = null;
            leap = null;
        } else if (packet instanceof ClientboundCustomPayloadPacket custom
                && custom.payload() instanceof com.oldstories.network.LeyLinePayload plan) {
            ley = plan.spec().isPresent() ? new LeyDrawing(plan, clientTicks) : null;
        } else if (packet instanceof ClientboundCustomPayloadPacket custom && custom.payload() instanceof LeapPayload plan
                && plan.entity() == getId()) {
            leap = new LeapMotion(plan, position());
            dash = null;
            tickEvents.add("salto");
        }
    }

    /**
     * O corpo a corpo do cliente (ClientMelee.onClientTickPre, depois das teclas do mod): as bordas do botão de ataque
     * viram "apertou" e "soltou" para as duas máquinas, a máquina do corpo anda (o passo do golpe) e o botão de usar
     * levanta ou abaixa o escudo pelo pacote de usar item, como o cliente.
     */
    private void meleeClientTick(InputFrame frame) {
        boolean holds = WeaponFamilies.holdsMelee(this);
        boolean down = holds && frame.attack();
        if (down != attackHeld) {
            attackHeld = down;
            if (down) {
                melee.press();
            } else {
                melee.release();
            }
            send(() -> MeleeServer.input(this, down));
        }
        melee.tick(new MeleeMachine.Context() {
            @Override
            public ResourceLocation familyId() {
                return WeaponFamilies.current(BotPlayer.this);
            }

            @Override
            public float attackSpeed() {
                ResourceLocation family = familyId();
                return viewStats.getOrDefault("attack_speed", 0F)
                        + (family == null ? 0F : viewStats.getOrDefault("attack_speed_" + family.getPath(), 0F));
            }

            @Override
            public boolean canAct() {
                return MeleeServer.canAct(BotPlayer.this) && dash == null && windup == null && leap == null;
            }
        }, meleeListener);
        boolean raise = frame.block() && ShieldBlock.canRaise(this);
        if (raise != blockHeld) {
            blockHeld = raise;
            if (raise) {
                int seq = ++useSequence;
                float yaw = bodyYaw;
                float pitch = bodyPitch;
                send(() -> connection.handleUseItem(new ServerboundUseItemPacket(InteractionHand.OFF_HAND, seq, yaw,
                        pitch)));
            } else {
                send(() -> connection.handlePlayerAction(new ServerboundPlayerActionPacket(
                        ServerboundPlayerActionPacket.Action.RELEASE_USE_ITEM, BlockPos.ZERO, Direction.DOWN)));
            }
        }
        float factor = melee.moveFactor();
        if (ShieldBlock.isBlocking(this)) {
            factor *= MeleeRules.get().blockMove() / 0.2F;
        }
        factor *= dash == null ? 1F : dash.moveFactor();
        input.meleeFactor = windup == null ? factor : factor * windup.moveFactor();
        input.meleeFactor *= leap == null ? 1F : leap.moveFactor();
        input.rooted = leap != null && leap.rooted() || dash != null && dash.rooted() || windup != null && windup.rooted();
    }

    // --- A Linha de Ley do lado do cliente (ClientLeyLine): a câmera risca, o corpo manda a linha pronta ---

    @javax.annotation.Nullable private LeyDrawing ley;

    private static final class LeyDrawing {
        final com.oldstories.network.LeyLinePayload start;
        final com.oldstories.spell.LeyTrace.Spec spec;
        final long born;
        final List<com.oldstories.spell.LeyTrace.Sample> samples = new ArrayList<>();
        double lastTime = -1;
        Vec3 lastEye = Vec3.ZERO;
        Vec3 lastLook = Vec3.ZERO;

        LeyDrawing(com.oldstories.network.LeyLinePayload start, long born) {
            this.start = start;
            this.spec = start.spec().orElseThrow();
            this.born = born;
        }
    }

    /** O bot está riscando? (o cérebro varre a câmera) */
    public boolean drawingLey() {
        return ley != null;
    }

    /** O {@code ClientLeyLine.onRenderFrame} com um quadro por tick (as amostras no meio saem da mesma interpolação). */
    private void leyClientTick() {
        LeyDrawing d = ley;
        if (d == null) {
            return;
        }
        double time = clientTicks - d.born - d.spec.mark();
        if (time < 0) {
            return;
        }
        Vec3 eye = getEyePosition();
        Vec3 look = getViewVector(1F);
        List<LivingEntity> mobs = com.oldstories.spell.LeyTrace.targets(this, d.spec.range());
        int drawTicks = Math.max(1, d.start.ticks() - d.spec.mark());
        if (d.lastTime < 0) {
            d.samples.add(com.oldstories.spell.LeyTrace.look(this, eye, look, mobs, d.spec, 1F));
        } else {
            double end = Math.min(time, drawTicks);
            double step = Math.max(1.0E-6, time - d.lastTime);
            int rate = com.oldstories.spell.LeyTrace.RATE;
            while (d.samples.size() / (double) rate <= end) {
                double f = Mth.clamp((d.samples.size() / (double) rate - d.lastTime) / step, 0, 1);
                Vec3 dir = d.lastLook.lerp(look, f);
                d.samples.add(com.oldstories.spell.LeyTrace.look(this, d.lastEye.lerp(eye, f),
                        dir.lengthSqr() < 1.0E-6 ? look : dir.normalize(), mobs, d.spec, 1F));
            }
        }
        d.lastTime = time;
        d.lastEye = eye;
        d.lastLook = look;
        if (time >= drawTicks) {
            var line = com.oldstories.spell.LeyTrace.finish(this, d.samples, d.spec, 1F);
            var drawn = new com.oldstories.network.LeyDrawnPayload(d.start.id(),
                    line.resampled(com.oldstories.network.LeyDrawnPayload.MAX_POINTS), line.crossed().subList(0,
                    Math.min(com.oldstories.network.LeyDrawnPayload.MAX_CROSSED, line.crossed().size())));
            ley = null;
            tickEvents.add("risco");
            send(() -> com.oldstories.spell.LeyLine.receive(this, drawn));
        }
    }

    /** A corrida de uma skill, do lado do cliente (ClientDash.tick): o mesmo movimento, o mesmo aviso de chegada. */
    private void dashClientTick() {
        if (windup != null) {
            windup.tick(this);
            if (windup.finished()) {
                windup = null;
            }
        }
        if (leap != null) {
            if (leap.tick(this)) {
                tickEvents.add("queda");
                send(() -> LeapServer.landed(this));
            }
            if (leap.finished()) {
                leap = null;
            }
        }
        if (dash == null) {
            return;
        }
        if (dash.tick(this)) {
            int target = dash.target();
            tickEvents.add("chegada");
            send(() -> DashServer.arrived(this, target));
        }
        if (dash.finished()) {
            dash = null;
        }
    }

    /** A máquina do corpo a corpo do lado do cliente (para o cérebro ler o golpe em andamento). */
    public MeleeMachine melee() {
        return melee;
    }

    // --- C: os pacotes do cliente chegam ao servidor ----------------------------------------------------------

    private void send(Runnable packet) {
        up.addLast(new Timed<>(clientTicks + pingTicks, packet));
    }

    /** Entrega ao servidor o que o cliente mandou e já chegou (na ordem em que foi mandado). */
    public void deliverToServer() {
        if (dropPacketsForExperiment) {
            up.clear();
            return;
        }
        while (!up.isEmpty() && up.peekFirst().due() <= clientTicks) {
            up.pollFirst().value().run();
        }
    }

    // --- O que o laboratório lê --------------------------------------------------------------------------------

    public Vec3 bodyPos() {
        return bodyPos;
    }

    public Vec3 bodyVel() {
        return bodyVel;
    }

    public boolean bodyOnGround() {
        return bodyOnGround;
    }

    public boolean bodyHorizontalCollision() {
        return bodyHorizontalCollision;
    }

    public boolean bodyInWater() {
        return bodyFluidOnEyes != NeoForgeMod.EMPTY_TYPE.value() || bodyWasUnderwater;
    }

    public boolean bodySprinting() {
        return bodySprinting;
    }

    public Pose bodyPose() {
        return bodyPose;
    }

    public float bodyYaw() {
        return bodyYaw;
    }

    public List<String> tickEvents() {
        return tickEvents;
    }

    public ClientInputPort input() {
        return input;
    }

    // --- A física do corpo lê os atributos que o cliente conhece ------------------------------------------------

    @Override
    public double getAttributeValue(Holder<Attribute> attribute) {
        if (inBody) {
            AttributeInstance view = viewAttributes.get(attribute);
            if (view != null) {
                return view.getValue();
            }
        }
        return super.getAttributeValue(attribute);
    }

    /** No corpo, a corrida mexe também na cópia do cliente (o {@code LivingEntity.setSprinting} do cliente). */
    @Override
    public void setSprinting(boolean sprinting) {
        super.setSprinting(sprinting);
        if (inBody) {
            AttributeInstance view = viewAttributes.get(Attributes.MOVEMENT_SPEED);
            if (view != null) {
                view.removeModifier(SPRINT_MODIFIER.id());
                if (sprinting) {
                    view.addTransientModifier(SPRINT_MODIFIER);
                }
            }
        }
    }

    // --- O que o LocalPlayer faz diferente do ServerPlayer (só no corpo) -----------------------------------------

    /**
     * {@code LocalPlayer.isHorizontalCollisionMinor}: a batida é "leve" (não para a corrida) quando o movimento está
     * a menos de 8° da direção das teclas. O servidor usa a regra do {@code Entity} (nunca leve). Conferido na suíte:
     * correndo contra a parede, o cliente para de correr um tick depois.
     */
    @Override
    protected boolean isHorizontalCollisionMinor(Vec3 deltaMovement) {
        if (!inBody) {
            return super.isHorizontalCollisionMinor(deltaMovement);
        }
        float f = getYRot() * (float) (Math.PI / 180.0);
        double d0 = Mth.sin(f);
        double d1 = Mth.cos(f);
        double d2 = (double) this.xxa * d1 - (double) this.zza * d0;
        double d3 = (double) this.zza * d1 + (double) this.xxa * d0;
        double d4 = Mth.square(d2) + Mth.square(d3);
        double d5 = Mth.square(deltaMovement.x) + Mth.square(deltaMovement.z);
        if (!(d4 < 1.0E-5F) && !(d5 < 1.0E-5F)) {
            double d6 = d2 * deltaMovement.x + d3 * deltaMovement.z;
            double d7 = Math.acos(d6 / Math.sqrt(d4 * d5));
            return d7 < 0.13962634F;
        }
        return false;
    }

    /** {@code LocalPlayer.isUnderWater}: o estado que o {@code updateIsUnderwater} guardou. */
    @Override
    public boolean isUnderWater() {
        return inBody ? this.wasUnderwater : super.isUnderWater();
    }

    /** {@code LocalPlayer.isCrouching}: o agachar que a entrada do cliente calculou. */
    @Override
    public boolean isCrouching() {
        return inBody ? input.isCrouching() : super.isCrouching();
    }

    // --- Campos privados do Entity que o corpo precisa trocar (reflexão; nomes do Mojang em tempo de execução) ---

    private static final java.lang.reflect.Field FLUID_ON_EYES;
    private static final java.lang.reflect.Method UPDATE_FLUID_ON_EYES;

    static {
        try {
            FLUID_ON_EYES = Entity.class.getDeclaredField("forgeFluidTypeOnEyes");
            FLUID_ON_EYES.setAccessible(true);
            UPDATE_FLUID_ON_EYES = Entity.class.getDeclaredMethod("updateFluidOnEyes");
            UPDATE_FLUID_ON_EYES.setAccessible(true);
        } catch (ReflectiveOperationException e) {
            throw new IllegalStateException("laboratório: o motor mudou (Entity.forgeFluidTypeOnEyes)", e);
        }
    }

    private void setFluidOnEyes(FluidType type) {
        try {
            FLUID_ON_EYES.set(this, type);
        } catch (IllegalAccessException e) {
            throw new IllegalStateException(e);
        }
    }

    private void updateFluidOnEyesReflect() {
        try {
            UPDATE_FLUID_ON_EYES.invoke(this);
        } catch (ReflectiveOperationException e) {
            throw new IllegalStateException(e);
        }
    }

    // --- Acesso do ClientInputPort ao que é protegido no motor -------------------------------------------------

    boolean canFitWhen(Pose pose) {
        return canPlayerFitWithinBlocksAndEntitiesWhen(pose);
    }

    boolean affectedByFluids() {
        return isAffectedByFluids();
    }

    /** {@code isInFluidType((type, height) -> canSwimInFluidType(type))} do cliente. */
    boolean inSwimmableFluid() {
        return isInFluidType((fluidType, height) -> canSwimInFluidType(fluidType));
    }

    /** O afundar agachado na água de {@code LocalPlayer.aiStep}. */
    void sinkInCurrentFluid() {
        sinkInFluid(isInWater() ? NeoForgeMod.WATER_TYPE.value() : getMaxHeightFluidType());
    }
}
