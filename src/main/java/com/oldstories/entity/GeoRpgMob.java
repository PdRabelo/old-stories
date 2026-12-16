package com.oldstories.entity;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.UUID;

import com.oldstories.entity.control.FlyerMoveControl;
import com.oldstories.entity.control.SwimMoveControl;
import com.oldstories.entity.control.WaterColumn;
import com.oldstories.entity.goal.FlyerCombatGoal;
import com.oldstories.entity.goal.FlyingStrollGoal;
import com.oldstories.entity.goal.GazerCombatGoal;
import com.oldstories.entity.goal.SwimStrollGoal;
import com.oldstories.entity.goal.SwimmerCombatGoal;
import com.oldstories.entity.goal.TimedMeleeAttackGoal;
import com.oldstories.fx.FxNet;
import com.oldstories.mob.MobAttack;
import com.oldstories.mob.MobDangle;
import com.oldstories.mob.MobDefinition;
import com.oldstories.mob.MobSwim;
import com.oldstories.entity.goal.NeutralWarnGoal;
import com.oldstories.mob.Temperament;
import com.oldstories.mob.MobPhases;
import com.oldstories.mob.fx.Burst;

import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.particles.BlockParticleOption;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.syncher.EntityDataAccessor;
import net.minecraft.network.syncher.EntityDataSerializers;
import net.minecraft.network.syncher.SynchedEntityData;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.tags.DamageTypeTags;
import net.minecraft.util.Mth;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityDimensions;
import net.minecraft.world.entity.EntitySelector;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.MoverType;
import net.minecraft.world.entity.Pose;
import net.minecraft.world.entity.ai.attributes.AttributeInstance;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.ai.control.FlyingMoveControl;
import net.minecraft.world.entity.ai.goal.Goal;
import net.minecraft.world.entity.ai.navigation.FlyingPathNavigation;
import net.minecraft.world.entity.ai.navigation.WaterBoundPathNavigation;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.pathfinder.PathType;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;
import software.bernie.geckolib.animatable.GeoEntity;
import software.bernie.geckolib.animatable.instance.AnimatableInstanceCache;
import software.bernie.geckolib.animation.AnimatableManager;
import software.bernie.geckolib.animation.AnimationController;
import software.bernie.geckolib.animation.PlayState;
import software.bernie.geckolib.animation.RawAnimation;
import software.bernie.geckolib.util.GeckoLibUtil;

/**
 * {@link RpgMob} com modelo e animações do GeckoLib, escolhidos pelo campo "model" do JSON.
 *
 * Ataques com telegrafia e variação: o mob tem uma lista de ataques ({@link MobAttack}) e sorteia
 * um a cada investida, entre os que o alcance permite. Enquanto o ataque roda, o servidor segue a
 * linha do tempo dele — golpes, empurrões e partículas — e o dano de cada golpe só sai se o alvo
 * ainda estiver ao alcance e dentro do arco. Assim o recuo da animação é um aviso real.
 *
 * A animação de ação (ataque, dano, habilidade) é sincronizada por {@link #DATA_ACTION}, no formato
 * "contador|nome": o contador muda mesmo quando o nome repete, para o cliente reiniciar a animação
 * em dois golpes iguais seguidos. Qualquer nome de animação do arquivo funciona, sem registrar nada
 * no cliente.
 */
public class GeoRpgMob extends RpgMob implements GeoEntity {
    private static final EntityDataAccessor<String> DATA_MODEL =
            SynchedEntityData.defineId(GeoRpgMob.class, EntityDataSerializers.STRING);
    private static final EntityDataAccessor<Float> DATA_WIDTH =
            SynchedEntityData.defineId(GeoRpgMob.class, EntityDataSerializers.FLOAT);
    private static final EntityDataAccessor<Float> DATA_HEIGHT =
            SynchedEntityData.defineId(GeoRpgMob.class, EntityDataSerializers.FLOAT);
    private static final EntityDataAccessor<Float> DATA_WALK_ANIM_SPEED =
            SynchedEntityData.defineId(GeoRpgMob.class, EntityDataSerializers.FLOAT);
    /** Escala só visual do modelo (model.render_scale do JSON); a hitbox não muda. */
    private static final EntityDataAccessor<Float> DATA_RENDER_SCALE =
            SynchedEntityData.defineId(GeoRpgMob.class, EntityDataSerializers.FLOAT);
    /** Atacando agora: o cliente trava o corpo na direção da cabeça. */
    private static final EntityDataAccessor<Boolean> DATA_ATTACKING =
            SynchedEntityData.defineId(GeoRpgMob.class, EntityDataSerializers.BOOLEAN);
    /** Animação de ação em curso, "contador|nome" (vazio = idle/walk). */
    private static final EntityDataAccessor<String> DATA_ACTION =
            SynchedEntityData.defineId(GeoRpgMob.class, EntityDataSerializers.STRING);
    /**
     * Marchas do modelo ("gaits" do JSON) para o cliente, que não tem as definições:
     * "anim,stride,cycle,enter,exit;..." (vazio = sem marchas, vale walk_anim_speed).
     */
    private static final EntityDataAccessor<String> DATA_GAITS =
            SynchedEntityData.defineId(GeoRpgMob.class, EntityDataSerializers.STRING);
    /**
     * Poleiro dormente (model.dormant do JSON): parado como estátua, tocando "perch" em loop. Fica ligado
     * também durante o despertar e a volta ao poleiro, para a IA continuar desligada até o fim da animação.
     */
    private static final EntityDataAccessor<Boolean> DATA_DORMANT =
            SynchedEntityData.defineId(GeoRpgMob.class, EntityDataSerializers.BOOLEAN);
    /** Quanto da pele é pedra (0..1): 1 na estátua, cai no despertar, volta no pouso. Lido pelo StoneSkinLayer. */
    private static final EntityDataAccessor<Float> DATA_STONE =
            SynchedEntityData.defineId(GeoRpgMob.class, EntityDataSerializers.FLOAT);
    /** Linhas de raio e feixe para o cliente desenhar (ver RayAttackRunner); vazio = nada. */
    private static final EntityDataAccessor<CompoundTag> DATA_BEAMS =
            SynchedEntityData.defineId(GeoRpgMob.class, EntityDataSerializers.COMPOUND_TAG);
    /** Fase (model.phases): {@link #PHASE_NONE} para mobs sem fases. */
    private static final EntityDataAccessor<Integer> DATA_PHASE =
            SynchedEntityData.defineId(GeoRpgMob.class, EntityDataSerializers.INT);
    /** Física de balanço do cliente (model.dangle), codificada por {@link MobDangle#encode}. */
    /** Animação de peixe fora d'água ("swim.stranded.anim") enquanto ele está jogado no seco; "" = não está. */
    private static final EntityDataAccessor<String> DATA_STRANDED =
            SynchedEntityData.defineId(GeoRpgMob.class, EntityDataSerializers.STRING);
    private static final EntityDataAccessor<String> DATA_DANGLE =
            SynchedEntityData.defineId(GeoRpgMob.class, EntityDataSerializers.STRING);
    private static final int PHASE_NONE = 0;
    private static final int PHASE_FIRST = 1;
    private static final int PHASE_BREAKING = 2;
    private static final int PHASE_SECOND = 3;
    private static final String PHASE_CONTROLLER = "phase";
    /** Intervalo antes do primeiro golpe da fase nova. */
    private static final int OPENER_DELAY_TICKS = 10;
    /** Fração inicial do despertar em que a estátua só treme e grita, ainda toda de pedra. */
    private static final float WAKE_STONE_HOLD = 0.3F;

    /**
     * Histerese da troca idle/walk, sobre o "limb swing" (velocidade de passada suavizada pelo próprio
     * Minecraft). Começa a andar acima de START e só volta ao idle abaixo de STOP, para não ficar
     * alternando (e reiniciando a caminhada) a cada pequena variação de velocidade.
     */
    private static final float WALK_START = 0.2F;
    private static final float WALK_STOP = 0.08F;

    private static final String CONTROLLER = "main";
    private static final String ANIM_HURT = "hurt";
    /** Pose de estátua do poleiro dormente (o cliente não tem a definição, então o nome é fixo). */
    private static final String ANIM_PERCH = "perch";
    /** A cada quantos ticks o mob dormente procura um jogador por perto. */
    private static final int WAKE_CHECK_TICKS = 5;
    /** Passou deste tempo voltando ao poleiro, teleporta. */
    private static final int RETURN_TO_PERCH_TIMEOUT_TICKS = 400;
    /** Mais perto que isto (0,35 bloco) do poleiro: pousa. */
    private static final double PERCH_LAND_DISTANCE_SQR = 0.35 * 0.35;
    /** Mais perto que isto (3 blocos): voa em linha reta até o ponto exato, sem o navegador. */
    private static final double PERCH_APPROACH_DISTANCE_SQR = 3.0 * 3.0;
    /**
     * Ticks de transição entre animações. O GeckoLib faz a transição antes de começar a animação
     * nova, então o golpe na tela acontece uns ticks depois do tempo autorado; os ticks dos golpes
     * no JSON já contam com isso.
     */
    private static final int TRANSITION_TICKS = 3;
    /** Folga vertical mínima de todo golpe, em blocos. */
    private static final double MIN_REACH_UP = 0.5;
    /** Bote mirado: para esta distância antes de encostar e, no golpe, fica só com esta fração do embalo. */
    private static final double LUNGE_STOP_GAP = 0.2;
    private static final double LUNGE_BRAKE = 0.35;
    /** Freio por tick do embalo de um voador depois do primeiro golpe (além do atrito do ar). */
    private static final double FOLLOW_THROUGH_DRAG = 0.8;
    /** Velocidade para cima (blocos/tick) ao fim do despertar: a decolagem do poleiro. */
    private static final double WAKE_TAKEOFF_SPEED = 0.45;

    /** Suavização da velocidade medida no cliente (média móvel exponencial). */
    private static final double SPEED_SMOOTHING = 0.3;
    /** Permanência mínima numa marcha antes de trocar (ticks), para não piscar entre walk e run. */
    private static final int GAIT_MIN_TICKS = 10;
    /** Limites da taxa da animação de locomoção: fora disso falta uma marcha (a forja avisa). */
    private static final double GAIT_RATE_MIN = 0.5;
    private static final double GAIT_RATE_MAX = 2.0;

    private final AnimatableInstanceCache animationCache = GeckoLibUtil.createInstanceCache(this);

    /** Voo do mob (model.flight do JSON); null = mob de chão. Só no servidor (o cliente só vê o efeito). */
    private MobDefinition.Flight flight;

    /**
     * Nado ("swim" do JSON); null = não nada. Quem nada também tem {@link #flight} (o voo equivalente,
     * {@link MobSwim#asFlight}): a investida mirada, o freio depois do golpe e a luta em órbita são os do voo.
     */
    private MobSwim swim;
    /** No ar, num salto para fora d'água (a física manda; o controle de nado não mexe). */
    private boolean leaping;
    private int leapTicks;
    /** Ticks seguidos fora d'água (sem contar o salto). */
    private int dryTicks;
    private int hopCooldown;
    /** Ticks seguidos com o alvo fora d'água. */
    private int targetDryTicks;
    private boolean wasInWater = true;

    /** Uma habilidade (o mergulho do ground_slam) comanda o movimento: o pairo automático não mexe na altura. */
    private boolean flightControlled;
    /** Voando de volta ao poleiro: o pairo não segura a altura, para ela chegar ao ponto. */
    private boolean returningToPerch;

    // --- Poleiro dormente (só no servidor; null = mob comum) ---
    private MobDefinition.Dormant dormant;
    /** Ticks que faltam do despertar (maior que zero = acordando). */
    private int wakeTicksLeft;
    /** Tocando a animação de voltar a ser estátua. */
    private boolean resting;
    private Vec3 perchPos;
    private float perchYaw;
    private int idleTicks;
    private int returnToPerchTicks;
    private UUID wakeTarget;

    /** Raio da busca de outros da família (grito, alerta, despertar por dano); cada mob limita o seu no JSON. */
    private static final double FAMILY_SEARCH_RANGE = 64.0;

    // --- Alerta do grito e família (só no servidor) ---
    /** Ticks que faltam do alerta (atendeu o "rally_cry"); com alerta vale a "leash_range_alert". */
    private int alertTicks;
    /** Duração total do alerta, a que ele volta enquanto vê o alvo; 0 = fora de alerta. */
    private int alertTotal;
    /** Quem gritou (se o líder desiste ou morre, o alerta acaba). */
    private UUID alertCaller;
    /** Atraso (ticks) até a estátua chamada acordar, para não acordarem todas no mesmo tick. */
    private int answerDelay;
    private UUID answerTarget;
    /** A brasa do líder apagou: vira pedra e morre quando chega a zero. */
    private int extinguishTicks;
    private UUID extinguishCredit;
    /** Comprometido com um golpe de investida (mergulho): conta nas fichas de ataque do bando (max_divers). */
    private boolean diveCommitted;

    // --- Estado do ataque (só no servidor) ---
    private List<MobAttack> attacks = List.of();
    private List<Burst> ambient = List.of();
    private int hurtTicks = 12;
    /** Ataque em andamento (null quando não está atacando). */
    private MobAttack attack;
    /** Índice do último ataque usado, para não repetir o mesmo duas vezes seguidas. */
    private int lastAttackIndex = -1;
    private LivingEntity attackTarget;
    /** O ataque em curso já feriu alguém? (golpes "once") */
    private boolean attackConnected;
    /** Ticks desde o início do ataque; -1 quando não está atacando. */
    private int attackTicks = -1;
    private int cooldownTicks;
    /** Golpe que vem em seguida ("follow_up" do último), ou -1. */
    private int pendingFollowUp = -1;
    /** Movimento do alvo medido pela posição (o servidor não tem a velocidade real de um jogador). */
    private LivingEntity trackedTarget;
    private Vec3 lastTargetPos;
    private Vec3 targetVelocity = Vec3.ZERO;
    /** Quanto falta da animação de ação; quando chega a zero, o cliente volta para idle/walk. */
    private int actionTicksLeft;
    private int actionCounter;

    // --- Temperamento neutro (só no servidor; null = mob que caça) ---
    private Temperament temperament;
    /** Já está em luta: a transição de calmo para provocado acontece uma vez. */
    private boolean engaged;
    /** Está atendendo ao uivo de outro: entra na luta sem uivar de novo. */
    private boolean answeringPack;
    /** Ticks que faltam do uivo (maior que zero = uivando: parado e sem atacar). */
    private int howlTicks;

    // --- Raios, feixe e fases ---
    private final RayAttackRunner rayRunner = new RayAttackRunner(this);
    /** Segunda fase (model.phases); null = mob sem fases. Só no servidor. */
    private MobPhases phases;
    /** Ticks que faltam da troca de fase (maior que zero = trocando: sem atacar e sem levar dano). */
    private int transitionTicks;
    /** Primeiro golpe da fase nova, esperando o alvo estar ao alcance; -1 = nenhum. */
    private int openerIndex = -1;
    /** Tick do mundo a partir do qual cada ataque pode sair de novo ("recharge_ticks"). */
    private long[] attackReadyAt = new long[0];
    private String baseTexture = "";
    /** O objetivo de combate manda no giro do corpo (o voo não o vira para onde anda). */
    private boolean facingLocked;

    // --- Só no cliente ---
    private CompoundTag beams = new CompoundTag();
    private CompoundTag previousBeams = new CompoundTag();
    private int beamsTick;
    private boolean walkingAnim;
    private String playingAction = "";
    private final Map<String, RawAnimation> actionAnims = new HashMap<>();
    private final Map<String, RawAnimation> gaitAnims = new HashMap<>();
    /** Velocidade horizontal medida no cliente, suavizada (blocos/tick). */
    private double clientSpeed;
    private List<MobDefinition.Gait> clientGaits = List.of();
    private String clientGaitsSource = "";
    private int gaitIndex;
    private int gaitTicks;

    public GeoRpgMob(EntityType<? extends GeoRpgMob> type, Level level) {
        super(type, level);
    }

    @Override
    protected void defineSynchedData(SynchedEntityData.Builder builder) {
        super.defineSynchedData(builder);
        builder.define(DATA_MODEL, "");
        builder.define(DATA_WIDTH, 0.6F);
        builder.define(DATA_HEIGHT, 1.95F);
        builder.define(DATA_WALK_ANIM_SPEED, 1F);
        builder.define(DATA_RENDER_SCALE, 1F);
        builder.define(DATA_ATTACKING, false);
        builder.define(DATA_ACTION, "");
        builder.define(DATA_GAITS, "");
        builder.define(DATA_DORMANT, false);
        builder.define(DATA_STONE, 0F);
        builder.define(DATA_BEAMS, new CompoundTag());
        builder.define(DATA_PHASE, PHASE_NONE);
        builder.define(DATA_DANGLE, "");
        builder.define(DATA_STRANDED, "");
    }

    @Override
    public void applyDefinition(ResourceLocation mobId, MobDefinition definition) {
        // Antes do super: os objetivos de IA criados lá já dependem de o mob voar ou não.
        definition.model().flatMap(MobDefinition.Model::flight).ifPresent(this::enableFlight);
        definition.swim().ifPresent(this::enableSwim);
        super.applyDefinition(mobId, definition);
        definition.model().ifPresent(model -> {
            attacks = model.attacks();
            ambient = model.ambient();
            hurtTicks = model.hurtTicks();
            entityData.set(DATA_MODEL, model.geo().toString());
            entityData.set(DATA_WIDTH, model.width());
            entityData.set(DATA_HEIGHT, model.height());
            entityData.set(DATA_WALK_ANIM_SPEED, model.walkAnimSpeed());
            entityData.set(DATA_RENDER_SCALE, model.renderScale());
            entityData.set(DATA_GAITS, encodeGaits(model.gaits()));
            entityData.set(DATA_DANGLE, MobDangle.encode(model.dangle()));
            attackReadyAt = new long[attacks.size()];
            baseTexture = getTexture();
            model.phases().ifPresent(config -> {
                phases = config;
                entityData.set(DATA_PHASE, PHASE_FIRST);
            });
            model.dormant().ifPresent(config -> {
                dormant = config;
                entityData.set(DATA_DORMANT, true);
                entityData.set(DATA_STONE, 1F);
            });
            refreshDimensions();
        });
        definition.temperament().ifPresent(config -> {
            temperament = config;
            goalSelector.addGoal(2, new NeutralWarnGoal(this, config));
        });
    }

    // --- Temperamento neutro (ver Temperament) ---

    /** Neutro que ainda não "entrou" na luta, ou uivando: fica parado e não começa golpe. */
    public boolean isHoldingStill() {
        return temperament != null && (!engaged || howlTicks > 0);
    }

    /** Encerra a animação de ação em curso, se for esta. */
    public void clearActionIf(String anim) {
        if (!level().isClientSide && entityData.get(DATA_ACTION).endsWith("|" + anim)) {
            clearAction();
        }
    }

    private boolean isCalmPackmate() {
        return temperament != null && isAlive() && getTarget() == null && !isReturningHome();
    }

    private List<GeoRpgMob> calmPack() {
        String family = getFamily();
        float range = temperament.alertRange();
        if (family == null || range <= 0) {
            return List.of();
        }
        return level().getEntitiesOfClass(GeoRpgMob.class, getBoundingBox().inflate(range),
                other -> other != this && family.equals(other.getFamily()) && other.isCalmPackmate()
                        && distanceTo(other) <= range);
    }

    private void answerPack(LivingEntity target) {
        answeringPack = true;
        setTarget(target);
    }

    private void tickTemperament() {
        if (temperament == null || !isAlive()) {
            return;
        }
        LivingEntity target = getTarget();
        // Sem o objetivo de caça do vanilla, ninguém larga o alvo por nós: o temperamento desiste.
        double giveUp = getAttributeValue(Attributes.FOLLOW_RANGE) * 1.5;
        if (target != null && (!target.isAlive() || distanceToSqr(target) > giveUp * giveUp
                || target instanceof Player player && (player.isCreative() || player.isSpectator()))) {
            setTarget(null);
            clearThreat();
            target = null;
        }
        if (target == null || isReturningHome()) {
            engaged = false;
            answeringPack = false;
            if (howlTicks > 0) {
                howlTicks = 0;
                clearActionIf(temperament.alertAnim());
            }
            return;
        }
        if (!engaged) {
            engaged = true;
            clearActionIf(temperament.warnAnim());
            if (!answeringPack && !calmPack().isEmpty()) {
                howlTicks = temperament.alertAnimTicks();
                playAction(temperament.alertAnim(), howlTicks);
                temperament.alertSound().ifPresent(sound -> sound.play(level(), this));
            }
        }
        if (howlTicks > 0) {
            getNavigation().stop();
            turnTowards(target, 10F);
            int elapsed = temperament.alertAnimTicks() - howlTicks;
            if (elapsed == Math.min(temperament.alertDelayTicks(), temperament.alertAnimTicks() - 1)) {
                for (GeoRpgMob ally : calmPack()) {
                    ally.answerPack(target);
                }
            }
            howlTicks--;
        }
    }

    // --- Poleiro dormente ---

    /** Dormente ou acordando: sem IA (objetivos, alvo e passeio ficam parados). */
    @Override
    protected boolean isImmobile() {
        return super.isImmobile() || entityData.get(DATA_DORMANT) || extinguishTicks > 0;
    }

    public boolean isDormant() {
        return entityData.get(DATA_DORMANT);
    }

    /** Quanto da pele é pedra agora (0..1). Cliente e servidor. */
    public float getStoneFactor() {
        return entityData.get(DATA_STONE);
    }

    private void setStone(float value) {
        float clamped = Mth.clamp(value, 0F, 1F);
        if (Math.abs(entityData.get(DATA_STONE) - clamped) > 1.0E-3F) {
            entityData.set(DATA_STONE, clamped);
        }
    }

    /**
     * Roda no tick (não em customServerAiStep, que não roda sem IA): procura jogadores, conta o despertar e a
     * volta ao poleiro. Só no servidor.
     */
    private void tickDormant() {
        if (perchPos == null) {
            // A estátua é decoração: olha para um ponto cardeal (o mais perto de como nasceu) e volta sempre para ele.
            perchPos = position();
            perchYaw = Math.round(getYRot() / 90F) * 90F;
            facePerch();
        }
        if (!isAlive()) {
            return;
        }
        if (extinguishTicks > 0) {
            tickExtinguish();
            return;
        }
        if (entityData.get(DATA_DORMANT)) {
            if (answerDelay > 0 && wakeTicksLeft == 0 && --answerDelay == 0) {
                Player called = answerTarget == null ? null : level().getPlayerByUUID(answerTarget);
                answerTarget = null;
                startWake(called);
            } else if (wakeTicksLeft > 0) {
                int elapsed = dormant.wakeTicks() - wakeTicksLeft;
                if (elapsed > 0 && level() instanceof ServerLevel server) {
                    Burst.emitAt(dormant.wakeParticles(), elapsed, server, this, null);
                }
                for (var timed : dormant.wakeTimedSounds()) {
                    if (timed.tick() == elapsed && elapsed > 0) {
                        timed.sound().play(level(), this);
                    }
                }
                // segura a pedra no começo (o grito), depois a pedra se solta até o fim do despertar
                float progress = elapsed / (float) dormant.wakeTicks();
                setStone(1F - (progress - WAKE_STONE_HOLD) / (1F - WAKE_STONE_HOLD));
                if (--wakeTicksLeft == 0) {
                    finishWake();
                }
            } else if (resting) {
                setStone(1F - actionTicksLeft / (float) Math.max(1, dormant.restAnimTicks()));
                if (actionTicksLeft > 0 && --actionTicksLeft == 0) {
                    clearAction();
                    resting = false;
                    setStone(1F);
                }
            } else if (tickCount % WAKE_CHECK_TICKS == 0) {
                Player near = watchedPlayer(position());
                if (near != null) {
                    startWake(near);
                }
            }
        } else {
            tickAwake();
        }
    }

    /**
     * Jogador mais perto (na horizontal) que a vigia enxerga daqui: até "wake_range" blocos na horizontal e até
     * "wake_height" acima ou abaixo. Fora do criativo e do espectador.
     */
    private Player watchedPlayer(Vec3 from) {
        double range = dormant.wakeRange();
        Player best = null;
        double bestSqr = range * range;
        for (Player player : level().players()) {
            if (!EntitySelector.NO_CREATIVE_OR_SPECTATOR.test(player) || !player.isAlive()
                    || Math.abs(player.getY() - from.y) > dormant.wakeHeight()) {
                continue;
            }
            double dx = player.getX() - from.x;
            double dz = player.getZ() - from.z;
            double sqr = dx * dx + dz * dz;
            if (sqr <= bestSqr) {
                bestSqr = sqr;
                best = player;
            }
        }
        return best;
    }

    private void startWake(Player cause) {
        wakeTicksLeft = dormant.wakeTicks();
        resting = false;
        wakeTarget = cause == null ? null : cause.getUUID();
        playAction(dormant.wakeAnim(), wakeTicksLeft);
        dormant.wakeSound().ifPresent(sound -> sound.play(level(), this));
        for (var sound : dormant.wakeSounds()) {
            sound.play(level(), this);
        }
        if (level() instanceof ServerLevel server) {
            Burst.emitAt(dormant.wakeParticles(), 0, server, this, cause);
        }
    }

    private void finishWake() {
        entityData.set(DATA_DORMANT, false);
        setStone(0F);
        clearAction();
        idleTicks = 0;
        returnToPerchTicks = 0;
        returningToPerch = false;
        if (flight != null) {
            // Decola do poleiro: sai do chão já no primeiro tick (no chão o atrito do bloco a seguraria).
            setDeltaMovement(getDeltaMovement().x, WAKE_TAKEOFF_SPEED, getDeltaMovement().z);
            hasImpulse = true;
        }
        Player cause = wakeTarget == null ? null : level().getPlayerByUUID(wakeTarget);
        wakeTarget = null;
        if (cause != null && cause.isAlive() && !cause.isCreative() && !cause.isSpectator()) {
            setTarget(cause);
        }
    }

    /**
     * Acordada. Desiste da luta e volta ao poleiro quando fica "rest_ticks" sem alvo ou quando é puxada a mais
     * de "leash_range" blocos do poleiro.
     */
    private void tickAwake() {
        if (returningToPerch) {
            tickReturn();
            return;
        }
        if (alertTotal > 0) {
            // Em alerta: enquanto vê o alvo o prazo se renova; sem alvo à vista ele conta e, ao acabar, desiste.
            LivingEntity seen = getTarget();
            double follow = getAttributeValue(Attributes.FOLLOW_RANGE);
            if (seen != null && seen.isAlive() && distanceToSqr(seen) <= follow * follow) {
                alertTicks = alertTotal;
            } else if (--alertTicks <= 0) {
                clearAlert();
                if (!isAttacking() && !flightControlled) {
                    giveUp();
                    return;
                }
            }
        }
        if (isAttacking() || flightControlled) {
            idleTicks = 0;
            return;
        }
        LivingEntity target = getTarget();
        if (target != null && target.isAlive()) {
            idleTicks = 0;
            double leash = alertTotal > 0 ? dormant.leashRangeAlert() : dormant.leashRange();
            if (distanceToSqr(perchPos) > leash * leash) {
                giveUp();
            }
            return;
        }
        if (dormant.restTicks() > 0 && ++idleTicks >= dormant.restTicks()) {
            giveUp();
        }
    }

    /** Larga o alvo e o agro e começa a voltar ao poleiro (sem alvo novo até chegar; ver {@link #canAttack}). */
    private void giveUp() {
        clearAlert();
        standDownFamily();
        returningToPerch = true;
        returnToPerchTicks = 0;
        idleTicks = 0;
        setTarget(null);
        clearThreat();
        getNavigation().stop();
    }

    // --- Alerta do grito (rally_cry) ---

    public boolean isDiveCommitted() {
        return diveCommitted;
    }

    public void setDiveCommitted(boolean committed) {
        diveCommitted = committed;
    }

    /** Líder da família (model.family_death_range > 0): é quem grita, e quando morre apaga a brasa dos outros. */
    public boolean isFamilyLeader() {
        return getDefinition() != null && getDefinition().model().map(MobDefinition.Model::familyDeathRange).orElse(0F) > 0;
    }

    /**
     * Atende o grito de {@code caller}: entra em alerta por {@code alertSeconds}, com a coleira do alerta, e luta
     * contra {@code target}. Estátua acorda depois de {@code delayTicks}; quem voltava ao poleiro interrompe a volta.
     */
    public void answerRally(Player target, UUID caller, int delayTicks, int alertSeconds) {
        if (dormant == null || !isAlive() || extinguishTicks > 0) {
            return;
        }
        alertTotal = Math.max(1, alertSeconds * 20);
        alertTicks = alertTotal;
        alertCaller = caller;
        if (entityData.get(DATA_DORMANT)) {
            if (wakeTicksLeft == 0) {
                answerDelay = Math.max(1, delayTicks);
                answerTarget = target.getUUID();
            }
            return;
        }
        if (returningToPerch) {
            stopReturning();
        }
        if (getTarget() == null) {
            setTarget(target);
        }
    }

    /** Está pronta para ouvir o grito: viva e fora de uma luta (estátua, voltando ao poleiro ou sem alvo). */
    public boolean isIdleForRally() {
        return isAlive() && dormant != null && extinguishTicks == 0 && wakeTicksLeft == 0 && answerDelay == 0
                && (entityData.get(DATA_DORMANT) || returningToPerch || getTarget() == null);
    }

    private void clearAlert() {
        alertTicks = 0;
        alertTotal = 0;
        alertCaller = null;
    }

    /** O líder desistiu: quem atendeu o grito dele larga a luta e volta ao poleiro. */
    private void standDown() {
        boolean wasAlert = alertTotal > 0;
        answerDelay = 0;
        answerTarget = null;
        clearAlert();
        if (wasAlert && dormant != null && isAlive() && !entityData.get(DATA_DORMANT) && !returningToPerch
                && extinguishTicks == 0) {
            giveUp();
        }
    }

    private void standDownFamily() {
        if (level().isClientSide || !isFamilyLeader()) {
            return;
        }
        UUID me = getUUID();
        for (GeoRpgMob other : level().getEntitiesOfClass(GeoRpgMob.class, getBoundingBox().inflate(FAMILY_SEARCH_RANGE),
                o -> o != this && me.equals(o.alertCaller))) {
            other.standDown();
        }
    }

    /** Um da família apanhou de um jogador: os dormentes da família com "family_wake_range" por perto acordam. */
    private void wakeFamily(Player cause) {
        String family = getFamily();
        for (GeoRpgMob other : level().getEntitiesOfClass(GeoRpgMob.class, getBoundingBox().inflate(FAMILY_SEARCH_RANGE),
                o -> o != this && o.dormant != null && o.isAlive() && family.equals(o.getFamily()))) {
            if (!other.entityData.get(DATA_DORMANT) || other.wakeTicksLeft > 0 || other.extinguishTicks > 0
                    || other.dormant.familyWakeRange() <= 0 || distanceTo(other) > other.dormant.familyWakeRange()) {
                continue;
            }
            other.startWake(cause);
        }
    }

    // --- A brasa do líder apaga ---

    /** O líder morreu: vira pedra (parado onde está) e morre em 1 a 3 segundos, creditando a quem machucou o líder. */
    public void extinguish(UUID credit) {
        if (extinguishTicks > 0 || !isAlive()) {
            return;
        }
        extinguishCredit = credit;
        extinguishTicks = 20 + getRandom().nextInt(41);
        answerDelay = 0;
        answerTarget = null;
        wakeTicksLeft = 0;
        resting = false;
        returningToPerch = false;
        clearAlert();
        clearThreat();
        setTarget(null);
        getNavigation().stop();
        clearAction();
        entityData.set(DATA_DORMANT, false);
    }

    private void tickExtinguish() {
        setTarget(null);
        setStone(getStoneFactor() + 0.07F);
        if (tickCount % 4 == 0 && level() instanceof ServerLevel server) {
            server.sendParticles(new BlockParticleOption(ParticleTypes.BLOCK, Blocks.DEEPSLATE_TILES.defaultBlockState()),
                    getX(), getY() + getBbHeight() * 0.5, getZ(), 5, 0.25, 0.3, 0.25, 0.05);
        }
        if (--extinguishTicks > 0) {
            return;
        }
        playSound(SoundEvents.DEEPSLATE_BRICKS_BREAK, 1.2F, 0.6F);
        Player credit = extinguishCredit == null ? null : level().getPlayerByUUID(extinguishCredit);
        DamageSource source = credit != null ? damageSources().playerAttack(credit) : damageSources().generic();
        setHealth(0F);
        die(source);
    }

    /** Volta a lutar no meio da volta ao poleiro. */
    private void stopReturning() {
        returningToPerch = false;
        returnToPerchTicks = 0;
        idleTicks = 0;
        getNavigation().stop();
    }

    /**
     * Voltando ao poleiro: regenera aos poucos e chega exatamente ao ponto. Volta a lutar se um jogador chegar
     * perto do poleiro (o atacante é tratado em {@link #hurt}).
     */
    private void tickReturn() {
        if (tickCount % WAKE_CHECK_TICKS == 0) {
            Player near = watchedPlayer(perchPos);
            if (near != null) {
                stopReturning();
                setTarget(near);
                return;
            }
        }
        if (dormant.regenPerSecond() > 0 && getHealth() < getMaxHealth()) {
            heal(getMaxHealth() * dormant.regenPerSecond() / 20F);
        }
        double distanceSqr = distanceToSqr(perchPos);
        if (distanceSqr < PERCH_LAND_DISTANCE_SQR || ++returnToPerchTicks > RETURN_TO_PERCH_TIMEOUT_TICKS) {
            landOnPerch();
            return;
        }
        double speed = getDefinition().movement().returnHome();
        if (distanceSqr < PERCH_APPROACH_DISTANCE_SQR) {
            // Últimos blocos em linha reta até o ponto exato (o caminho do navegador termina perto, não nele).
            getNavigation().stop();
            getMoveControl().setWantedPosition(perchPos.x, perchPos.y, perchPos.z, speed);
        } else if (tickCount % WAKE_CHECK_TICKS == 0 || getNavigation().isDone()) {
            getNavigation().moveTo(perchPos.x, perchPos.y, perchPos.z, speed);
        }
    }

    /**
     * Pousa no poleiro: posição e direção exatas, parado de verdade (inclusive o comando vertical do voo, que
     * sem IA ficaria preso e a levaria para cima), vida cheia, e vira estátua tocando "rest_anim".
     */
    private void landOnPerch() {
        getNavigation().stop();
        teleportTo(perchPos.x, perchPos.y, perchPos.z);
        facePerch();
        setDeltaMovement(Vec3.ZERO);
        stopMoveInputs();
        setHealth(getMaxHealth());
        resetPhase();
        entityData.set(DATA_DORMANT, true);
        returningToPerch = false;
        resting = true;
        idleTicks = 0;
        returnToPerchTicks = 0;
        playAction(dormant.restAnim(), dormant.restAnimTicks());
    }

    /** Vira o corpo, a cabeça e o olhar inteiros para a direção do poleiro (sem interpolar do ângulo anterior). */
    private void facePerch() {
        setYRot(perchYaw);
        setXRot(0F);
        yRotO = perchYaw;
        yBodyRot = perchYaw;
        yBodyRotO = perchYaw;
        yHeadRot = perchYaw;
        yHeadRotO = perchYaw;
    }

    private void stopMoveInputs() {
        setXxa(0);
        setYya(0);
        setZza(0);
    }

    /**
     * Sem IA (estátua ou despertando) o vanilla zera xxa e zza, mas não yya: o último comando vertical do
     * controle de voo ficaria valendo para sempre e o mob subiria (ou desceria) sem parar.
     */
    @Override
    public void aiStep() {
        if (isImmobile()) {
            stopMoveInputs();
        }
        super.aiStep();
    }

    /** Voltando ao poleiro: os objetivos de alvo não pegam ninguém (o poleiro decide quando voltar a lutar). */
    @Override
    public boolean canAttack(LivingEntity target) {
        return !returningToPerch && super.canAttack(target);
    }

    /** Com poleiro, a volta é a do poleiro (com regeneração), não a coleira da zona. */
    @Override
    protected boolean usesZoneLeash() {
        return dormant == null;
    }

    public boolean isReturningToPerch() {
        return returningToPerch;
    }

    // --- Voo ---

    /** Liga o voo: sem gravidade, controle de movimento e navegação aéreos (os do morcego e da abelha). */
    private void enableFlight(MobDefinition.Flight config) {
        flight = config;
        setNoGravity(true);
        AttributeInstance flying = getAttribute(Attributes.FLYING_SPEED);
        if (flying != null) {
            flying.setBaseValue(config.flyingSpeed());
        }
        moveControl = config.cruiseSpeed() > 0 ? new FlyerMoveControl(this, config) : new FlyingMoveControl(this, 20, true);
        FlyingPathNavigation air = new FlyingPathNavigation(this, level());
        air.setCanOpenDoors(false);
        air.setCanFloat(true);
        air.setCanPassDoors(true);
        navigation = air;
    }

    public void setFlightControlled(boolean controlled) {
        flightControlled = controlled;
    }

    /** Golpe em andamento ou habilidade comandando o corpo: o controle de voo não mexe na velocidade. */
    public boolean isMovementScripted() {
        return flightControlled || isTransitioning() || (isAttacking() && !isTrackingWindup());
    }

    /**
     * Armando um golpe com "track": o mob ainda voa para o alvo (o FlyerCombatGoal dirige), até o primeiro
     * golpe ou a primeira investida (dali em diante o movimento é da física).
     */
    public boolean isTrackingWindup() {
        return isAttacking() && attack.track() && attackTicks < attack.trackUntilTick();
    }

    public MobDefinition.Flight getFlight() {
        return flight;
    }

    /** Atualiza a velocidade medida do alvo (média suavizada do deslocamento por tick). */
    private void trackTargetMotion() {
        LivingEntity target = getTarget();
        if (target != trackedTarget) {
            trackedTarget = target;
            lastTargetPos = target == null ? null : target.position();
            targetVelocity = Vec3.ZERO;
            return;
        }
        if (target == null) {
            return;
        }
        Vec3 now = target.position();
        Vec3 step = now.subtract(lastTargetPos);
        lastTargetPos = now;
        if (step.lengthSqr() > 4) {
            step = Vec3.ZERO; // teleporte, não movimento
        }
        targetVelocity = targetVelocity.scale(0.6).add(step.scale(0.4));
    }

    /**
     * Onde o alvo vai estar daqui a {@code ticks} ticks, se mantiver o movimento horizontal (pulos não entram:
     * a altura medida oscila demais).
     */
    public Vec3 predictPosition(LivingEntity target, int ticks) {
        Vec3 velocity = target == trackedTarget ? targetVelocity : Vec3.ZERO;
        return target.position().add(velocity.x * ticks, 0, velocity.z * ticks);
    }

    public boolean isFlyer() {
        return flight != null && swim == null;
    }

    @Override
    protected Goal createStrollGoal() {
        if (swim != null) {
            return new SwimStrollGoal(this, swim, getDefinition().movement().stroll(), 60);
        }
        if (flight != null) {
            return new FlyingStrollGoal(this, getDefinition().movement().stroll(), flight, 120);
        }
        return super.createStrollGoal();
    }

    /** Voador não leva dano de queda (os mergulhos e o ground_slam contam como queda para o vanilla). */
    @Override
    public boolean causeFallDamage(float fallDistance, float multiplier, DamageSource source) {
        if (flight != null) {
            return false;
        }
        return super.causeFallDamage(fallDistance, multiplier, source);
    }

    /** Sem gravidade, o corpo morto ficaria parado no ar durante a animação de morte. */
    @Override
    public void die(DamageSource source) {
        super.die(source);
        setNoGravity(false);
        rayRunner.clear();
        if (!level().isClientSide) {
            entityData.set(DATA_BEAMS, new CompoundTag());
        }
        entityData.set(DATA_DORMANT, false);
        if (!level().isClientSide && isFamilyLeader() && getFamily() != null) {
            extinguishFamily(source);
        }
    }

    /** A brasa do líder apagou: os outros da família a até "family_death_range" blocos viram pedra e morrem. */
    private void extinguishFamily(DamageSource source) {
        float range = getDefinition().model().map(MobDefinition.Model::familyDeathRange).orElse(0F);
        String family = getFamily();
        ServerPlayer killer = source.getEntity() instanceof ServerPlayer player ? player : null;
        ServerPlayer credit = getTopDamageDealer(killer);
        UUID creditId = credit == null ? null : credit.getUUID();
        for (GeoRpgMob other : level().getEntitiesOfClass(GeoRpgMob.class, getBoundingBox().inflate(range),
                o -> o != this && o.isAlive() && family.equals(o.getFamily()) && !o.isFamilyLeader())) {
            other.extinguish(creditId);
        }
    }

    // --- Nado ---

    /** Liga o nado: controle e navegação de água, o voo equivalente para a luta (ver {@link MobSwim}). */
    private void enableSwim(MobSwim config) {
        swim = config;
        flight = config.asFlight();
        moveControl = new SwimMoveControl(this, config);
        navigation = new WaterBoundPathNavigation(this, level());
        setPathfindingMalus(PathType.WATER, 0F);
    }

    public boolean isSwimmer() {
        return swim != null;
    }

    public MobSwim getSwim() {
        return swim;
    }

    public boolean isLeaping() {
        return leaping;
    }

    /** Animação de peixe no seco, ou "" (cliente e servidor). */
    public String getStrandedAnim() {
        return entityData.get(DATA_STRANDED);
    }

    @Override
    public boolean canBreatheUnderwater() {
        return swim != null || super.canBreatheUnderwater();
    }

    /** A correnteza não arrasta quem nada (ele nada contra ela). */
    @Override
    public boolean isPushedByFluid() {
        return swim == null && super.isPushedByFluid();
    }

    /**
     * Na água, quem nada se move só pela velocidade que o controle de nado deixou, com o atrito da água: sem a
     * entrada de movimento do vanilla e sem o pulo para fora d'água ao encostar na margem.
     */
    @Override
    public void travel(Vec3 input) {
        if (swim != null && isInWater() && isControlledByLocalInstance()) {
            move(MoverType.SELF, getDeltaMovement());
            setDeltaMovement(getDeltaMovement().scale(SwimMoveControl.WATER_DRAG));
            calculateEntityAnimation(true);
            return;
        }
        super.travel(input);
    }

    /** A reta do mob até o ponto (pelo meio do corpo) passa só por água. */
    public boolean canSwimStraightTo(Vec3 point) {
        double lift = getBbHeight() * 0.5;
        Vec3 from = position().add(0, lift, 0);
        Vec3 line = point.add(0, lift, 0).subtract(from);
        int steps = Math.max(1, Mth.ceil(line.length() / 0.5));
        for (int i = 1; i <= steps; i++) {
            if (!WaterColumn.isWater(level(), BlockPos.containing(from.add(line.scale(i / (double) steps))))) {
                return false;
            }
        }
        return true;
    }

    /**
     * Um tick do nado no servidor: espirro ao furar a lâmina, o fim do salto, o salto à toa (sem alvo), a
     * desistência do alvo que saiu da água e, no seco, o debater (pulos até a água) e o fôlego.
     */
    private void swimStep() {
        boolean wet = isInWater();
        if (wet != wasInWater) {
            wasInWater = wet;
            splash();
        }
        if (leaping) {
            leapTicks++;
            boolean landed = (wet && leapTicks > 3 && getDeltaMovement().y <= 0) || (onGround() && !wet);
            if (landed || leapTicks > LEAP_MAX_TICKS) {
                leaping = false;
            } else {
                faceMotion();
                return;
            }
        }
        if (wet) {
            dryTicks = 0;
            hopCooldown = 0;
            entityData.set(DATA_STRANDED, "");
            LivingEntity target = getTarget();
            if (target != null && !target.isInWater() && !isAttacking()) {
                if (++targetDryTicks > swim.giveUpTicks()) {
                    targetDryTicks = 0;
                    setTarget(null);
                    clearThreat();
                    getNavigation().stop();
                }
            } else {
                targetDryTicks = 0;
            }
            MobSwim.Leap leap = swim.leap().orElse(null);
            if (target == null && leap != null && !isAttacking() && actionTicksLeft <= 0
                    && getRandom().nextFloat() < leap.perMinute() / 1200F) {
                float yaw = getYRot() * Mth.DEG_TO_RAD + (getRandom().nextFloat() - 0.5F) * 1.2F;
                tryLeap(new Vec3(-Mth.sin(yaw), 0, Mth.cos(yaw)), leap.distance(), leap.height());
            }
            return;
        }
        MobSwim.Stranded stranded = swim.stranded();
        entityData.set(DATA_STRANDED, stranded.anim());
        dryTicks++;
        if (stranded.airTicks() > 0 && dryTicks > stranded.airTicks() && dryTicks % 20 == 0) {
            hurt(damageSources().dryOut(), 1F);
        }
        if (onGround() && --hopCooldown <= 0) {
            hopCooldown = stranded.hopTicks();
            Vec3 toward = nearestWater(stranded.search());
            if (toward == null) {
                float yaw = getRandom().nextFloat() * Mth.TWO_PI;
                toward = new Vec3(-Mth.sin(yaw), 0, Mth.cos(yaw));
            }
            setDeltaMovement(toward.x * stranded.hopSpeed(), stranded.hopUp(), toward.z * stranded.hopSpeed());
            hasImpulse = true;
            faceMotion();
        }
    }

    /** Teto do salto (ticks): se não voltou para a água até lá, conta como no seco. */
    private static final int LEAP_MAX_TICKS = 60;

    /** Direção horizontal (unitária) até a água mais perto a até {@code radius} blocos, ou null. */
    private Vec3 nearestWater(int radius) {
        BlockPos base = blockPosition();
        BlockPos.MutableBlockPos cursor = new BlockPos.MutableBlockPos();
        Vec3 best = null;
        double bestDistance = Double.MAX_VALUE;
        for (int dx = -radius; dx <= radius; dx++) {
            for (int dz = -radius; dz <= radius; dz++) {
                for (int dy = -2; dy <= 1; dy++) {
                    cursor.set(base.getX() + dx, base.getY() + dy, base.getZ() + dz);
                    if (!WaterColumn.isWater(level(), cursor)) {
                        continue;
                    }
                    double distance = dx * dx + dz * dz + dy * dy * 0.25;
                    if (distance < bestDistance && distance > 0) {
                        bestDistance = distance;
                        best = new Vec3(cursor.getX() + 0.5 - getX(), 0, cursor.getZ() + 0.5 - getZ());
                    }
                }
            }
        }
        return best == null || best.lengthSqr() < 1.0E-4 ? best : best.normalize();
    }

    /** Vira o corpo para onde está indo (no salto e nos pulos do seco). */
    private void faceMotion() {
        Vec3 motion = getDeltaMovement();
        if (motion.horizontalDistanceSqr() > 1.0E-4) {
            float yaw = (float) (Mth.atan2(motion.z, motion.x) * Mth.RAD_TO_DEG) - 90F;
            setYRot(yaw);
            yBodyRot = yaw;
            yHeadRot = yaw;
        }
    }

    /** O salto por cima do alvo, na luta: cai do outro lado dele, um pouco mais alto que o salto à toa. */
    public boolean tryLeapOver(LivingEntity target) {
        MobSwim.Leap leap = swim == null ? null : swim.leap().orElse(null);
        if (leap == null) {
            return false;
        }
        Vec3 flat = new Vec3(target.getX() - getX(), 0, target.getZ() - getZ());
        double reach = flat.length();
        if (reach < 0.5) {
            return false;
        }
        double distance = Mth.clamp(reach * 2, 2.0, leap.distance() * 2.0);
        return tryLeap(flat.scale(1 / reach), distance, leap.height() + 0.6);
    }

    /**
     * Salta para fora d'água na direção dada (horizontal, unitária), subindo {@code height} acima da lâmina e
     * caindo a {@code distance} blocos. Só salta perto da superfície ("max_depth"), com o ar livre no caminho e
     * água no ponto de queda. O impulso é calculado para sair da água com a velocidade certa (a água freia 1/5
     * por tick; no ar, gravidade de 0,08 e atrito de 0,91 na horizontal).
     */
    private boolean tryLeap(Vec3 direction, double distance, double height) {
        MobSwim.Leap leap = swim.leap().orElse(null);
        if (leap == null || leaping || isAttacking() || !isInWater()) {
            return false;
        }
        double top = WaterColumn.surface(level(), BlockPos.containing(getX(), getY() + getBbHeight() * 0.5, getZ()));
        if (Double.isNaN(top) || top - (getY() + getBbHeight()) > leap.maxDepth()) {
            return false;
        }
        Vec3 landing = position().add(direction.scale(distance));
        BlockPos water = WaterColumn.findBelow(level(), Mth.floor(landing.x), Mth.floor(top) + 1, Mth.floor(landing.z), 2);
        if (water == null || Math.abs(WaterColumn.surface(level(), water) - top) > 0.6) {
            return false;
        }
        // O arco (parábola de "height" sobre a lâmina) precisa de ar livre.
        for (int i = 1; i <= 6; i++) {
            double t = i / 7.0;
            double arc = 4 * height * t * (1 - t);
            Vec3 at = position().add(direction.scale(distance * t));
            AABB box = getBoundingBox().move(at.x - getX(), top + arc - getY(), at.z - getZ());
            if (!level().noCollision(this, box)) {
                return false;
            }
        }
        double exitUp = Math.sqrt(2 * 0.08 * height) + 0.04;
        double depth = Math.max(0, top - getY());
        double up = exitUp + (1 - SwimMoveControl.WATER_DRAG) * depth;
        int airTicks = Math.max(4, (int) Math.round(2 * exitUp / 0.08));
        double inWaterTicks = Math.log(exitUp / up) / Math.log(SwimMoveControl.WATER_DRAG);
        double airSpeed = distance * 0.8 * (1 - 0.91) / (1 - Math.pow(0.91, airTicks));
        double forward = airSpeed / Math.pow(SwimMoveControl.WATER_DRAG, Math.max(0, inWaterTicks));
        forward = Math.min(forward, airSpeed * 2.5);
        getNavigation().stop();
        leaping = true;
        leapTicks = 0;
        setDeltaMovement(direction.x * forward, up, direction.z * forward);
        hasImpulse = true;
        faceMotion();
        playAction(leap.anim(), leap.animTicks());
        return true;
    }

    /** Espirro ao furar a lâmina (saindo ou voltando): o som e as partículas do salto. */
    private void splash() {
        MobSwim.Leap leap = swim.leap().orElse(null);
        if (leap == null || !(level() instanceof ServerLevel server)) {
            return;
        }
        leap.splashSound().ifPresent(sound -> sound.play(level(), this));
        Burst.emitAt(leap.splashParticles(), 0, server, this, null);
    }

    /** Altura (Y) do topo do primeiro bloco sólido abaixo do mob, ou NaN se não há chão perto (vazio). */
    private double groundBelow() {
        BlockPos.MutableBlockPos pos = blockPosition().mutable();
        int min = level().getMinBuildHeight();
        for (int i = 0; i < 32 && pos.getY() >= min; i++, pos.move(Direction.DOWN)) {
            BlockState state = level().getBlockState(pos);
            if (!state.getCollisionShape(level(), pos).isEmpty()) {
                return pos.getY() + state.getCollisionShape(level(), pos).max(Direction.Axis.Y);
            }
        }
        return Double.NaN;
    }

    /**
     * Mantém a altura de pairo: com alvo, os pés a combat_height dos pés dele; sem alvo, a hover_height do chão.
     * Corrige a velocidade vertical só quando o mob está parado (sem caminho) ou fora da faixa permitida;
     * durante o caminho o navegador sobe e desce sozinho. Sem chão por perto (sobre o vazio entre ilhas),
     * mantém a altura em que está.
     */
    private void hoverStep() {
        double ground = groundBelow();
        if (Double.isNaN(ground)) {
            return;
        }
        double height = getY() - ground;
        LivingEntity target = getTarget();
        double wantedY = target != null && target.isAlive()
                ? target.getY() + flight.combatHeight()
                : ground + flight.hoverHeight();
        if (moveControl instanceof FlyerMoveControl flyer) {
            // Voo novo: o controle sobe e desce até a altura quando não há destino (o caminho já leva a altura).
            if (getNavigation().isDone()) {
                flyer.holdAltitude(Mth.clamp(wantedY, ground + 0.4, ground + flight.maxHeight()));
            }
            return;
        }
        boolean outside = height > flight.maxHeight() || height < 0.4;
        if (getNavigation().isDone() || outside) {
            double step = Mth.clamp((wantedY - getY()) * 0.15, -flight.climbSpeed(), flight.climbSpeed());
            Vec3 motion = getDeltaMovement();
            setDeltaMovement(motion.x, step, motion.z);
        }
    }

    /**
     * Bote mirado de mob de chão: o impulso que leva até a frente do alvo no tick do golpe seguinte, sem passar do
     * "forward" do JSON. Mede só na direção em que o mob já está virado: quem saiu de lado depois da trava escapa.
     */
    private double aimedGroundImpulse(MobAttack.Lunge lunge, Vec3 facing) {
        int ticks = Math.max(1, attack.hitTickAfter(lunge.tick()) - lunge.tick());
        double along = predictPosition(attackTarget, ticks).subtract(position()).dot(facing);
        double travel = along - (getBbWidth() + attackTarget.getBbWidth()) * 0.5 - LUNGE_STOP_GAP;
        return Math.min(lunge.forward(), Math.max(0, travel) / groundTravel(lunge.up(), ticks));
    }

    /** Blocos que um impulso horizontal de 1 anda em {@code ticks} ticks, em chão plano (atrito do chão e do ar). */
    private static double groundTravel(double up, int ticks) {
        double distance = 0;
        double speed = 1;
        double height = 0;
        double rise = up - 0.0784;
        boolean grounded = true;
        for (int i = 0; i < ticks; i++) {
            distance += speed;
            speed *= grounded ? 0.546 : 0.91;
            height += rise;
            grounded = height <= 0;
            rise = grounded ? -0.0784 : (rise - 0.08) * 0.98;
            height = Math.max(0, height);
        }
        return distance;
    }

    /** Nome ("anim") do último golpe começado, ou "". */
    public String lastAttackAnim() {
        return lastAttackIndex >= 0 && lastAttackIndex < attacks.size() ? attacks.get(lastAttackIndex).anim() : "";
    }

    /** Índice do golpe com essa "anim", se ele vale agora (fase e recarga própria); senão -1. */
    public int readyAttack(String anim) {
        for (int i = 0; i < attacks.size(); i++) {
            if (attacks.get(i).anim().equals(anim) && isAttackAvailable(i)) {
                return i;
            }
        }
        return -1;
    }

    /**
     * Investida de um mob voador: o impulso vai em direção ao alvo, para cima ou para baixo. "forward" do
     * lunge é o teto; o impulso é o necessário para chegar ao alvo no tick do primeiro golpe, contando o
     * arrasto do ar (0,91 por tick).
     */
    private Vec3 aimedLunge(MobAttack.Lunge lunge) {
        Vec3 from = position().add(0, getBbHeight() * 0.5, 0);
        int ticks = Math.max(1, attack.firstHitTick() - lunge.tick());
        Vec3 to = predictPosition(attackTarget, ticks).add(0, attackTarget.getBbHeight() * 0.55, 0);
        double drag = 0.91;
        if (swim != null && moveControl instanceof SwimMoveControl water) {
            // O bote de quem nada fica na água (no máximo encosta na lâmina) e freia com o atrito dela.
            double half = getBbHeight() * 0.5;
            to = new Vec3(to.x, Math.min(to.y, water.clampY(to.x, to.y - half, to.z) + half + swim.surfaceGap()), to.z);
            drag = SwimMoveControl.WATER_DRAG;
        }
        Vec3 line = to.subtract(from);
        double distance = line.length();
        if (distance < 1.0E-4) {
            return Vec3.ZERO;
        }
        double factor = (1 - Math.pow(drag, ticks)) / (1 - drag);
        double impulse = Math.min(lunge.forward(), Math.max(0, distance - 0.6) / factor);
        return line.scale(impulse / distance);
    }

    /** Escala só visual do modelo (1 = como foi exportado). Lida pelo renderer a cada quadro. */
    public float getRenderScale() {
        return entityData.get(DATA_RENDER_SCALE);
    }

    @Override
    protected Goal createMeleeGoal() {
        MobDefinition definition = getDefinition();
        if (definition != null && definition.swim().isPresent()) {
            return new SwimmerCombatGoal(this, definition.swim().get());
        }
        if (definition != null && definition.model().isPresent()) {
            MobDefinition.Flight air = definition.model().flatMap(MobDefinition.Model::flight).orElse(null);
            if (air != null && air.cruiseSpeed() > 0) {
                if (air.combat().ranged().isPresent()) {
                    return new GazerCombatGoal(this, air.combat(), air.combat().ranged().get());
                }
                return new FlyerCombatGoal(this, air.combat());
            }
            return new TimedMeleeAttackGoal(this, chaseSpeed(), definition.spacing().orElse(null));
        }
        return super.createMeleeGoal();
    }

    /** Id do modelo, ex.: "oldstories:wendigo". Sincronizado com o cliente. */
    public String getModelId() {
        return entityData.get(DATA_MODEL);
    }

    // --- Hitbox vinda do JSON ---

    @Override
    protected EntityDimensions getDefaultDimensions(Pose pose) {
        if (getModelId().isEmpty()) {
            return super.getDefaultDimensions(pose);
        }
        return EntityDimensions.scalable(entityData.get(DATA_WIDTH), entityData.get(DATA_HEIGHT));
    }

    @Override
    public void onSyncedDataUpdated(EntityDataAccessor<?> key) {
        super.onSyncedDataUpdated(key);
        if (DATA_BEAMS.equals(key) && level() != null && level().isClientSide) {
            previousBeams = beams;
            beams = entityData.get(DATA_BEAMS);
            beamsTick = tickCount;
        }
        if (DATA_WIDTH.equals(key) || DATA_HEIGHT.equals(key) || DATA_MODEL.equals(key)) {
            refreshDimensions();
        }
    }

    // --- Animação de ação (ataques, dano, habilidades) ---

    /**
     * Toca uma animação do arquivo do modelo por {@code ticks} ticks. É assim que as habilidades
     * do JSON animam o mob: {@code mob.playAction("howl", 40)}.
     */
    public void playAction(String anim, int ticks) {
        if (level().isClientSide) {
            return;
        }
        actionCounter++;
        actionTicksLeft = ticks;
        entityData.set(DATA_ACTION, actionCounter + "|" + anim);
    }

    private void clearAction() {
        actionTicksLeft = 0;
        if (!entityData.get(DATA_ACTION).isEmpty()) {
            entityData.set(DATA_ACTION, "");
        }
    }

    // --- Ataque sincronizado com a animação ---

    public boolean isAttacking() {
        return attackTicks >= 0;
    }

    public boolean canStartAttack() {
        return !attacks.isEmpty() && !isAttacking() && cooldownTicks <= 0 && !isReturningHome() && !returningToPerch
                && !isTransitioning() && !isHoldingStill();
    }

    /** Armando o golpe (antes do primeiro impacto): ainda pode girar para o alvo. */
    public boolean isWindingUp() {
        return isAttacking() && attackTicks < attack.facingUntilTick();
    }

    /** Distância em blocos entre a borda da hitbox do mob e a do alvo (0 = colados). */
    public double attackGap(LivingEntity target) {
        double dx = Math.max(0, Math.max(getBoundingBox().minX - target.getBoundingBox().maxX,
                target.getBoundingBox().minX - getBoundingBox().maxX));
        double dz = Math.max(0, Math.max(getBoundingBox().minZ - target.getBoundingBox().maxZ,
                target.getBoundingBox().minZ - getBoundingBox().maxZ));
        return Math.sqrt(dx * dx + dz * dz);
    }

    /** Tem algum ataque que alcança o alvo daqui? (O objetivo de IA usa isso para parar de andar.) */
    public boolean hasAttackInRange(LivingEntity target) {
        double gap = attackGap(target);
        for (int i = 0; i < attacks.size(); i++) {
            if (isAttackAvailable(i) && attacks.get(i).inRange(gap)) {
                return true;
            }
        }
        return false;
    }

    /** O golpe vale agora? (liberado pela fase e fora da recarga própria dele) */
    private boolean isAttackAvailable(int index) {
        if (phases != null) {
            List<String> unavailable = entityData.get(DATA_PHASE) == PHASE_FIRST
                    ? phases.lockedAttacks() : phases.retiredAttacks();
            if (unavailable.contains(attacks.get(index).anim())) {
                return false;
            }
        }
        return index >= attackReadyAt.length || level().getGameTime() >= attackReadyAt[index];
    }

    /** O primeiro golpe da fase nova, quando o alvo estiver ao alcance dele; senão, um golpe sorteado. */
    public boolean startAttackOrFollowUp(LivingEntity target) {
        if (openerIndex >= 0 && startAttack(target, openerIndex)) {
            openerIndex = -1;
            return true;
        }
        return startAttack(target);
    }

    /**
     * Sorteia o ataque desta investida entre os que alcançam o alvo, por peso. Evita repetir o
     * último quando existe outra opção, para a luta não virar o mesmo golpe em sequência.
     */
    private int pickAttack(LivingEntity target) {
        double gap = attackGap(target);
        List<Integer> pool = new ArrayList<>();
        for (int i = 0; i < attacks.size(); i++) {
            if (isAttackAvailable(i) && attacks.get(i).inRange(gap)) {
                pool.add(i);
            }
        }
        if (pool.isEmpty()) {
            return -1;
        }
        if (pool.size() > 1) {
            pool.removeIf(i -> i == lastAttackIndex);
        }
        float total = 0;
        for (int i : pool) {
            total += attacks.get(i).weight();
        }
        float roll = getRandom().nextFloat() * total;
        for (int i : pool) {
            roll -= attacks.get(i).weight();
            if (roll <= 0) {
                return i;
            }
        }
        return pool.get(pool.size() - 1);
    }

    /**
     * Sorteia o próximo golpe por peso, sem olhar o alcance (o voador escolhe antes e se posiciona para ele).
     * Evita repetir o último. -1 sem ataques.
     */
    public int planAttack() {
        if (pendingFollowUp >= 0) {
            return pendingFollowUp;
        }
        List<Integer> pool = new ArrayList<>();
        for (int i = 0; i < attacks.size(); i++) {
            if (isAttackAvailable(i)) {
                pool.add(i);
            }
        }
        if (pool.size() > 1) {
            pool.removeIf(i -> i == lastAttackIndex);
        }
        if (pool.isEmpty()) {
            return -1;
        }
        float total = 0;
        for (int i : pool) {
            total += attacks.get(i).weight();
        }
        float roll = getRandom().nextFloat() * total;
        for (int i : pool) {
            roll -= attacks.get(i).weight();
            if (roll <= 0) {
                return i;
            }
        }
        return pool.get(pool.size() - 1);
    }

    /** O último golpe pediu uma emenda ("follow_up")? O voador pula o intervalo de circular. */
    public boolean hasFollowUp() {
        return pendingFollowUp >= 0;
    }

    public MobAttack attackAt(int index) {
        return attacks.get(index);
    }

    /** Começa um ataque sorteado. Retorna falso se nenhum alcança o alvo daqui. */
    public boolean startAttack(LivingEntity target) {
        if (!canStartAttack()) {
            return false;
        }
        int index = pickAttack(target);
        return index >= 0 && beginAttack(target, index);
    }

    /** Começa o golpe {@code index}, se ele alcança o alvo daqui. */
    public boolean startAttack(LivingEntity target, int index) {
        if (!canStartAttack() || index < 0 || index >= attacks.size()
                || !attacks.get(index).inRange(attackGap(target))) {
            return false;
        }
        return beginAttack(target, index);
    }

    private boolean beginAttack(LivingEntity target, int index) {
        lastAttackIndex = index;
        pendingFollowUp = -1;
        attack = attacks.get(index);
        attackTarget = target;
        attackTicks = 0;
        attackConnected = false;
        if (index < attackReadyAt.length && attack.rechargeTicks() > 0) {
            attackReadyAt[index] = level().getGameTime() + attack.rechargeTicks();
        }
        rayRunner.begin(attack);
        entityData.set(DATA_ATTACKING, true);
        playAction(attack.anim(), attack.lengthTicks());
        attack.sound().ifPresent(sound -> sound.play(level(), this));
        return true;
    }

    /**
     * Gira o corpo inteiro (não só a cabeça) na direção do alvo, até turn_speed graus por tick.
     * Sem isso o corpo de um quadrúpede fica parado na direção em que vinha andando e a mordida
     * sai de lado.
     */
    public void faceTarget(LivingEntity target) {
        double dx = target.getX() - getX();
        double dz = target.getZ() - getZ();
        if (dx * dx + dz * dz < 1.0E-4 || attack == null) {
            return;
        }
        float wanted = (float) (Mth.atan2(dz, dx) * Mth.RAD_TO_DEG) - 90F;
        float yaw = Mth.approachDegrees(getYRot(), wanted, attack.turnSpeed());
        setYRot(yaw);
        yBodyRot = yaw;
        yHeadRot = yaw;
    }

    /** Vira corpo e cabeça para o alvo, no máximo {@code speed} graus (entre um golpe e outro). */
    public void turnTowards(LivingEntity target, float speed) {
        double dx = target.getX() - getX();
        double dz = target.getZ() - getZ();
        if (dx * dx + dz * dz < 1.0E-4) {
            return;
        }
        float wanted = (float) (Mth.atan2(dz, dx) * Mth.RAD_TO_DEG) - 90F;
        setBodyFacing(Mth.approachDegrees(getYRot(), wanted, speed));
    }

    void setBodyFacing(float yaw) {
        setYRot(yaw);
        yBodyRot = yaw;
        yHeadRot = yaw;
    }

    public boolean isFacingLocked() {
        return facingLocked;
    }

    public void setFacingLocked(boolean locked) {
        facingLocked = locked;
    }

    // --- Fases ---

    /** Trocando de fase agora (sem atacar e sem levar dano). */
    public boolean isTransitioning() {
        return transitionTicks > 0;
    }

    /** Um tick das fases no servidor: dispara a troca quando a vida cai e conduz o estouro. */
    private void tickPhases(ServerLevel server) {
        if (phases == null || !isAlive()) {
            return;
        }
        if (transitionTicks <= 0) {
            if (entityData.get(DATA_PHASE) == PHASE_FIRST && !returningToPerch
                    && getHealth() <= getMaxHealth() * phases.healthFraction()) {
                startTransition();
            }
            return;
        }
        int elapsed = phases.transitionTicks() - transitionTicks;
        if (elapsed == phases.burstTick()) {
            burst(server);
        }
        if (--transitionTicks == 0) {
            finishTransition();
        }
    }

    private void startTransition() {
        if (isAttacking()) {
            endAttack();
        }
        rayRunner.clear();
        getNavigation().stop();
        transitionTicks = phases.transitionTicks();
        entityData.set(DATA_PHASE, PHASE_BREAKING);
        playAction(phases.transitionAnim(), transitionTicks);
        phases.startSounds().forEach(sound -> sound.play(level(), this));
    }

    /** O estouro: o grito, a onda, o empurrão e a pele da fase nova. */
    private void burst(ServerLevel server) {
        phases.burstSounds().forEach(sound -> sound.play(server, this));
        phases.burstParticles().forEach(particles -> particles.emit(server, this, null));
        phases.burstFx().ifPresent(fx -> {
            float yaw = getYRot() * Mth.DEG_TO_RAD;
            FxNet.play(server, fx, position(), new Vec3(-Mth.sin(yaw), 0, Mth.cos(yaw)));
        });
        phases.texture().ifPresent(texture -> setTexture(texture.toString()));
        double radius = phases.pushRadius();
        if (radius <= 0) {
            return;
        }
        for (Player player : server.getEntitiesOfClass(Player.class, getBoundingBox().inflate(radius),
                player -> !player.isCreative() && !player.isSpectator() && player.distanceTo(this) <= radius)) {
            player.knockback(phases.pushStrength(), getX() - player.getX(), getZ() - player.getZ());
            player.setDeltaMovement(player.getDeltaMovement().add(0, 0.25, 0));
            player.hurtMarked = true;
        }
    }

    private void finishTransition() {
        entityData.set(DATA_PHASE, PHASE_SECOND);
        cooldownTicks = OPENER_DELAY_TICKS;
        openerIndex = -1;
        phases.opener().ifPresent(anim -> {
            for (int i = 0; i < attacks.size(); i++) {
                if (attacks.get(i).anim().equals(anim)) {
                    openerIndex = i;
                    break;
                }
            }
        });
    }

    private void resetPhase() {
        transitionTicks = 0;
        openerIndex = -1;
        attackReadyAt = new long[attacks.size()];
        if (phases != null) {
            entityData.set(DATA_PHASE, PHASE_FIRST);
            setTexture(baseTexture);
        }
    }

    // --- Raios (cliente) ---

    /** Linhas de raio recebidas por último (cliente). */
    public CompoundTag getBeams() {
        return beams;
    }

    /** As do pacote anterior, para interpolar. */
    public CompoundTag getPreviousBeams() {
        return previousBeams;
    }

    /** Em que tick (tickCount do cliente) chegaram as de agora. */
    public int getBeamsTick() {
        return beamsTick;
    }

    public String getDangleSource() {
        return entityData.get(DATA_DANGLE);
    }

    @Override
    public void tick() {
        super.tick();
        // No cliente o corpo de um mob parado não acompanha a cabeça; durante o ataque, acompanha.
        if (level().isClientSide && entityData.get(DATA_ATTACKING)) {
            yBodyRot = yHeadRot;
        }
        // Estátua (ou despertando): corpo e cabeça na direção dela, sem o giro do corpo que o cliente faz sozinho.
        if (level().isClientSide && entityData.get(DATA_DORMANT)) {
            yBodyRot = getYRot();
            yBodyRotO = yRotO;
            yHeadRot = getYRot();
            yHeadRotO = yRotO;
        }
        if (level().isClientSide) {
            trackGait();
        } else if (dormant != null) {
            tickDormant();
        }
    }

    // --- Marchas (só no cliente) ---

    private static String encodeGaits(List<MobDefinition.Gait> gaits) {
        StringBuilder out = new StringBuilder();
        for (MobDefinition.Gait g : gaits) {
            if (out.length() > 0) {
                out.append(';');
            }
            // String.valueOf(float) não depende do idioma (sempre ponto decimal)
            out.append(g.anim()).append(',').append(g.stride()).append(',').append(g.cycle())
                    .append(',').append(g.enter()).append(',').append(g.exit());
        }
        return out.toString();
    }

    private List<MobDefinition.Gait> gaits() {
        String source = entityData.get(DATA_GAITS);
        if (!source.equals(clientGaitsSource)) {
            clientGaitsSource = source;
            List<MobDefinition.Gait> parsed = new ArrayList<>();
            for (String part : source.split(";")) {
                String[] f = part.split(",");
                if (f.length != 5) {
                    continue;
                }
                try {
                    parsed.add(new MobDefinition.Gait(f[0], Float.parseFloat(f[1]), Float.parseFloat(f[2]),
                            Float.parseFloat(f[3]), Float.parseFloat(f[4])));
                } catch (NumberFormatException ignored) {
                    // entrada inválida: a marcha é ignorada
                }
            }
            clientGaits = List.copyOf(parsed);
            gaitIndex = 0;
            gaitTicks = 0;
        }
        return clientGaits;
    }

    /**
     * Mede a velocidade horizontal real pela variação da posição neste tick (não pelo "limb swing", que
     * o vanilla limita e escala) e escolhe a marcha: a mais rápida cujo "enter" a velocidade alcança;
     * só sai de uma marcha quando a velocidade cai abaixo do "exit" dela; fica pelo menos
     * {@link #GAIT_MIN_TICKS} numa marcha.
     */
    private void trackGait() {
        double dx = getX() - xo;
        double dz = getZ() - zo;
        clientSpeed += SPEED_SMOOTHING * (Math.sqrt(dx * dx + dz * dz) - clientSpeed);
        List<MobDefinition.Gait> gaits = gaits();
        if (gaits.size() < 2) {
            gaitIndex = 0;
            return;
        }
        gaitTicks++;
        int fastest = 0;
        for (int i = 1; i < gaits.size(); i++) {
            if (clientSpeed >= gaits.get(i).enter()) {
                fastest = i;
            }
        }
        int target = gaitIndex;
        if (fastest > gaitIndex) {
            target = fastest;
        } else if (gaitIndex > 0 && clientSpeed < gaits.get(gaitIndex).exit()) {
            target = Math.min(fastest, gaitIndex - 1);
        }
        if (target != gaitIndex && gaitTicks >= GAIT_MIN_TICKS) {
            gaitIndex = target;
            gaitTicks = 0;
        }
    }

    /** Taxa da animação da marcha atual para a passada acompanhar o chão. */
    private double gaitRate() {
        MobDefinition.Gait gait = clientGaits.get(Math.min(gaitIndex, clientGaits.size() - 1));
        double stride = gait.stride() * getScale();
        double blocksPerSecond = clientSpeed * 20.0;
        return Mth.clamp(blocksPerSecond * gait.cycle() / Math.max(stride, 1.0E-3), GAIT_RATE_MIN, GAIT_RATE_MAX);
    }

    @Override
    protected void customServerAiStep() {
        super.customServerAiStep();
        if (level() instanceof ServerLevel server && !ambient.isEmpty() && isAlive()) {
            Burst.emitAmbient(ambient, server.getGameTime(), server, this);
        }
        if (cooldownTicks > 0) {
            cooldownTicks--;
        }
        trackTargetMotion();
        rayRunner.age();
        if (level() instanceof ServerLevel server) {
            tickPhases(server);
        }
        if (flight != null && swim == null && isAlive() && !isAttacking() && !isTransitioning() && !flightControlled
                && !returningToPerch && !entityData.get(DATA_DORMANT)) {
            hoverStep();
        }
        if (swim != null && isAlive()) {
            swimStep();
        }
        if (actionTicksLeft > 0 && --actionTicksLeft == 0) {
            clearAction();
        }
        tickTemperament();
        if (isAttacking()) {
            if (isReturningHome() || returningToPerch) {
                // Desistiu da luta (coleira ou volta ao poleiro): cancela o golpe.
                endAttack();
                clearAction();
            } else {
                runAttackTick();
            }
        }
        // set() só envia quando o conteúdo muda
        entityData.set(DATA_BEAMS, rayRunner.snapshot());
    }

    /** Um tick da linha do tempo do ataque: empurrões, partículas e golpes marcados para agora. */
    private void runAttackTick() {
        if (level() instanceof ServerLevel server) {
            Burst.emitAt(attack.effects(), attackTicks, server, this, attackTarget);
        }
        for (MobAttack.Lunge lunge : attack.lunges()) {
            if (lunge.tick() == attackTicks) {
                Vec3 forward;
                if (flight != null && lunge.forward() > 0 && attackTarget != null) {
                    forward = aimedLunge(lunge);
                } else {
                    float yaw = getYRot() * Mth.DEG_TO_RAD;
                    Vec3 facing = new Vec3(-Mth.sin(yaw), 0, Mth.cos(yaw));
                    double impulse = flight == null && lunge.aim() && attackTarget != null
                            ? aimedGroundImpulse(lunge, facing) : lunge.forward();
                    forward = facing.scale(impulse);
                }
                setDeltaMovement(getDeltaMovement().add(forward.x, forward.y + lunge.up(), forward.z));
                hasImpulse = true;
            }
        }
        for (MobAttack.Hit hit : attack.hits()) {
            if (hit.tick() == attackTicks) {
                if (!hit.once() || !attackConnected) {
                    strike(hit);
                }
            }
        }
        if (flight == null && attack.brakesAt(attackTicks)) {
            Vec3 motion = getDeltaMovement();
            setDeltaMovement(motion.x * LUNGE_BRAKE, motion.y, motion.z * LUNGE_BRAKE);
        }
        if (level() instanceof ServerLevel server) {
            rayRunner.tick(server, attack, attackTicks, attackTarget);
        }
        // Voador com voo novo: depois do primeiro golpe, freia o embalo (o rasante passa do alvo e para perto,
        // em vez de seguir vários blocos à deriva, sem controle, até o fim da animação).
        if (flight != null && flight.cruiseSpeed() > 0 && attackTicks > attack.firstHitTick()) {
            setDeltaMovement(getDeltaMovement().scale(FOLLOW_THROUGH_DRAG));
        }
        attackTicks++;
        if (attackTicks >= attack.lengthTicks()) {
            endAttack();
        }
    }

    private void endAttack() {
        pendingFollowUp = -1;
        if (attack != null && attack.followUp().isPresent()) {
            for (int i = 0; i < attacks.size(); i++) {
                if (attacks.get(i).anim().equals(attack.followUp().get())) {
                    pendingFollowUp = i;
                    break;
                }
            }
        }
        attackTicks = -1;
        attackTarget = null;
        cooldownTicks = attack == null ? 20 : attack.cooldownTicks();
        if (phases != null && entityData.get(DATA_PHASE) == PHASE_SECOND) {
            cooldownTicks = Math.round(cooldownTicks * phases.cooldownMul());
        }
        rayRunner.end();
        attack = null;
        entityData.set(DATA_ATTACKING, false);
    }

    /**
     * Um impacto: acerta só quem ainda está ao alcance, dentro do arco e à vista. Sem "aoe" acerta
     * apenas o alvo da investida; com "aoe", todo jogador na área (golpes de garra largos).
     */
    private void strike(MobAttack.Hit hit) {
        // A caixa vanilla não cresce em Y: sem folga, mob baixo (ou voador batendo de cima) erra por um degrau.
        double vertical = Math.max(hit.reachUp(), MIN_REACH_UP);
        AABB reach = getAttackBoundingBox().inflate(hit.reach(), vertical, hit.reach());
        List<LivingEntity> hurt = new ArrayList<>();
        if (hit.aoe()) {
            for (Player player : level().getEntitiesOfClass(Player.class, reach,
                    player -> !player.isCreative() && !player.isSpectator())) {
                hurt.add(player);
            }
        } else if (attackTarget != null && attackTarget.isAlive()
                && reach.intersects(attackTarget.getHitbox())) {
            hurt.add(attackTarget);
        }
        boolean connected = false;
        for (LivingEntity victim : hurt) {
            if (!inArc(victim, hit.arc()) || !getSensing().hasLineOfSight(victim)) {
                continue;
            }
            float damage = (float) getAttributeValue(Attributes.ATTACK_DAMAGE) * hit.damage();
            if (victim.hurt(damageSources().mobAttack(this), damage)) {
                connected = true;
                attackConnected = true;
                setLastHurtMob(victim);
                applyPush(victim, hit);
            }
        }
        if (connected) {
            hit.sound().ifPresent(sound -> sound.play(level(), this));
            if (level() instanceof ServerLevel server) {
                for (Burst burst : hit.particles()) {
                    burst.emit(server, this, hurt.isEmpty() ? null : hurt.get(0));
                }
            }
        }
    }

    /** O alvo está dentro da abertura do golpe, medida a partir da direção em que o mob está virado? */
    private boolean inArc(Entity target, float arc) {
        if (arc >= 360F) {
            return true;
        }
        double dx = target.getX() - getX();
        double dz = target.getZ() - getZ();
        if (dx * dx + dz * dz < 1.0E-4) {
            return true;
        }
        float toTarget = (float) (Mth.atan2(dz, dx) * Mth.RAD_TO_DEG) - 90F;
        return Math.abs(Mth.degreesDifference(getYRot(), toTarget)) <= arc / 2F;
    }

    private void applyPush(LivingEntity victim, MobAttack.Hit hit) {
        if (hit.knockback() > 0) {
            float yaw = getYRot() * Mth.DEG_TO_RAD;
            victim.knockback(hit.knockback(), Mth.sin(yaw), -Mth.cos(yaw));
        }
        if (hit.lift() > 0) {
            victim.setDeltaMovement(victim.getDeltaMovement().add(0, hit.lift(), 0));
        }
        if (hit.knockback() > 0 || hit.lift() > 0) {
            victim.hurtMarked = true;
        }
    }

    @Override
    public boolean hurt(DamageSource source, float amount) {
        // Trocando de fase: nada passa (menos /kill e o vazio).
        if (!level().isClientSide && isTransitioning() && !source.is(DamageTypeTags.BYPASSES_INVULNERABILITY)) {
            return false;
        }
        // Estátua que apanha acorda (antes do dano, para a animação de despertar vir no lugar da "hurt").
        if (!level().isClientSide && dormant != null && dormant.wakeOnDamage() && amount > 0
                && entityData.get(DATA_DORMANT) && wakeTicksLeft == 0) {
            startWake(source.getEntity() instanceof Player player ? player : null);
        }
        // Atacada enquanto volta ao poleiro: volta a lutar (antes do dano, para o agro e o HurtByTarget valerem).
        if (!level().isClientSide && returningToPerch && amount > 0 && source.getEntity() instanceof Player player
                && !player.isCreative() && !player.isSpectator()) {
            stopReturning();
        }
        if (!level().isClientSide && amount > 0 && getFamily() != null && source.getEntity() instanceof Player player
                && !player.isCreative() && !player.isSpectator()) {
            wakeFamily(player);
        }
        boolean hurt = super.hurt(source, amount);
        // Não interrompe o ataque: a telegrafia continua valendo mesmo se ele apanhar.
        // Dormente sem acordar por dano: a animação "hurt" taparia o poleiro e o contador não corre sem IA.
        if (hurt && !level().isClientSide && isAlive() && !isAttacking() && actionTicksLeft <= 0
                && !entityData.get(DATA_DORMANT)) {
            playAction(ANIM_HURT, hurtTicks);
        }
        return hurt;
    }

    // --- GeckoLib ---

    @Override
    public void registerControllers(AnimatableManager.ControllerRegistrar controllers) {
        String prefix = animationPrefix();
        RawAnimation idle = RawAnimation.begin().thenLoop(prefix + ".idle");
        RawAnimation walk = RawAnimation.begin().thenLoop(prefix + ".walk");
        RawAnimation perch = RawAnimation.begin().thenLoop(prefix + "." + ANIM_PERCH);
        controllers.add(new PhasedAnimationController<>(this, CONTROLLER, TRANSITION_TICKS, state -> {
                    String action = entityData.get(DATA_ACTION);
                    if (!action.isEmpty()) {
                        if (!action.equals(playingAction)) {
                            playingAction = action;
                            // O nome pode repetir (dois golpes iguais seguidos); o contador muda, e o
                            // reset força o GeckoLib a recomeçar a animação em vez de continuar nela.
                            state.getController().forceAnimationReset();
                        }
                        return state.setAndContinue(actionAnim(prefix, action));
                    }
                    playingAction = "";
                    if (entityData.get(DATA_DORMANT)) {
                        walkingAnim = false;
                        return state.setAndContinue(perch);
                    }
                    String stranded = entityData.get(DATA_STRANDED);
                    if (!stranded.isEmpty()) {
                        walkingAnim = false;
                        return state.setAndContinue(gaitAnims.computeIfAbsent(stranded,
                                key -> RawAnimation.begin().thenLoop(prefix + "." + key)));
                    }
                    // Não usa state.isMoving(): ele compara a velocidade do pacote com um limite fixo e,
                    // num mob controlado pelo servidor, fica ligando e desligando, reiniciando a caminhada.
                    float swing = state.getLimbSwingAmount();
                    walkingAnim = walkingAnim ? swing > WALK_STOP : swing > WALK_START;
                    if (!walkingAnim) {
                        return state.setAndContinue(idle);
                    }
                    List<MobDefinition.Gait> gaits = gaits();
                    if (gaits.isEmpty()) {
                        return state.setAndContinue(walk);
                    }
                    // a troca de marcha usa a transição do controlador (TRANSITION_TICKS)
                    String anim = gaits.get(Math.min(gaitIndex, gaits.size() - 1)).anim();
                    return state.setAndContinue(gaitAnims.computeIfAbsent(anim,
                            key -> RawAnimation.begin().thenLoop(prefix + "." + key)));
                })
                .setAnimationSpeedHandler(GeoRpgMob::animationSpeed));

        // Registrado depois do "main": nos ossos que os dois tocam (pálpebras da fase, aro, suportes) é este que vale.
        RawAnimation first = RawAnimation.begin().thenLoop(prefix + ".phase1");
        RawAnimation breaking = RawAnimation.begin().thenPlay(prefix + ".phase_break").thenLoop(prefix + ".phase2");
        RawAnimation second = RawAnimation.begin().thenLoop(prefix + ".phase2");
        controllers.add(new AnimationController<>(this, PHASE_CONTROLLER, TRANSITION_TICKS, state -> {
            int phase = entityData.get(DATA_PHASE);
            if (phase == PHASE_NONE) {
                return PlayState.STOP;
            }
            return state.setAndContinue(phase == PHASE_FIRST ? first : phase == PHASE_BREAKING ? breaking : second);
        }));
    }

    /** "12|claw_left" → a animação "animation.wendigo.claw_left" (em cache por nome). */
    private RawAnimation actionAnim(String prefix, String action) {
        String name = action.substring(action.indexOf('|') + 1);
        return actionAnims.computeIfAbsent(name, key -> RawAnimation.begin().thenPlay(prefix + "." + key));
    }

    /**
     * Velocidade das animações deste controlador. As ações ficam sempre em 1 para os golpes continuarem
     * batendo com os ticks do JSON. A locomoção, com "gaits", acompanha a velocidade real a cada quadro
     * (o {@link PhasedAnimationController} integra o tempo, então mudar a taxa não faz a animação pular);
     * sem "gaits", usa o walk_anim_speed fixo do JSON.
     */
    private double animationSpeed() {
        if (!entityData.get(DATA_ACTION).isEmpty() || !walkingAnim) {
            return 1.0;
        }
        if (!gaits().isEmpty()) {
            return gaitRate();
        }
        return entityData.get(DATA_WALK_ANIM_SPEED);
    }

    /** "oldstories:wendigo" → "animation.wendigo" (convenção do Blockbench). */
    private String animationPrefix() {
        ResourceLocation id = ResourceLocation.tryParse(getModelId());
        return "animation." + (id == null ? "missing" : id.getPath());
    }

    @Override
    public AnimatableInstanceCache getAnimatableInstanceCache() {
        return animationCache;
    }
}
