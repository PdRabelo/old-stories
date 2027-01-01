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
import com.oldstories.entity.goal.DuelistCombatGoal;
import com.oldstories.mob.BossAi;
import com.oldstories.mob.BossKit;
import com.oldstories.fx.FxNet;
import com.oldstories.mob.MobAttack;
import com.oldstories.mob.MobBurrow;
import com.oldstories.mob.MobDangle;
import com.oldstories.mob.MobDefinition;
import com.oldstories.mob.MobGuard;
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
import net.minecraft.world.level.block.Block;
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
    /** Kit de chefe: ossos translúcidos ("prefixo|alfa"; vazio = nenhum) e a animação de guarda parada da fase. */
    private static final EntityDataAccessor<String> DATA_TRANSLUCENT =
            SynchedEntityData.defineId(GeoRpgMob.class, EntityDataSerializers.STRING);
    private static final EntityDataAccessor<String> DATA_IDLE =
            SynchedEntityData.defineId(GeoRpgMob.class, EntityDataSerializers.STRING);
    /** Barra do chefe ("fase;fase|marca;marca|alcance"; vazio = nenhuma), para o {@code BossBarHud}. */
    private static final EntityDataAccessor<String> DATA_BAR =
            SynchedEntityData.defineId(GeoRpgMob.class, EntityDataSerializers.STRING);
    /** Trilha do chefe ("faixa;faixa|alcance|final"), silêncio do Iai e o fim ajoelhado, para o cliente. */
    private static final EntityDataAccessor<String> DATA_MUSIC =
            SynchedEntityData.defineId(GeoRpgMob.class, EntityDataSerializers.STRING);
    private static final EntityDataAccessor<Boolean> DATA_SILENCE =
            SynchedEntityData.defineId(GeoRpgMob.class, EntityDataSerializers.BOOLEAN);
    private static final EntityDataAccessor<Boolean> DATA_DEFEATED =
            SynchedEntityData.defineId(GeoRpgMob.class, EntityDataSerializers.BOOLEAN);
    /**
     * Velocidade da ação em curso (R3): 1 normal; a armação do golpe pode acelerar pela curva da fase ("windup_rate") e
     * a trava no meio do gesto congela (0). O servidor anda a linha do tempo do golpe no mesmo passo.
     */
    private static final EntityDataAccessor<Float> DATA_ACTION_RATE =
            SynchedEntityData.defineId(GeoRpgMob.class, EntityDataSerializers.FLOAT);
    /**
     * O Eco da fase 2 (R4): para onde a sombra presa nele mira, em graus em relação à frente do corpo (positivo à
     * direita dele); 0 fora do Eco. O cliente gira os ossos da sombra para lá.
     */
    private static final EntityDataAccessor<Float> DATA_ECHO_YAW =
            SynchedEntityData.defineId(GeoRpgMob.class, EntityDataSerializers.FLOAT);
    private static final int PHASE_NONE = 0;
    /** Fases do kit de chefe (várias): 100 + 2 × fase (1, 2, 3...) + 1 se está entrando nela. */
    private static final int PHASE_MULTI = 100;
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
    private static final String ANIM_IDLE = "idle";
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
    /** Folga (graus) além da borda de 45° antes de trocar a direção da marcha (frente, lado, trás). */
    private static final double GAIT_DIR_SLACK = 15.0;
    /** Abaixo disto (blocos/tick) a direção da marcha não é reavaliada (parado, o ruído vira direção). */
    private static final double GAIT_DIR_MIN_SPEED = 0.01;
    /** Root motion: folga (blocos) entre as caixas dele e do alvo onde o avanço da animação para. */
    private static final double ROOT_STOP_GAP = 0.15;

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

    // --- Enterrar-se ("burrow" do JSON, ver MobBurrow; só no servidor; null = o dormente volta ao poleiro) ---
    private static final int CALM_TICKS = 100;
    private MobBurrow burrow;
    private float fullHeight = 1.95F;
    /** Ticks enterrado, e com quantos ele sai sozinho. */
    private int buriedTicks;
    private int surfaceAt;
    /** Saindo sozinho da areia, sem golpe: ticks que faltam. */
    private int surfaceTicksLeft;
    /** Com quantos ticks sem alvo ele se enterra de novo. */
    private int reburyAt;
    /** Desistiu de quem o puxou longe demais: por tantos ticks não pega alvo. */
    private int calmTicks;

    // --- Fechar-se na carapaça ("guard" do JSON, ver MobGuard; só no servidor; null = não se defende) ---
    private MobGuard shellGuard;
    private int shellTicks;
    private long shellReadyAt;
    /** Levou os golpes que fazem fechar, mas estava no meio de um ataque. */
    private boolean shellPending;
    private LivingEntity shellAttacker;
    private final java.util.ArrayDeque<Long> shellHits = new java.util.ArrayDeque<>();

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
    /** Os últimos golpes, do mais novo para o mais velho: a memória do sorteio ("boss.ai.memory"). */
    private final java.util.ArrayDeque<Integer> recentAttacks = new java.util.ArrayDeque<>();
    private static final int RECENT_ATTACKS = 8;
    private LivingEntity attackTarget;
    /** O ataque em curso já feriu alguém? (golpes "once") */
    private boolean attackConnected;
    /** Ticks desde o início do ataque; -1 quando não está atacando. */
    private int attackTicks = -1;
    private int cooldownTicks;
    /** Golpe que vem em seguida ("follow_up" do último), ou -1. */
    private int pendingFollowUp = -1;
    /** A emenda do mob de chão ("next"): até quando ela vale e quando a recarga normal acabaria. */
    private long linkUntil = -1;
    private long linkRestAt;
    /** Movimento do alvo medido pela posição (o servidor não tem a velocidade real de um jogador). */
    private LivingEntity trackedTarget;
    private Vec3 lastTargetPos;
    private Vec3 targetVelocity = Vec3.ZERO;
    /** Quanto falta da animação de ação; quando chega a zero, o cliente volta para idle/walk. */
    private int actionTicksLeft;
    private int actionCounter;
    /** Fração de tick acumulada da ação (anda {@link #actionRate} por tick do servidor). */
    private double actionCarry;
    /** Velocidade da ação em curso, no servidor (ver {@link #DATA_ACTION_RATE}). */
    private float actionRate = 1F;
    /** Relógio fracionário do golpe: a linha do tempo anda {@link #actionRate} por tick. */
    private double attackClock;
    // R3: trava no meio do gesto, finta, mira adiantada e golpe varrido
    private int hitchAt = -1;
    private int hitchTicks;
    private int hitchLeft;
    private int feintAt = -1;
    private int feintInto = -1;
    /** Antecipação da mira pedida para o próximo golpe (punição) e a do golpe em curso. */
    private float nextLead;
    private float attackLead;
    private boolean lastAttackConnected;
    private String lastEndedAnim = "";
    private int attacksEnded;
    /** Impactos com janela em curso: quem já levou e o melhor desfecho contra o alvo (telemetria). */
    private final Map<MobAttack.Hit, Sweep> sweeps = new java.util.IdentityHashMap<>();
    /** Para onde a mira apontou por último (depuração). */
    private Vec3 debugAim;
    /** Parado no ar (encostado na parede antes do salto do pilar): ticks que faltam. */
    private int holdAirTicks;
    // R4: o Eco com mira própria (índice do impacto da sombra -> ponto travado) e a sombra parceira
    private final Map<Integer, Vec3> echoAims = new HashMap<>();
    /** Atordoada (lacaio com "stagger"): ticks que faltam; e quando pode ser atordoada de novo. */
    private int stunTicks;
    /** Lacaio saindo ("vanish_anim"): ticks que faltam para sumir. */
    private int vanishLeft;
    private long stunReadyAt;
    /** Lentidão (0..slow_max) e quantos ticks faltam para ela sumir. */
    private float slow;
    private int slowLeft;
    /** O dono: a emenda pedida pela garra da sombra (nomes de golpe) e até quando vale. */
    private List<String> partnerChain = List.of();
    private long partnerChainUntil;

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
    /** Kit de chefe (model.boss); null = mob comum. Só no servidor. */
    private BossKit boss;
    /** Fases do kit de chefe; vazio = usa "phases" (uma só). */
    private List<BossKit.Phase> bossPhases = List.of();
    /** Quantas trocas de fase já aconteceram (0 = primeira fase). */
    private int phaseStage;
    /** A fase em que está entrando, durante a troca. */
    private MobPhases transitionPhase;
    private final BossMoveRunner bossRunner = new BossMoveRunner(this);
    /** model.root_motion, por animação: linhas [tick, frente, direita] (servidor). */
    private Map<String, float[][]> rootMotion = Map.of();
    /** Root motion da ação em curso (null = nenhum), o tick dela e o quanto já andou. */
    private float[][] rootRows;
    /** A sombra solta desta troca de fase já nasceu (shade_spawn). */
    private boolean shadeSpawnedInTransition;
    /** O modelo tem marchas de lado (servidor). */
    private boolean sideGaits;
    private int rootTick;
    private double rootPrevForward;
    private double rootPrevRight;
    private double rootClock;
    private final BossHazards hazards = new BossHazards(this);
    // salto em arco (kit de chefe): de onde, para onde, quantos ticks, altura acima do mais alto dos dois
    private Vec3 arcFrom;
    private Vec3 arcTo;
    private int arcTicks;
    private int arcTotal;
    private double arcHeight;
    // guarda (kit de chefe)
    private int guardTicks;
    private int guardBrokenTicks;
    private long guardReadyAt;
    private int riposteIn = -1;
    private LivingEntity riposteTarget;
    private final BossLines lines = new BossLines(this);
    /** Telemetria da luta (R0 da reforma do Campeão Caído): só chefes e os lacaios deles gravam. */
    private final BossTelemetry telemetry = new BossTelemetry(this);
    /** O que a IA está fazendo agora, para o modo de depuração ("rodeando", "fechando para X"...). Servidor. */
    private String aiState = "";
    private boolean firstParryDone;
    private boolean firstBigHitDone;
    private boolean firstIaiDone;
    private int defeatAnimTicks;
    /** Quem estava na luta quando ele caiu: o fim (a fita, a mão que vai buscá-la) é encenado de frente para ele. */
    private UUID defeatWitness;
    // invocações e lacaios
    private UUID shadeUuid;
    private UUID ownerUuid;
    private final List<UUID> summoned = new ArrayList<>();
    private BossKit.Summon pendingSummon;
    private int summonIn = -1;
    /** Os soldados desta fase já se levantaram uma vez ("every_ticks": as próximas são menores e sem fala). */
    private boolean summonedOnce;
    private int minionTicks;
    private int minionAttacksDone;
    private final Map<UUID, Long> hitEffectAt = new HashMap<>();
    /** Ticks do mundo em que o duelista apanhou (para o salto para trás). */
    private final java.util.ArrayDeque<Long> recentHurts = new java.util.ArrayDeque<>();
    private long backstepReadyAt;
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
    /** Velocidade horizontal medida no cliente, suavizada, como vetor (blocos/tick): a direção da marcha. */
    private double clientVelX;
    private double clientVelZ;
    private String gaitDir = "forward";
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
        builder.define(DATA_TRANSLUCENT, "");
        builder.define(DATA_IDLE, ANIM_IDLE);
        builder.define(DATA_MUSIC, "");
        builder.define(DATA_BAR, "");
        builder.define(DATA_SILENCE, false);
        builder.define(DATA_DEFEATED, false);
        builder.define(DATA_ACTION_RATE, 1F);
        builder.define(DATA_ECHO_YAW, 0F);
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
            Map<String, float[][]> roots = new HashMap<>();
            model.rootMotion().forEach((anim, rows) -> {
                float[][] out = new float[rows.size()][];
                for (int i = 0; i < rows.size(); i++) {
                    List<Float> r = rows.get(i);
                    out[i] = new float[] {r.get(0), r.get(1), r.get(2)};
                }
                java.util.Arrays.sort(out, (a, b) -> Float.compare(a[0], b[0]));
                if (out.length > 0) {
                    roots.put(anim, out);
                }
            });
            rootMotion = Map.copyOf(roots);
            sideGaits = model.gaits().stream().anyMatch(g -> g.dir().equals("left") || g.dir().equals("right"));
            attackReadyAt = new long[attacks.size()];
            baseTexture = getTexture();
            model.phases().ifPresent(config -> {
                phases = config;
                entityData.set(DATA_PHASE, PHASE_FIRST);
            });
            model.boss().ifPresent(kit -> {
                boss = kit;
                lines.setLines(kit.lines());
                kit.music().ifPresent(m -> entityData.set(DATA_MUSIC, m.encode()));
                kit.bar().ifPresent(b -> entityData.set(DATA_BAR, b.encode(kit.phases())));
                if (kit.duel().isPresent() && flight == null) {
                    this.moveControl = new com.oldstories.entity.control.DuelMoveControl(this);
                    // sobe o degrau andando, sem pulo (o vanilla é 0,6)
                    AttributeInstance step = getAttribute(Attributes.STEP_HEIGHT);
                    if (step != null) {
                        step.setBaseValue(kit.duel().get().stepHeight());
                    }
                }
                kit.translucent().ifPresent(t -> entityData.set(DATA_TRANSLUCENT, t.encode()));
                if (!kit.phases().isEmpty()) {
                    bossPhases = kit.phases();
                    phases = null;
                    entityData.set(DATA_PHASE, PHASE_MULTI + 2);
                }
            });
            fullHeight = model.height();
            model.dormant().ifPresent(config -> {
                dormant = config;
                burrow = definition.burrow().orElse(null);
                boolean asleep = burrow == null || getRandom().nextFloat() < burrow.startBuriedChance();
                entityData.set(DATA_DORMANT, asleep);
                entityData.set(DATA_STONE, asleep ? 1F : 0F);
                if (burrow != null) {
                    setBuriedHeight(asleep);
                    surfaceAt = MobBurrow.roll(burrow.surfaceAfterTicks(), getRandom());
                    reburyAt = MobBurrow.roll(burrow.reburyAfterTicks(), getRandom());
                }
            });
            shellGuard = definition.guard().orElse(null);
            refreshDimensions();
        });
        definition.temperament().ifPresent(config -> {
            temperament = config;
            goalSelector.addGoal(2, new NeutralWarnGoal(this, config));
        });
    }

    // --- Temperamento neutro (ver Temperament) ---

    /** Neutro que ainda não "entrou" na luta, uivando, ou fechado na carapaça: fica parado e não começa golpe. */
    public boolean isHoldingStill() {
        return shellTicks > 0 || temperament != null && (!engaged || howlTicks > 0);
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
        // Quem o feriu ele persegue além disso ("chase_range"): senão morreria de longe, voltando para casa.
        if (target != null && (!target.isAlive() || distanceToSqr(target) > giveUp * giveUp && !keepsChasing(target)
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
        return super.isImmobile() || entityData.get(DATA_DORMANT) || extinguishTicks > 0 || isDefeated() || vanishLeft > 0;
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
            // Quem foi invocado não é estátua: olha para onde o dono o pôs (a sombra, para onde o corpo dele olhava).
            perchYaw = burrow != null || ownerUuid != null ? getYRot() : Math.round(getYRot() / 90F) * 90F;
            facePerch();
            if (isBuried() && !canBurrowHere()) {
                finishWake();                // nasceu fora da areia: já nasce andando
            }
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
            } else if (surfaceTicksLeft > 0) {
                tickSurfacing();
            } else if (wakeTicksLeft > 0) {
                int elapsed = dormant.wakeTicks() - wakeTicksLeft;
                if (burrow != null) {
                    burrowWakeStep(elapsed);
                }
                if (elapsed > 0 && level() instanceof ServerLevel server) {
                    Burst.emitAt(dormant.wakeParticles(), elapsed, server, this, null);
                }
                if (boss != null && boss.minion().isPresent() && level() instanceof ServerLevel server) {
                    playCues(server, boss.minion().get().wakeFx(), elapsed + 1);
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
                digStep(dormant.restAnimTicks() - actionTicksLeft);
                if (actionTicksLeft > 0 && --actionTicksLeft == 0) {
                    clearAction();
                    resting = false;
                    setStone(1F);
                    if (burrow != null) {
                        setBuriedHeight(true);
                        setHealth(getMaxHealth());
                    }
                }
            } else if (burrow != null && burrow.surfaces() && ++buriedTicks >= surfaceAt
                    && level().getNearestPlayer(this, dormant.wakeRange() * 2) == null) {
                surfaceTicksLeft = burrow.surfaceAnimTicks();
                playAction(burrow.surfaceAnim(), surfaceTicksLeft);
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
        lines.event("wake");
        entityData.set(DATA_DORMANT, false);
        setStone(0F);
        if (burrow != null) {
            setBuriedHeight(false);
            resting = false;
            surfaceTicksLeft = 0;
            buriedTicks = 0;
            reburyAt = MobBurrow.roll(burrow.reburyAfterTicks(), getRandom());
        }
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
        if (burrow != null) {
            tickAwakeBurrower();
            return;
        }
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
            if (pulledBeyond(leash, target)) {
                giveUp();
            }
            return;
        }
        if (dormant.restTicks() > 0 && ++idleTicks >= dormant.restTicks()) {
            giveUp();
        }
    }

    /**
     * Foi puxado para fora da guia? Só quando o alvo também está fora: o rasante, a órbita ou o salto dele mesmo passam
     * do limite no meio da luta, e desistir ali curava o mob inteiro com o jogador do lado.
     */
    private boolean pulledBeyond(double leash, LivingEntity target) {
        return distanceToSqr(perchPos) > leash * leash && target.distanceToSqr(perchPos) > leash * leash;
    }

    /** Larga o alvo e o agro e começa a voltar ao poleiro (sem alvo novo até chegar; ver {@link #canAttack}). */
    private void giveUp() {
        com.oldstories.lab.LabTap.note(this, "desistiu");
        clearAlert();
        standDownFamily();
        returningToPerch = true;
        returnToPerchTicks = 0;
        idleTicks = 0;
        setTarget(null);
        clearThreat();
        getNavigation().stop();
    }

    // --- Enterrar-se (ver MobBurrow) ---

    /** A hitbox de enterrado é só o que aparece na areia. */
    private void setBuriedHeight(boolean buried) {
        entityData.set(DATA_HEIGHT, buried ? burrow.buriedHeight() : fullHeight);
    }

    private BlockState groundState() {
        return level().getBlockState(BlockPos.containing(getX(), getY() - 0.2, getZ()));
    }

    private boolean canBurrowHere() {
        return burrow.accepts(groundState());
    }

    /** O bloco de baixo quebrando (partículas e som), como a tartaruga do vanilla ao botar ovo. */
    private void digStep(int elapsed) {
        if (burrow == null || burrow.digParticlesEvery() <= 0 || elapsed % burrow.digParticlesEvery() != 0) {
            return;
        }
        BlockState ground = groundState();
        if (!ground.isAir()) {
            level().levelEvent(2001, blockPosition(), Block.getId(ground));
        }
    }

    /** Um tick do despertar que é um golpe: vira para quem o acordou, cava e acerta em volta. */
    private void burrowWakeStep(int elapsed) {
        int first = burrow.firstWakeHit(dormant.wakeTicks());
        Player cause = wakeTarget == null ? null : level().getPlayerByUUID(wakeTarget);
        if (cause != null && elapsed < first - 2) {
            turnTowards(cause, 20F);
        }
        if (elapsed < first) {
            digStep(elapsed);
        }
        for (MobAttack.Hit hit : burrow.wakeHits()) {
            if (hit.tick() == elapsed) {
                setBuriedHeight(false);
                strikeAround(hit);
            }
        }
    }

    /** Acerta todo jogador no raio (a caixa de ataque mais "reach"), sem arco: o golpe sai do chão para todos os lados. */
    private void strikeAround(MobAttack.Hit hit) {
        double vertical = Math.max(hit.reachUp(), MIN_REACH_UP);
        AABB area = getAttackBoundingBox().inflate(hit.reach(), vertical, hit.reach());
        double radius = area.getXsize() * 0.5;
        boolean connected = false;
        for (Player victim : level().getEntitiesOfClass(Player.class, area,
                player -> !player.isCreative() && !player.isSpectator())) {
            double dx = victim.getX() - getX();
            double dz = victim.getZ() - getZ();
            double edge = radius + victim.getBbWidth() * 0.5;
            if (dx * dx + dz * dz > edge * edge) {
                continue;
            }
            float damage = (float) getAttributeValue(Attributes.ATTACK_DAMAGE) * hit.damage();
            if (hurtVictim(victim, damageSources().mobAttack(this), damage)) {
                connected = true;
                setLastHurtMob(victim);
                applyPush(victim, hit);
            }
        }
        if (connected) {
            hit.sound().ifPresent(sound -> sound.play(level(), this));
            if (level() instanceof ServerLevel server) {
                for (Burst burst : hit.particles()) {
                    burst.emit(server, this, null);
                }
            }
        }
    }

    /** Saindo sozinho, sem golpe. Quem apanha no meio termina de sair e revida. */
    private void tickSurfacing() {
        digStep(burrow.surfaceAnimTicks() - surfaceTicksLeft);
        if (--surfaceTicksLeft == 0) {
            finishWake();
        }
    }

    /**
     * Acordado: passeia até dar o prazo e se enterra onde estiver, se o chão servir. Em luta, a coleira conta de onde
     * ele estava quando pegou o alvo; puxado além dela, larga e fica um tempo sem pegar ninguém.
     */
    private void tickAwakeBurrower() {
        if (calmTicks > 0) {
            calmTicks--;
        }
        if (isAttacking() || shellTicks > 0 || isReturningHome()) {
            idleTicks = 0;
            return;
        }
        LivingEntity target = getTarget();
        if (target != null && target.isAlive()) {
            idleTicks = 0;
            if (pulledBeyond(dormant.leashRange(), target)) {
                calmTicks = CALM_TICKS;
                perchPos = position();
                setTarget(null);
                clearThreat();
                getNavigation().stop();
            }
            return;
        }
        perchPos = position();
        if (++idleTicks >= reburyAt && idleTicks % WAKE_CHECK_TICKS == 0 && onGround() && actionTicksLeft <= 0
                && canBurrowHere() && watchedPlayer(position()) == null) {
            buryHere();
        }
    }

    /** Enterra-se onde está: vira dormente já, tocando "rest_anim"; a hitbox encolhe quando ela termina. */
    private void buryHere() {
        getNavigation().stop();
        setDeltaMovement(Vec3.ZERO);
        stopMoveInputs();
        perchPos = position();
        perchYaw = getYRot();
        facePerch();
        entityData.set(DATA_DORMANT, true);
        resting = true;
        idleTicks = 0;
        buriedTicks = 0;
        surfaceAt = MobBurrow.roll(burrow.surfaceAfterTicks(), getRandom());
        playAction(dormant.restAnim(), dormant.restAnimTicks());
    }

    private boolean isBuried() {
        return burrow != null && entityData.get(DATA_DORMANT);
    }

    /** Enterrado, ninguém o empurra do lugar. */
    @Override
    public boolean isPushable() {
        return !isBuried() && super.isPushable();
    }

    // --- Fechar-se na carapaça (ver MobGuard) ---

    /** Vira para quem bateu nos últimos ticks fechado. */
    private static final int SHELL_AIM_TICKS = 12;

    /** Golpe que só sai ao abrir a carapaça: fica fora do sorteio e do alcance. */
    private boolean isShellOnly(int index) {
        return shellGuard != null && shellGuard.followUp().isPresent()
                && shellGuard.followUp().get().equals(attacks.get(index).anim());
    }

    private boolean canCloseShell() {
        return isAlive() && shellTicks <= 0 && !isAttacking() && !isTransitioning() && stunTicks <= 0
                && level().getGameTime() >= shellReadyAt;
    }

    private void closeShell(LivingEntity attacker) {
        shellPending = false;
        shellHits.clear();
        shellAttacker = attacker;
        shellTicks = shellGuard.ticks();
        shellReadyAt = level().getGameTime() + shellGuard.cooldownTicks();
        getNavigation().stop();
        playAction(shellGuard.anim(), shellTicks);
        shellGuard.enterSound().ifPresent(sound -> sound.play(level(), this));
    }

    /** O golpe chegou: quanto dele passa. Fechado, passa uma fração; de longe, faz fechar na hora. */
    private float shellAbsorb(LivingEntity attacker, float amount) {
        if (shellTicks > 0) {
            shellAttacker = attacker;
            shellGuard.hitSound().ifPresent(sound -> sound.play(level(), this));
            shellGuard.hitAnim().ifPresent(anim -> playAction(anim, shellTicks));
            return amount * shellGuard.damageTaken();
        }
        if (isFarAttacker(attacker) && canCloseShell()) {
            closeShell(attacker);
            return amount * shellGuard.triggerDamageTaken();
        }
        return amount;
    }

    private boolean isFarAttacker(LivingEntity attacker) {
        float far = shellGuard.rangedMinDistance();
        return far > 0 && distanceToSqr(attacker) >= far * far;
    }

    /** Conta o golpe de perto que entrou; com "melee_hits" deles na janela, fecha (ou espera o golpe dele acabar). */
    private void countShellHit(LivingEntity attacker) {
        if (shellTicks > 0 || shellGuard.meleeHits() <= 0 || isFarAttacker(attacker) || isRecovering()) {
            return;
        }
        long now = level().getGameTime();
        shellHits.addLast(now);
        while (!shellHits.isEmpty() && now - shellHits.peekFirst() > shellGuard.meleeWindowTicks()) {
            shellHits.removeFirst();
        }
        if (shellHits.size() >= shellGuard.meleeHits()) {
            shellAttacker = attacker;
            shellPending = true;
        }
    }

    /** Depois do último impacto do golpe em curso: a janela do jogador. */
    private boolean isRecovering() {
        if (!isAttacking()) {
            return false;
        }
        for (MobAttack.Hit hit : attack.hits()) {
            if (attackTicks <= hit.tick() + hit.window()) {
                return false;
            }
        }
        return true;
    }

    private void tickShell() {
        if (shellGuard == null) {
            return;
        }
        if (shellTicks > 0) {
            getNavigation().stop();
            if (shellTicks <= SHELL_AIM_TICKS && shellAttacker != null) {
                turnTowards(shellAttacker, 18F);
            }
            if (--shellTicks == 0) {
                openShell();
            }
        } else if (shellPending) {
            if (level().getGameTime() < shellReadyAt) {
                shellPending = false;                // ainda na recarga: aqueles golpes passam
                shellHits.clear();
            } else if (canCloseShell()) {
                closeShell(shellAttacker);
            }
        }
    }

    /** Abre respondendo: o "follow_up" contra o último que bateu, se ele ainda está por perto. */
    private void openShell() {
        LivingEntity foe = shellAttacker;
        shellAttacker = null;
        int index = shellGuard.followUp().map(this::attackIndex).orElse(-1);
        double range = getAttributeValue(Attributes.FOLLOW_RANGE) * 2;
        boolean answer = index >= 0 && foe != null && foe.isAlive() && foe.level() == level()
                && distanceToSqr(foe) <= range * range && canAttack(foe) && forceAttack(foe, index);
        if (!answer) {
            clearAction();
        }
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
        return !returningToPerch && calmTicks <= 0 && super.canAttack(target);
    }

    /** Com poleiro, a volta é a do poleiro (com regeneração), não a coleira da zona. Quem se enterra não tem poleiro. */
    @Override
    protected boolean usesZoneLeash() {
        return dormant == null || burrow != null;
    }

    public boolean isReturningToPerch() {
        return returningToPerch;
    }

    /** Estátua e enterrado continuam dormindo; quem está virando pedra já não ouve. */
    @Override
    protected boolean canHearTaunt(Player player) {
        return !isDormant() && extinguishTicks <= 0 && !isDefeated() && super.canHearTaunt(player);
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
        return flightControlled || isTransitioning() || isStunned() || (isAttacking() && !isTrackingWindup());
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
        if (level() instanceof ServerLevel server) {
            dismissMinions(server);
            lines.clearShown();
            if (boss != null && ownerUuid == null) {
                telemetry.report(server, "morreu", true);
            }
        }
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

    /** Quem nada não se afoga ({@code canBreatheUnderwater} é final; o NeoForge pergunta por aqui). */
    @Override
    public boolean canDrownInFluidType(net.neoforged.neoforge.fluids.FluidType type) {
        return swim == null && super.canDrownInFluidType(type);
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
                BossKit.Partner partner = definition.model().flatMap(MobDefinition.Model::boss)
                        .flatMap(BossKit::partner).orElse(null);
                if (partner != null) {
                    // a sombra solta como parceira do dono (R4): papéis, duplas, regra de justiça
                    return new com.oldstories.entity.goal.ShadeCombatGoal(this, air.combat(), partner);
                }
                if (air.combat().ranged().isPresent()) {
                    return new GazerCombatGoal(this, air.combat(), air.combat().ranged().get());
                }
                return new FlyerCombatGoal(this, air.combat());
            }
            BossKit.Duel duel = definition.model().flatMap(MobDefinition.Model::boss).flatMap(BossKit::duel)
                    .orElse(null);
            if (duel != null) {
                return new DuelistCombatGoal(this, chaseSpeed(), duel);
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
        actionCarry = 0;
        entityData.set(DATA_ACTION, actionCounter + "|" + anim);
        rootRows = rootMotion.get(anim);
        rootTick = 0;
        rootClock = 0;
        rootPrevForward = 0;
        rootPrevRight = 0;
    }

    private void clearAction() {
        actionTicksLeft = 0;
        rootRows = null;
        if (!entityData.get(DATA_ACTION).isEmpty()) {
            entityData.set(DATA_ACTION, "");
        }
    }

    // --- Root motion: a animação leva o corpo (model.root_motion) ---

    /** A animação desta ação anda com o corpo (tem "root_motion" no modelo). */
    public boolean hasRootMotion(String anim) {
        return rootMotion.containsKey(anim);
    }

    /** O modelo tem marchas de lado ("gaits" com dir left/right): o rodeio anda por caminho e a marcha vem da velocidade. */
    public boolean hasSideGaits() {
        return sideGaits;
    }

    /**
     * Um tick do root motion da ação em curso: a diferença do quanto a animação andou desde o tick anterior,
     * girada pela direção em que ele olha agora, aplicada com colisão ({@code move}: sobe degrau, para na parede).
     * O avanço em direção ao alvo para quando as caixas encostam (com {@link #ROOT_STOP_GAP} de folga): o golpe
     * fecha a distância sem atravessar o jogador. O tick conta como os "hits" do golpe (o mesmo do JSON).
     */
    private void tickRootMotion() {
        if (rootRows == null || !isAlive() || flight != null) {
            return;
        }
        // anda no passo da ação: na armação acelerada, dois ticks da animação num do servidor; na trava, nenhum
        rootClock += actionRate;
        while (rootRows != null && rootTick < rootClock) {
            rootMotionStep();
        }
    }

    private void rootMotionStep() {
        double[] now = rootAt(rootRows, rootTick);
        double forward = (now[0] - rootPrevForward) * getScale();
        double right = (now[1] - rootPrevRight) * getScale();
        rootPrevForward = now[0];
        rootPrevRight = now[1];
        rootTick++;
        if (rootTick > rootRows[rootRows.length - 1][0]) {
            rootRows = null;
        }
        if (Math.abs(forward) + Math.abs(right) < 1.0E-5) {
            return;
        }
        float yaw = getYRot() * Mth.DEG_TO_RAD;
        double fx = -Mth.sin(yaw);
        double fz = Mth.cos(yaw);
        // a direita de quem olha para (fx, fz): girar 90° no sentido horário visto de cima
        Vec3 step = new Vec3(fx * forward - fz * right, 0, fz * forward + fx * right);
        LivingEntity target = attackTarget != null ? attackTarget : getTarget();
        if (target != null) {
            Vec3 to = target.position().subtract(position()).multiply(1, 0, 1);
            double dist = to.length();
            if (dist > 1.0E-4) {
                Vec3 toward = to.scale(1.0 / dist);
                double along = step.dot(toward);
                double room = Math.max(0, dist - (getBbWidth() + target.getBbWidth()) * 0.5 - ROOT_STOP_GAP);
                if (along > room) {
                    step = step.subtract(toward.scale(along - room));
                }
            }
        }
        move(MoverType.SELF, step);
    }

    /** O deslocamento cumulativo (frente, direita) da animação no tick dado, interpolado entre as linhas. */
    private static double[] rootAt(float[][] rows, int tick) {
        if (tick <= rows[0][0]) {
            return new double[] {rows[0][1], rows[0][2]};
        }
        for (int i = 1; i < rows.length; i++) {
            if (tick <= rows[i][0]) {
                float[] a = rows[i - 1];
                float[] b = rows[i];
                double u = (tick - a[0]) / Math.max(1.0E-6, b[0] - a[0]);
                return new double[] {a[1] + (b[1] - a[1]) * u, a[2] + (b[2] - a[2]) * u};
            }
        }
        float[] last = rows[rows.length - 1];
        return new double[] {last[1], last[2]};
    }

    // --- Ataque sincronizado com a animação ---

    public boolean isAttacking() {
        return attackTicks >= 0;
    }

    public boolean canStartAttack() {
        return !attacks.isEmpty() && !isAttacking() && !isSilenced() && cooldownTicks <= 0 && !isReturningHome() && !returningToPerch
                && !isTransitioning() && !isHoldingStill() && guardTicks <= 0 && guardBrokenTicks <= 0 && !isArcing()
                && !isDefeated() && !isStunned() && !partnerAttacking() && shellTicks <= 0 && !shellPending;
    }

    /**
     * O golpe pesado do jogador interrompe o preparo de mob pequeno (docs/COMBATE_CORPO_A_CORPO.md 10): o golpe que
     * ainda não bateu é largado e a animação de dor toca. Devolve se interrompeu.
     */
    public boolean interruptWindup() {
        if (!isWindingUp() || isDefeated() || isTransitioning() || isUninterruptible()) {
            return false;
        }
        endAttack(false);
        playAction(ANIM_HURT, hurtTicks);
        if (isTracked()) {
            telemetry().note("preparo interrompido pelo golpe pesado");
        }
        return true;
    }

    /** O golpe em curso não se corta (o Iai do Campeão). */
    public boolean isUninterruptible() {
        BossKit.Move move = isAttacking() ? bossRunner.current() : null;
        return move != null && move.iai().map(BossKit.Iai::uninterruptible).orElse(false);
    }

    /** Dá para o tirar do lugar: não está enterrado, em pedra, fechado na carapaça, trocando de fase nem caído. */
    public boolean canBeMoved() {
        return !isDormant() && getStoneFactor() <= 0F && !isTransitioning() && !isDefeated() && !isArcing()
                && !isUninterruptible() && (shellTicks <= 0 || !shellGuard.knockbackImmune());
    }

    /** Larga o golpe em curso e a animação dele (agarrado pelo Arremesso). */
    public void dropAttack() {
        if (isAttacking() && !isUninterruptible()) {
            endAttack(false);
        }
        clearAction();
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

    /** Colado no alvo é a menos disto (blocos entre as caixas), para a quina de {@link #stepIntoSight}. */
    private static final double CORNER_GAP = 2.0;
    @javax.annotation.Nullable private Vec3 cornerSpot;
    private int cornerUntil;

    /**
     * Colado no alvo com uma quina no meio: a navegação já chegou (ela para a 1 bloco) e, sem ver, golpe nenhum sai. Os
     * dois ficavam parados para sempre, e o jogador se curava ali. Dá a volta no alvo até um ponto de onde o veja.
     */
    public boolean stepIntoSight(LivingEntity target, double speed) {
        if (attackGap(target) > CORNER_GAP || getSensing().hasLineOfSight(target)) {
            cornerSpot = null;
            return false;
        }
        if (cornerSpot == null || tickCount >= cornerUntil) {
            cornerSpot = sightSpot(target);
            cornerUntil = tickCount + 20;
            if (cornerSpot != null) {
                var path = getNavigation().createPath(cornerSpot.x, cornerSpot.y, cornerSpot.z, 0);
                getNavigation().moveTo(path, speed);
            }
        }
        if (cornerSpot == null) {
            return false;
        }
        if (getNavigation().isDone()) {
            getMoveControl().setWantedPosition(cornerSpot.x, cornerSpot.y, cornerSpot.z, speed);
        }
        return true;
    }

    /** O ponto em volta do alvo mais perto daqui (pelo giro) onde o mob cabe, tem chão e vê o alvo. */
    @javax.annotation.Nullable
    private Vec3 sightSpot(LivingEntity target) {
        double base = Math.atan2(getZ() - target.getZ(), getX() - target.getX());
        double touch = (getBbWidth() + target.getBbWidth()) * 0.5;
        Vec3 eyes = target.getEyePosition();
        for (int step = 1; step <= 6; step++) {
            for (int side = -1; side <= 1; side += 2) {
                for (double out = 0.3; out < 1.5; out += 0.6) {
                    double angle = base + side * step * Math.PI / 6;
                    Vec3 spot = new Vec3(target.getX() + Math.cos(angle) * (touch + out), getY(),
                            target.getZ() + Math.sin(angle) * (touch + out));
                    BlockPos below = BlockPos.containing(spot.x, spot.y - 0.5, spot.z);
                    if (level().noCollision(this, getBoundingBox().move(spot.subtract(position())))
                            && !level().getBlockState(below).getCollisionShape(level(), below).isEmpty()
                            && level().clip(new net.minecraft.world.level.ClipContext(spot.add(0, getEyeHeight(), 0), eyes,
                                    net.minecraft.world.level.ClipContext.Block.COLLIDER,
                                    net.minecraft.world.level.ClipContext.Fluid.NONE, this)).getType()
                                    == net.minecraft.world.phys.HitResult.Type.MISS) {
                        return spot;
                    }
                }
            }
        }
        return null;
    }

    /** Tem algum ataque que alcança o alvo daqui? (O objetivo de IA usa isso para parar de andar.) */
    public boolean hasAttackInRange(LivingEntity target) {
        double gap = attackGap(target);
        for (int i = 0; i < attacks.size(); i++) {
            if (isAttackAvailable(i) && attacks.get(i).inRange(gap) && !isShellOnly(i)) {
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
        if (!bossPhases.isEmpty() && !bossPhaseAllows(attacks.get(index).anim())) {
            return false;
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
            if (isAttackAvailable(i) && attacks.get(i).inRange(gap) && !isReactionOnly(i) && !partnerConflict(i)) {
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
        return planAttack(i -> 1.0);
    }

    /**
     * O sorteio com o peso de cada golpe multiplicado por {@code mul} (a IA do duelista: leitura do jogador,
     * desnível); multiplicador 0 tira o golpe do sorteio. A emenda pendente e o primeiro golpe da fase vêm antes.
     */
    public int planAttack(java.util.function.IntToDoubleFunction mul) {
        if (pendingFollowUp >= 0) {
            return pendingFollowUp;
        }
        // o primeiro golpe da fase nova vem antes do sorteio
        if (openerIndex >= 0 && openerIndex < attacks.size() && isAttackAvailable(openerIndex)) {
            return openerIndex;
        }
        List<Integer> pool = new ArrayList<>();
        double[] weight = new double[attacks.size()];
        for (int i = 0; i < attacks.size(); i++) {
            if (isAttackAvailable(i) && !isReactionOnly(i)) {
                weight[i] = attacks.get(i).weight() * Math.max(0, mul.applyAsDouble(i));
                if (weight[i] > 0) {
                    pool.add(i);
                }
            }
        }
        if (pool.size() > 1) {
            pool.removeIf(i -> i == lastAttackIndex);
        }
        if (pool.isEmpty()) {
            return -1;
        }
        double total = 0;
        for (int i : pool) {
            total += weight[i];
        }
        double roll = getRandom().nextDouble() * total;
        for (int i : pool) {
            roll -= weight[i];
            if (roll <= 0) {
                return i;
            }
        }
        return pool.get(pool.size() - 1);
    }

    /** Quanto o golpe {@code index} vale no sorteio por ter saído há pouco (1 = não está na memória). */
    public double freshness(int index) {
        List<Float> memory = bossAi() == null ? List.of() : bossAi().memory();
        int ago = 0;
        for (int used : recentAttacks) {
            if (ago >= memory.size()) {
                break;
            }
            if (used == index) {
                return memory.get(ago);
            }
            ago++;
        }
        return 1;
    }

    /** O golpe {@code index} está liberado agora (fase e recarga própria)? Para a IA montar emendas e fintas. */
    public boolean attackAvailable(int index) {
        return index >= 0 && index < attacks.size() && isAttackAvailable(index);
    }

    public int attackCount() {
        return attacks.size();
    }

    /** O último golpe pediu uma emenda ("follow_up")? O voador pula o intervalo de circular. */
    public boolean hasFollowUp() {
        return pendingFollowUp >= 0;
    }

    /**
     * A emenda do mob de chão em aberto ("next" do último golpe), ou -1. Passada a janela dela, volta a recarga normal.
     */
    public int pendingLink() {
        if (linkUntil < 0 || pendingFollowUp < 0) {
            return -1;
        }
        long now = level().getGameTime();
        if (now > linkUntil) {
            linkUntil = -1;
            pendingFollowUp = -1;
            cooldownTicks = Math.max(cooldownTicks, (int) (linkRestAt - now));
            return -1;
        }
        return pendingFollowUp;
    }

    private void openLink(MobAttack ended) {
        for (MobAttack.Link link : ended.next()) {
            int index = attackIndex(link.anim());
            if (index < 0 || !link.fits(attackConnected) || !isAttackAvailable(index)
                    || getRandom().nextFloat() >= link.chance()) {
                continue;
            }
            long now = level().getGameTime();
            pendingFollowUp = index;
            linkRestAt = now + cooldownTicks;
            linkUntil = now + link.delayTicks() + link.windowTicks();
            cooldownTicks = link.delayTicks();
            return;
        }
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
                || !attacks.get(index).inRange(attackGap(target)) || partnerConflict(index)) {
            return false;
        }
        return beginAttack(target, index);
    }

    private boolean beginAttack(LivingEntity target, int index) {
        if (index == openerIndex) {
            openerIndex = -1;
        }
        lastAttackIndex = index;
        recentAttacks.addFirst(index);
        while (recentAttacks.size() > RECENT_ATTACKS) {
            recentAttacks.removeLast();
        }
        pendingFollowUp = -1;
        linkUntil = -1;
        attack = attacks.get(index);
        attackTarget = target;
        attackTicks = 0;
        attackClock = 0;
        attackConnected = false;
        attackLead = nextLead;
        nextLead = 0F;
        feintAt = -1;
        feintInto = -1;
        hitchAt = -1;
        hitchLeft = 0;
        sweeps.clear();
        if (index < attackReadyAt.length && attack.rechargeTicks() > 0) {
            attackReadyAt[index] = level().getGameTime() + attack.rechargeTicks();
        }
        rayRunner.begin(attack);
        if (isTracked()) {
            telemetry().started(telemetryPrefix() + attack.anim());
        }
        com.oldstories.lab.LabTap.attackStarted(this, telemetryPrefix() + attack.anim(), index, target);
        bossRunner.begin(boss == null ? null : boss.moves().get(attack.anim()));
        if (bossRunner.current() != null && bossRunner.current().iai().isPresent()) {
            com.oldstories.lab.LabTap.arenaBlow(this, telemetryPrefix() + attack.anim(),
                    bossRunner.current().iai().get().safeRadius(), attack.firstHitTick());
            lines.event(firstIaiDone ? "iai" : "iai_first");
            firstIaiDone = true;
        }
        entityData.set(DATA_ATTACKING, true);
        playAction(attack.anim(), attack.lengthTicks());
        attack.hold().ifPresent(h -> {
            if (getRandom().nextFloat() < h.chance()) {
                armHitch(h.tick(), h.minTicks() + getRandom().nextInt(h.maxTicks() - h.minTicks() + 1));
            }
        });
        attack.sound().ifPresent(sound -> sound.play(level(), this));
        if (attack.unblockable() && level() instanceof ServerLevel server) {
            // imbloqueável: o aviso fica vermelho (COMBATE_CORPO_A_CORPO C9)
            server.sendParticles(new net.minecraft.core.particles.DustParticleOptions(
                            new org.joml.Vector3f(0.95F, 0.08F, 0.05F), 1.6F),
                    getX(), getY() + getBbHeight() * 0.7, getZ(), 18, getBbWidth() * 0.6, getBbHeight() * 0.35,
                    getBbWidth() * 0.6, 0.0);
        }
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

    // --- R3: curva da fase, mira adiantada, finta, trava ---

    /** A linha da curva de dificuldade da fase atual ("boss.ai.phases"); a neutra sem IA. */
    public BossAi.Curve aiCurve() {
        if (boss == null || boss.ai().isEmpty()) {
            return BossAi.Curve.NEUTRAL;
        }
        return boss.ai().get().curve(Math.max(1, shownPhase()));
    }

    /** O bloco "boss.ai", ou null. */
    public BossAi bossAi() {
        return boss == null ? null : boss.ai().orElse(null);
    }

    /** Teto da previsão (ticks) e do quanto o ponto previsto se afasta do alvo (blocos). */
    private static final int AIM_MAX_TICKS = 30;
    private static final double AIM_MAX_SHIFT = 6.0;

    /** A antecipação da mira agora: a da curva da fase, ou a do golpe em curso se ele saiu como punição. */
    public float aimLead() {
        return Math.max(aiCurve().anticipation(), attackLead);
    }

    /**
     * Onde mirar no alvo para um impacto daqui a {@code ticksAhead} ticks: a posição prevista pelo passo dele
     * ({@link #predictPosition}) vezes a antecipação ({@link #aimLead}); 0 = onde ele está.
     */
    public Vec3 aimPoint(LivingEntity target, int ticksAhead) {
        float lead = aimLead();
        Vec3 at = target.position();
        if (lead > 0 && ticksAhead > 0) {
            int ticks = Math.min(AIM_MAX_TICKS, Math.round(ticksAhead * lead));
            Vec3 shift = predictPosition(target, ticks).subtract(at);
            if (shift.lengthSqr() > AIM_MAX_SHIFT * AIM_MAX_SHIFT) {
                shift = shift.normalize().scale(AIM_MAX_SHIFT);
            }
            at = at.add(shift);
        }
        debugAim = at;
        return at;
    }

    /** Para onde a mira apontou por último (depuração), ou null. */
    public Vec3 debugAim() {
        return isAttacking() ? debugAim : null;
    }

    /**
     * Na armação: gira o corpo para onde o alvo vai estar no primeiro impacto (a antecipação da fase), até
     * turn_speed graus por tick. Com antecipação 0 é o {@link #faceTarget} de sempre.
     */
    public void faceAim(LivingEntity target) {
        if (attack == null) {
            return;
        }
        Vec3 p = aimPoint(target, Math.max(0, attack.firstHitTick() - attackTicks));
        double dx = p.x - getX();
        double dz = p.z - getZ();
        if (dx * dx + dz * dz < 1.0E-4) {
            return;
        }
        float wanted = (float) (Mth.atan2(dz, dx) * Mth.RAD_TO_DEG) - 90F;
        setBodyFacing(Mth.approachDegrees(getYRot(), wanted, attack.turnSpeed()));
    }

    /** A antecipação da mira do próximo golpe que começar (a punição pede mais que a fase). */
    public void setNextLead(float lead) {
        nextLead = lead;
    }

    /** No golpe em curso: no tick {@code tick} (da armação) ele vira o golpe {@code into} (finta). */
    public void armFeint(int tick, int into) {
        if (isAttacking() && tick > attackTicks && into >= 0 && into < attacks.size()) {
            feintAt = tick;
            feintInto = into;
        }
    }

    /** No golpe em curso: no tick {@code tick} ele trava por {@code ticks} (a animação congela junto). */
    public void armHitch(int tick, int ticks) {
        // a trava atrasa os perigos dele: com a sombra parceira em golpe, empurraria o dele para cima do dela
        if (isAttacking() && tick > attackTicks && tick < attack.lengthTicks() && !partnerBusy()) {
            hitchAt = tick;
            hitchTicks = ticks;
        }
    }

    /** O último golpe que terminou acertou alguém? */
    public boolean lastAttackConnected() {
        return lastAttackConnected;
    }

    /** A "anim" do último golpe que terminou (não conta o fintado). */
    public String lastEndedAnim() {
        return lastEndedAnim;
    }

    /** Quantos golpes já terminaram: a IA percebe o fim de um golpe pela mudança. */
    public int attacksEnded() {
        return attacksEnded;
    }

    /** A recarga até o próximo golpe cai para no máximo {@code ticks} (a emenda). */
    public void shortenCooldown(int ticks) {
        cooldownTicks = Math.min(cooldownTicks, ticks);
    }

    /** Fica parado no ar por {@code ticks} (encostado na parede antes do salto do pilar); o arco do salto solta. */
    public void holdAir(int ticks) {
        holdAirTicks = ticks;
        setNoGravity(true);
        setDeltaMovement(Vec3.ZERO);
    }

    private void tickHoldAir() {
        if (holdAirTicks <= 0) {
            return;
        }
        if (isArcing()) {
            holdAirTicks = 0;                   // o salto levou o corpo (o arco cuida da gravidade)
            return;
        }
        setDeltaMovement(Vec3.ZERO);
        fallDistance = 0;
        getNavigation().stop();
        if (--holdAirTicks == 0) {
            setNoGravity(false);
        }
    }

    /**
     * A velocidade da ação neste tick: 0 na trava; na armação do golpe (até o primeiro impacto), a "windup_rate" da
     * fase (o Iai fica no tempo dele, que é música); 1 no resto. Vai para o cliente (a animação anda junto).
     */
    private void updateActionRate() {
        float rate = 1F;
        if (hitchLeft > 0) {
            hitchLeft--;
            rate = 0F;
        } else if (isAttacking() && attack != null && attackTicks < attack.firstHitTick()) {
            BossKit.Move m = bossRunner.current();
            if (m == null || m.iai().isEmpty()) {
                rate = aiCurve().windupRate();
            }
        }
        if (slow > 0F && isAttacking()) {
            rate *= 1F - slow * SLOW_GESTURE;          // a sombra lenta arma e golpeia mais devagar (R4, D2)
        }
        actionRate = rate;
        if (entityData.get(DATA_ACTION_RATE) != rate) {
            entityData.set(DATA_ACTION_RATE, rate);
        }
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
        if ((phases == null && bossPhases.isEmpty()) || !isAlive()) {
            return;
        }
        if (transitionTicks <= 0) {
            MobPhases next = nextPhase();
            if (next != null && !returningToPerch && getHealth() <= getMaxHealth() * next.healthFraction()) {
                startTransition(next);
            }
            return;
        }
        int elapsed = transitionPhase.transitionTicks() - transitionTicks;
        if (elapsed == transitionPhase.burstTick()) {
            burst(server);
        }
        // a sombra solta nasce no tick da animação de troca em que ela some do modelo dele (shade_spawn)
        BossKit.Phase entering = phaseStage < bossPhases.size() ? bossPhases.get(phaseStage) : null;
        if (entering != null) {
            playCues(server, entering.fx(), elapsed + 1);
        }
        if (entering != null && !shadeSpawnedInTransition && entering.shadeEntity().isPresent()
                && entering.shadeSpawn().isPresent() && elapsed + 1 >= entering.shadeSpawn().get().tick()) {
            spawnShade(server, entering.shadeEntity().get(), entering.shadeSpawn().get());
        }
        if (--transitionTicks == 0) {
            finishTransition();
        }
    }

    /**
     * Uma linha do tempo de efeitos V2 fora de golpe (troca de fase, fim ajoelhado, despertar e saída do lacaio). O
     * {@code tick} conta como os "hits": 1 no primeiro tick depois de a animação começar.
     */
    private void playCues(ServerLevel server, List<BossKit.FxCue> cues, int tick) {
        for (BossKit.FxCue cue : cues) {
            if (Math.max(1, cue.tick()) == tick) {
                bossRunner.playCue(server, cue, getTarget());
            }
        }
    }

    /**
     * A sombra se solta e vira um mob próprio, no ponto exato em que a animação de troca a deixa (direita, cima,
     * trás em relação a ele), olhando para onde ele olha: a mesma pose do último quadro dela no modelo dele.
     */
    private void spawnShade(ServerLevel server, String id, BossKit.ShadeSpawn spawn) {
        shadeSpawnedInTransition = true;
        float yawDeg = getYRot();
        float yaw = yawDeg * Mth.DEG_TO_RAD;
        double fx = -Mth.sin(yaw);
        double fz = Mth.cos(yaw);
        double s = getScale();
        Vec3 at = position().add((-fz * spawn.right() - fx * spawn.back()) * s, spawn.up() * s,
                (fx * spawn.right() - fz * spawn.back()) * s);
        GeoRpgMob shade = spawnMinion(server, id, at);
        if (shade != null) {
            shade.moveTo(at.x, at.y, at.z, yawDeg, 0F);
            shade.setYBodyRot(yawDeg);
            shade.setYHeadRot(yawDeg);
            shade.setDeltaMovement(Vec3.ZERO);
            shadeUuid = shade.getUUID();
        }
    }

    /** A próxima fase a entrar, ou null se já está na última. */
    private MobPhases nextPhase() {
        if (!bossPhases.isEmpty()) {
            return phaseStage < bossPhases.size() ? bossPhases.get(phaseStage).base() : null;
        }
        return phaseStage == 0 ? phases : null;
    }

    /** Os extras da fase em que o chefe está agora (null na primeira ou sem kit). */
    private BossKit.Phase currentBossPhase() {
        return phaseStage > 0 && phaseStage <= bossPhases.size() ? bossPhases.get(phaseStage - 1) : null;
    }

    /** Número da fase do chefe (1 na primeira): o "{phase}" dos ids de efeito V2 (R5). */
    public int bossPhaseNumber() {
        return phaseStage + 1;
    }

    /** Multiplicador de dano dos golpes na fase atual. */
    public float phaseDamageMul() {
        BossKit.Phase p = currentBossPhase();
        return p == null ? 1F : p.damageMul();
    }

    /**
     * Com várias fases: um golpe "locked" numa fase só vale depois dela; um "retired" numa fase já alcançada some,
     * a não ser que uma fase alcançada depois o traga de volta ("restore_attacks").
     */
    private boolean bossPhaseAllows(String anim) {
        for (int k = 0; k < bossPhases.size(); k++) {
            BossKit.Phase p = bossPhases.get(k);
            boolean reached = phaseStage > k;
            if (!reached && p.base().lockedAttacks().contains(anim)) {
                return false;
            }
            if (reached && p.base().retiredAttacks().contains(anim)) {
                boolean restored = false;
                for (int j = k + 1; j < phaseStage; j++) {
                    restored |= bossPhases.get(j).restoreAttacks().contains(anim);
                }
                if (!restored) {
                    return false;
                }
            }
        }
        return true;
    }

    private int phaseCode(boolean breaking) {
        if (bossPhases.isEmpty()) {
            return breaking ? PHASE_BREAKING : phaseStage == 0 ? PHASE_FIRST : PHASE_SECOND;
        }
        int shown = phaseStage + 1 + (breaking ? 1 : 0);
        return PHASE_MULTI + 2 * shown + (breaking ? 1 : 0);
    }

    private void startTransition(MobPhases next) {
        if (isAttacking()) {
            endAttack();
        }
        endGuard();
        guardBrokenTicks = 0;
        riposteIn = -1;
        rayRunner.clear();
        getNavigation().stop();
        transitionPhase = next;
        transitionTicks = next.transitionTicks();
        shadeSpawnedInTransition = false;
        if (!summoned.isEmpty() || pendingSummon != null) {
            pendingSummon = null;                            // os invocados são da fase que acabou: saem com ela
            summonIn = -1;
            if (level() instanceof ServerLevel server) {
                dismissMinions(server);
            }
        }
        entityData.set(DATA_PHASE, phaseCode(true));
        playAction(next.transitionAnim(), transitionTicks);
        lines.event("phase" + (phaseStage + 2));
        next.startSounds().forEach(sound -> sound.play(level(), this));
    }

    /** O estouro: o grito, a onda, o empurrão e a pele da fase nova. */
    private void burst(ServerLevel server) {
        MobPhases p = transitionPhase;
        p.burstSounds().forEach(sound -> sound.play(server, this));
        p.burstParticles().forEach(particles -> particles.emit(server, this, null));
        p.burstFx().ifPresent(fx -> {
            float yaw = getYRot() * Mth.DEG_TO_RAD;
            FxNet.play(server, fx, position(), new Vec3(-Mth.sin(yaw), 0, Mth.cos(yaw)));
        });
        p.texture().ifPresent(texture -> setTexture(texture.toString()));
        double radius = p.pushRadius();
        if (radius <= 0) {
            return;
        }
        for (Player player : server.getEntitiesOfClass(Player.class, getBoundingBox().inflate(radius),
                player -> !player.isCreative() && !player.isSpectator() && player.distanceTo(this) <= radius)) {
            player.knockback(p.pushStrength(), getX() - player.getX(), getZ() - player.getZ());
            player.setDeltaMovement(player.getDeltaMovement().add(0, 0.25, 0));
            player.hurtMarked = true;
        }
    }

    private void finishTransition() {
        MobPhases p = transitionPhase;
        phaseStage++;
        entityData.set(DATA_PHASE, phaseCode(false));
        if (boss != null) {
            telemetry.phase(phaseStage + 1);
        }
        BossKit.Phase extras = currentBossPhase();
        if (extras != null) {
            entityData.set(DATA_IDLE, extras.idleAnim().orElse(ANIM_IDLE));
            extras.summon().ifPresent(sm -> {
                summonedOnce = false;
                pendingSummon = sm;
                summonIn = sm.delayTicks();
            });
            if (extras.shadeEntity().isPresent() && extras.shadeSpawn().isEmpty() && level() instanceof ServerLevel server) {
                // a sombra se solta: vira um mob próprio, logo acima e atrás dele
                float yaw = getYRot() * Mth.DEG_TO_RAD;
                Vec3 at = position().add(Mth.sin(yaw) * 1.5, 1.0, -Mth.cos(yaw) * 1.5);
                GeoRpgMob shade = spawnMinion(server, extras.shadeEntity().get(), at);
                if (shade != null) {
                    shadeUuid = shade.getUUID();
                }
            }
        }
        cooldownTicks = OPENER_DELAY_TICKS;
        openerIndex = -1;
        p.opener().ifPresent(anim -> {
            for (int i = 0; i < attacks.size(); i++) {
                if (attacks.get(i).anim().equals(anim)) {
                    openerIndex = i;
                    break;
                }
            }
        });
    }

    private void resetPhase() {
        com.oldstories.lab.LabTap.note(this, "voltou ao começo");
        if (boss != null && ownerUuid == null && level() instanceof ServerLevel server) {
            telemetry.report(server, "desistiu e voltou ao começo", true);
        }
        transitionTicks = 0;
        hazards.clear();
        lines.reset();
        firstParryDone = false;
        firstBigHitDone = false;
        firstIaiDone = false;
        pendingSummon = null;
        summonIn = -1;
        if (level() instanceof ServerLevel server) {
            dismissMinions(server);
        }
        openerIndex = -1;
        attackReadyAt = new long[attacks.size()];
        if (phases != null || !bossPhases.isEmpty()) {
            phaseStage = 0;
            entityData.set(DATA_PHASE, phaseCode(false));
            entityData.set(DATA_IDLE, ANIM_IDLE);
            setTexture(baseTexture);
        }
    }

    // --- Kit de chefe ---

    /** Trilha ("faixa;faixa|alcance|final"; vazio = nenhuma), para o cliente. */
    public String getMusicSpec() {
        return entityData.get(DATA_MUSIC);
    }

    /** Barra do chefe ("fase;fase|marca;marca|alcance"; vazio = nenhuma), para o cliente. */
    public String getBarSpec() {
        return entityData.get(DATA_BAR);
    }

    /** A sombra solta deste chefe, se existe agora; null se não (ou ainda presa). Servidor. */
    public GeoRpgMob looseShade(ServerLevel server) {
        return shadeUuid != null && server.getEntity(shadeUuid) instanceof GeoRpgMob shade && !shade.isRemoved()
                ? shade : null;
    }

    /** Fase mostrada (1, 2, 3...) no kit de chefe; 0 sem fases. Cliente e servidor. */
    public int shownPhase() {
        int code = entityData.get(DATA_PHASE);
        if (code >= PHASE_MULTI) {
            return (code - PHASE_MULTI) / 2;
        }
        return code == PHASE_NONE ? 0 : code == PHASE_FIRST ? 1 : 2;
    }

    public boolean isSilenced() {
        return entityData.get(DATA_SILENCE);
    }

    public boolean isDefeated() {
        return entityData.get(DATA_DEFEATED);
    }

    /** Está dormindo no poleiro (antes da luta). */
    public boolean isDormantClient() {
        return entityData.get(DATA_DORMANT);
    }

    private void applyHitEffect(LivingEntity victim, BossKit.HitEffect fx) {
        long now = level().getGameTime();
        Long last = hitEffectAt.get(victim.getUUID());
        if (last != null && now - last < fx.repeatTicks()) {
            return;
        }
        net.minecraft.core.registries.BuiltInRegistries.MOB_EFFECT.getHolder(fx.effect()).ifPresent(effect -> {
            victim.addEffect(new net.minecraft.world.effect.MobEffectInstance(effect, fx.duration(), fx.amplifier()));
            hitEffectAt.put(victim.getUUID(), now);
        });
    }

    /** Dono ou lacaio alternado atacando agora: este espera a vez. */
    private boolean partnerAttacking() {
        if (!(level() instanceof ServerLevel server)) {
            return false;
        }
        if (partnerSpec(server) != null) {
            // R4: os dois golpeiam ao mesmo tempo e a regra de justiça (partnerConflict) separa os perigos; a sombra
            // só espera a troca de fase dele
            return ownerUuid != null && server.getEntity(ownerUuid) instanceof GeoRpgMob owner && owner.isTransitioning();
        }
        if (ownerUuid != null && boss != null && boss.minion().map(BossKit.Minion::alternate).orElse(false)
                && server.getEntity(ownerUuid) instanceof GeoRpgMob owner && (owner.isAttacking() || owner.isTransitioning())) {
            return true;
        }
        return shadeUuid != null && server.getEntity(shadeUuid) instanceof GeoRpgMob shade && shade.isAttacking();
    }

    // --- R4: a sombra parceira, o Eco com mira própria, o cambaleio ---

    /** Quanto a lentidão (0..1) freia o gesto (armação e golpe): metade dela. */
    private static final float SLOW_GESTURE = 0.5F;
    /** O pedido de emenda da garra da sombra vale por isto (ticks). */
    private static final int PARTNER_CHAIN_TICKS = 30;
    /** Teto do quanto a mira do Eco se afasta de onde o alvo está (blocos). */
    private static final double ECHO_MAX_SHIFT = 4.0;

    /**
     * A parceria (R4) entre este mob e o par dele, ou null: a do próprio lacaio ("boss.partner"), ou, para o dono, a
     * da sombra solta dele.
     */
    private BossKit.Partner partnerSpec(ServerLevel server) {
        if (ownerUuid != null) {
            return boss == null ? null : boss.partner().orElse(null);
        }
        if (shadeUuid != null && server.getEntity(shadeUuid) instanceof GeoRpgMob shade && shade.isAlive()
                && shade.boss != null) {
            return shade.boss.partner().orElse(null);
        }
        return null;
    }

    /** O par na parceria: o dono, para a sombra; a sombra, para o dono. */
    private GeoRpgMob partnerMob(ServerLevel server) {
        UUID id = ownerUuid != null ? ownerUuid : shadeUuid;
        return id != null && server.getEntity(id) instanceof GeoRpgMob other && other.isAlive() ? other : null;
    }

    /** O dono (lacaio, sombra solta), ou null. Servidor. */
    public GeoRpgMob owner() {
        return ownerUuid != null && level() instanceof ServerLevel server
                && server.getEntity(ownerUuid) instanceof GeoRpgMob owner && owner.isAlive() ? owner : null;
    }

    /**
     * Os perigos de um golpe a partir do tick {@code from} da linha do tempo dele, em ticks a partir de agora:
     * [começo, fim] de cada impacto (com a janela), corte de linha e pouso de salto. A armação acelerada ou a lenta
     * não entram na conta (o "gap_ticks" da parceria cobre a diferença).
     */
    private List<int[]> dangers(MobAttack a, BossKit.Move m, int from) {
        List<int[]> out = new ArrayList<>();
        for (MobAttack.Hit h : a.hits()) {
            if (h.tick() + h.window() >= from) {
                out.add(new int[] {h.tick() - from, h.tick() + h.window() - from});
            }
        }
        if (m != null) {
            for (BossKit.LineHit lh : m.lineHits()) {
                if (lh.tick() >= from) {
                    out.add(new int[] {lh.tick() - from, lh.tick() - from});
                }
            }
            m.leap().ifPresent(l -> {
                if (l.landTick() >= from) {
                    out.add(new int[] {l.landTick() - from, l.landTick() - from});
                }
            });
        }
        return out;
    }

    /** Os perigos do golpe {@code index} se começasse agora (ticks a partir do começo). */
    public List<int[]> dangersOf(int index) {
        MobAttack a = attacks.get(index);
        return dangers(a, boss == null ? null : boss.moves().get(a.anim()), 0);
    }

    /** Os perigos que ainda vêm no golpe em curso (vazio fora de golpe). */
    public List<int[]> dangerAhead() {
        if (!isAttacking() || attack == null) {
            return List.of();
        }
        return dangers(attack, bossRunner.current(), attackTicks);
    }

    /**
     * A regra de justiça (R4): começar agora o golpe {@code index} poria um perigo dele a menos de "gap_ticks" de um
     * perigo do par? Também: a sombra não começa nada durante os golpes "quiet" do dono (o Iai), e o dono não começa
     * um golpe "quiet" com a sombra em golpe.
     */
    public boolean partnerConflict(int index) {
        if (!(level() instanceof ServerLevel server) || index < 0 || index >= attacks.size()) {
            return false;
        }
        if (summonConflict(server, attacks.get(index))) {
            return true;
        }
        BossKit.Partner spec = partnerSpec(server);
        GeoRpgMob other = spec == null ? null : partnerMob(server);
        if (other == null || !other.isAttacking() || other.attack == null) {
            return false;
        }
        MobAttack mine = attacks.get(index);
        if (ownerUuid != null && spec.quiet().contains(other.attack.anim())
                || ownerUuid == null && spec.quiet().contains(mine.anim())) {
            return true;
        }
        return clashes(mine, other, spec.gapTicks());
    }

    /**
     * A mesma justiça com os invocados ("minion.fair_gap", R8): o invocado olha o dono e os irmãos; o dono olha os
     * invocados. Sem isso, o golpe do chefe e o de um soldado (ou os de dois soldados) cairiam juntos.
     */
    private boolean summonConflict(ServerLevel server, MobAttack mine) {
        if (ownerUuid == null) {
            for (UUID id : summoned) {
                if (server.getEntity(id) instanceof GeoRpgMob minion && clashes(mine, minion, minion.fairGap())) {
                    return true;
                }
            }
            return false;
        }
        int gap = fairGap();
        if (gap <= 0 || !(server.getEntity(ownerUuid) instanceof GeoRpgMob owner)) {
            return false;
        }
        if (clashes(mine, owner, gap)) {
            return true;
        }
        for (UUID id : owner.summoned) {
            if (!id.equals(getUUID()) && server.getEntity(id) instanceof GeoRpgMob sibling && clashes(mine, sibling, gap)) {
                return true;
            }
        }
        return false;
    }

    private int fairGap() {
        return boss == null ? 0 : boss.minion().map(BossKit.Minion::fairGap).orElse(0);
    }

    /** Começar {@code mine} agora poria um perigo dele a menos de {@code gap} ticks de um perigo do golpe em curso do outro? */
    private boolean clashes(MobAttack mine, GeoRpgMob other, int gap) {
        if (gap <= 0) {
            return false;
        }
        List<int[]> theirs = other.dangerAhead();
        if (theirs.isEmpty()) {
            return false;
        }
        for (int[] a : dangers(mine, boss == null ? null : boss.moves().get(mine.anim()), 0)) {
            for (int[] b : theirs) {
                if (a[0] - gap <= b[1] && b[0] - gap <= a[1]) {
                    return true;
                }
            }
        }
        return false;
    }

    /** O par está num golpe com perigo ainda por vir. */
    private boolean partnerBusy() {
        if (!(level() instanceof ServerLevel server) || partnerSpec(server) == null) {
            return false;
        }
        GeoRpgMob other = partnerMob(server);
        return other != null && !other.dangerAhead().isEmpty();
    }

    /** O dono: a garra da sombra trouxe o alvo até ele; emenda o primeiro de {@code names} que alcançar. */
    public void partnerPulled(List<String> names, String by) {
        if (names.isEmpty()) {
            return;
        }
        partnerChain = names;
        partnerChainUntil = level().getGameTime() + PARTNER_CHAIN_TICKS;
        if (isTracked()) {
            telemetry().note("sombra puxou com " + by);
        }
    }

    /** A emenda pedida pela sombra, se ainda vale (e a consome); vazio sem pedido. */
    public List<String> takePartnerChain() {
        List<String> out = level().getGameTime() <= partnerChainUntil ? partnerChain : List.of();
        partnerChain = List.of();
        return out;
    }

    /**
     * O Eco (R4): no impacto do homem ("from"), a sombra trava a mira do impacto dela ("hits") onde o alvo vai estar
     * quando ele cair; até lá, a marca no ponto travado e os ossos dela virados para lá (DATA_ECHO_YAW).
     */
    private void tickEcho() {
        BossKit.Move m = bossRunner.current();
        if (m == null || m.echo().isEmpty() || attack == null) {
            return;
        }
        BossKit.Echo echo = m.echo().get();
        List<MobAttack.Hit> hits = attack.hits();
        for (int j = 0; j < Math.min(echo.hits().size(), echo.from().size()); j++) {
            int from = echo.from().get(j) - 1;
            int to = echo.hits().get(j) - 1;
            if (from < 0 || to < 0 || from >= hits.size() || to >= hits.size() || hits.get(from).tick() != attackTicks) {
                continue;
            }
            Vec3 at = attackTarget != null && attackTarget.isAlive() ? attackTarget.position() : null;
            if (at == null) {
                continue;
            }
            int ahead = Math.max(0, hits.get(to).tick() - attackTicks);
            Vec3 shift = predictPosition(attackTarget, ahead).subtract(at).scale(echo.lead());
            if (shift.lengthSqr() > ECHO_MAX_SHIFT * ECHO_MAX_SHIFT) {
                shift = shift.normalize().scale(ECHO_MAX_SHIFT);
            }
            echoAims.put(to, at.add(shift));
            debugAim = at.add(shift);
            if (echo.markerFx().isPresent() && level() instanceof ServerLevel server) {
                // R5: a marca V2 nasce uma vez no ponto travado e dura até o impacto dela (o efeito tem esse tempo)
                Vec3 mark = at.add(shift);
                Vec3 dir = mark.subtract(position()).multiply(1, 0, 1);
                FxNet.play(server, BossKit.fxId(echo.markerFx().get(), bossPhaseNumber()), mark,
                        dir.lengthSqr() < 1.0E-4 ? new Vec3(0, 0, 1) : dir.normalize(), 0F, null, this, List.of());
            }
        }
        // a mira que vale agora: a do próximo impacto da sombra que ainda não passou
        Vec3 current = null;
        int best = Integer.MAX_VALUE;
        for (Map.Entry<Integer, Vec3> e : echoAims.entrySet()) {
            MobAttack.Hit h = hits.get(e.getKey());
            if (h.tick() + h.window() >= attackTicks && h.tick() < best) {
                best = h.tick();
                current = e.getValue();
            }
        }
        float yaw = current == null ? 0F : Mth.clamp(Mth.degreesDifference(getYRot(), yawTo(current)), -100F, 100F);
        if (Math.abs(entityData.get(DATA_ECHO_YAW) - yaw) > 0.5F) {
            entityData.set(DATA_ECHO_YAW, yaw == 0F ? 0.01F : yaw);
        }
        if (current != null && attackTicks % 2 == 0 && echo.marker().isPresent() && echo.markerFx().isEmpty()
                && level() instanceof ServerLevel server) {
            server.sendParticles(echo.marker().get(), current.x, current.y + 0.1, current.z, 6, 0.35, 0.02, 0.35, 0.0);
        }
    }

    /** Para onde a sombra presa nele mira no Eco: graus em relação à frente do corpo; 0 fora do Eco. Cliente. */
    public float getEchoYaw() {
        return entityData.get(DATA_ECHO_YAW);
    }

    /** Puxa (para o dono ou para si) ou empurra a vítima ({@link BossKit.Pull}). */
    private void applyPull(LivingEntity victim, BossKit.Pull pull) {
        Entity anchor = this;
        if ("owner".equals(pull.toward())) {
            GeoRpgMob owner = owner();
            if (owner != null) {
                anchor = owner;
            }
        }
        Vec3 d = new Vec3(anchor.getX() - victim.getX(), 0, anchor.getZ() - victim.getZ());
        double dist = d.length();
        Vec3 dir = dist < 1.0E-3 ? Vec3.ZERO : d.scale(1.0 / dist);
        double speed;
        if (pull.strength() > 0) {
            // no ar o atrito é 0,91 por tick: v ≈ distância / ~6 ticks de voo baixo (o "up" tira do chão)
            speed = Math.min(pull.strength(), Math.max(0, dist - pull.stop()) / 6.0);
        } else {
            speed = pull.strength();            // negativo: para longe da âncora
        }
        victim.setDeltaMovement(dir.x * speed, Math.max(victim.getDeltaMovement().y, 0) + pull.up(), dir.z * speed);
        victim.hurtMarked = true;
    }

    /**
     * O golpe do jogador na sombra solta (D2): forte (dano, crítico ou skill) empurra e atordoa, se a recarga do
     * atordoamento passou; senão empurra menos. Todo golpe soma lentidão. Nunca tira vida.
     */
    private void stagger(DamageSource source, Player player, float amount, BossKit.Stagger s) {
        boolean melee = com.oldstories.combat.melee.MeleeStrike.isMelee(source);
        boolean skill = !melee && !(source.is(net.minecraft.world.damagesource.DamageTypes.PLAYER_ATTACK)
                && source.getDirectEntity() == player);
        // o pesado e o crítico do corpo a corpo contam como golpe forte
        boolean critical = melee ? !com.oldstories.combat.melee.MeleeStrike.isPlainHit(source, player)
                : player.fallDistance > 0F && !player.onGround() && !player.isInWater();
        boolean strong = amount >= s.strong() || skill || critical;
        long now = level().getGameTime();
        Vec3 from = source.getSourcePosition() != null ? source.getSourcePosition() : player.position();
        Vec3 away = new Vec3(getX() - from.x, 0, getZ() - from.z);
        away = away.lengthSqr() < 1.0E-4 ? Vec3.ZERO : away.normalize();
        slow = Math.min(s.slowMax(), slow + s.slowPerHit());
        slowLeft = s.slowTicks();
        double push = s.push();
        String why = skill ? "skill" : critical ? "crítico" : strong ? "golpe forte" : "golpe";
        if (strong && s.stunTicks() > 0 && now >= stunReadyAt) {
            stunTicks = s.stunTicks();
            stunReadyAt = now + s.stunTicks() + s.stunCooldown();
            if (isAttacking()) {
                endAttack(false);
            }
            if (!s.anim().isEmpty()) {
                playAction(s.anim(), s.stunTicks());
            }
            if (isTracked()) {
                telemetry().note("sombra atordoada (" + why + ")");
            }
        } else {
            push *= strong ? 0.6 : 0.3;
            if (isTracked()) {
                telemetry().note(strong ? "sombra empurrada (" + why + ")" : "sombra lenta (" + why + ")");
            }
        }
        setDeltaMovement(getDeltaMovement().add(away.x * push, 0.08, away.z * push));
        hasImpulse = true;
        s.sound().ifPresent(sound -> sound.play(level(), this));
        if (level() instanceof ServerLevel server) {
            Vec3 fwd = away.lengthSqr() < 1.0E-4 ? new Vec3(0, 0, 1) : away;
            s.hitFx().ifPresent(fx -> FxNet.play(server, fxId(fx),
                    position().add(-fwd.x * getBbWidth() * 0.4, getBbHeight() * 0.55, -fwd.z * getBbWidth() * 0.4), fwd));
            if (stunTicks == s.stunTicks()) {                // acabou de entrar no atordoamento
                s.stunFx().ifPresent(fx -> FxNet.play(server, fxId(fx), position(), fwd, 0F, this, this, List.of()));
            }
        }
    }

    private static net.minecraft.resources.ResourceLocation fxId(String id) {
        return net.minecraft.resources.ResourceLocation.parse(id.contains(":") ? id : "oldstories:" + id);
    }

    /** Atordoada agora (lacaio com "stagger"). */
    public boolean isStunned() {
        return stunTicks > 0 || vanishLeft > 0 || hasEffect(com.oldstories.registry.ModEffects.STUNNED)
                || hasEffect(com.oldstories.registry.ModEffects.AIRBORNE);
    }

    /** O quanto da velocidade sobra com a lentidão (1 = normal). */
    public float slowMul() {
        return 1F - slow;
    }

    /** O mob foi invocado por {@code owner} (lacaio, sombra solta). */
    public void setOwner(GeoRpgMob owner) {
        ownerUuid = owner.getUUID();
    }

    /** Alturas tentadas para um invocado, da do chefe para fora (degrau e patamar da arena). */
    private static final int[] SUMMON_STEPS = {0, 1, -1, 2, -2};

    private GeoRpgMob spawnMinion(ServerLevel server, String id, Vec3 at) {
        net.minecraft.resources.ResourceLocation mobId = net.minecraft.resources.ResourceLocation.parse(
                id.contains(":") ? id : "oldstories:" + id);
        MobDefinition def = com.oldstories.mob.MobDefinitions.get(mobId);
        if (def == null) {
            com.mojang.logging.LogUtils.getLogger().warn("{}: mob invocado {} não existe", getMobId(), mobId);
            return null;
        }
        BlockPos pos = BlockPos.containing(at);
        AABB home = getBoundingBox().inflate(16);
        // quem tem entrada própria ("wake_fx") não nasce na fumaça do jogo
        boolean entrance = def.model().flatMap(MobDefinition.Model::boss).flatMap(BossKit::minion)
                .map(m -> !m.wakeFx().isEmpty()).orElse(false);
        RpgMob mob = entrance ? com.oldstories.zone.SpawnZoneManager.spawnQuiet(server, mobId, def, pos, home, 32)
                : com.oldstories.zone.SpawnZoneManager.spawn(server, mobId, def, pos, home, 32);
        if (mob instanceof GeoRpgMob geo) {
            geo.setOwner(this);
            if (getTarget() != null) {
                geo.setTarget(getTarget());
            }
            return geo;
        }
        return null;
    }

    private void runSummon(ServerLevel server, BossKit.Summon summon, boolean first) {
        if (first) {
            lines.event("summon");
        }
        summoned.removeIf(id -> server.getEntity(id) == null);
        int count = summon.howMany(first);
        double turn = first ? 0 : getRandom().nextDouble() * Math.PI * 2;
        for (int i = 0; i < count; i++) {
            double a = turn + Math.PI * 2 * i / count + getRandom().nextDouble() * 0.5;
            Vec3 at = summonSpot(server, a, summon.radius());
            GeoRpgMob minion = at == null ? null : spawnMinion(server, summon.mob(), at);
            if (minion != null) {
                summoned.add(minion.getUUID());
                LivingEntity foe = getTarget();
                Vec3 look = (foe == null ? position() : foe.position()).subtract(minion.position());
                float yaw = (float) (Mth.atan2(look.z, look.x) * Mth.RAD_TO_DEG) - 90F;
                minion.setYRot(yaw);
                minion.setYBodyRot(yaw);
                minion.setYHeadRot(yaw);
            }
        }
    }

    /**
     * Chão livre para um invocado, o mais perto do ângulo e do raio pedidos: em cima de bloco firme (até 2 acima ou
     * abaixo), com altura para ficar em pé, à vista do chefe (nada de nascer do outro lado da parede) e longe do corpo
     * de um jogador. Null se não houver (canto apertado): vem um a menos.
     */
    private Vec3 summonSpot(ServerLevel server, double angle, double radius) {
        Vec3 eyes = getEyePosition();
        for (double r = radius; r >= radius * 0.5; r -= 1.0) {
            for (int side = 0; side < 7; side++) {
                double a = angle + (side % 2 == 0 ? 1 : -1) * ((side + 1) / 2) * 0.22;
                BlockPos column = BlockPos.containing(getX() + Math.cos(a) * r, getY() + 0.1, getZ() + Math.sin(a) * r);
                for (int dy : SUMMON_STEPS) {
                    BlockPos pos = column.above(dy);
                    Vec3 at = Vec3.atBottomCenterOf(pos);
                    AABB body = new AABB(at.x - 0.4, at.y + 0.01, at.z - 0.4, at.x + 0.4, at.y + 2.0, at.z + 0.4);
                    if (server.getBlockState(pos.below()).isFaceSturdy(server, pos.below(), Direction.UP)
                            && server.noCollision(body)
                            && server.getEntitiesOfClass(Player.class, body.inflate(1.2)).isEmpty()
                            && server.clip(new net.minecraft.world.level.ClipContext(eyes, at.add(0, 1.2, 0),
                                    net.minecraft.world.level.ClipContext.Block.COLLIDER,
                                    net.minecraft.world.level.ClipContext.Fluid.NONE, this)).getType()
                                    == net.minecraft.world.phys.HitResult.Type.MISS) {
                        return at;
                    }
                }
            }
        }
        return null;
    }

    /** Some com os invocados (fim, volta ao poleiro, morte). */
    private void dismissMinions(ServerLevel server) {
        List<UUID> all = new ArrayList<>(summoned);
        if (shadeUuid != null) {
            all.add(shadeUuid);
        }
        for (UUID id : all) {
            if (server.getEntity(id) instanceof GeoRpgMob minion) {
                minion.vanish();
            }
        }
        summoned.clear();
        shadeUuid = null;
    }

    /** Lacaio: some (fim da vida, golpes esgotados, dono caído), na hora ou tocando a saída dele ("vanish_anim"). */
    public void vanish() {
        if (!(level() instanceof ServerLevel server) || isRemoved() || vanishLeft > 0) {
            return;
        }
        if (boss != null && boss.minion().isPresent()) {
            BossKit.Minion m = boss.minion().get();
            m.vanishParticles().forEach(b -> b.emit(server, this, null));
            m.vanishSound().ifPresent(sound -> sound.play(server, this));
            if (m.vanishTicks() > 0) {
                if (isAttacking()) {
                    endAttack(false);
                }
                stunTicks = 0;
                slow = 0F;                                   // a saída toca no tempo dela, mesmo se estava lenta
                vanishLeft = m.vanishTicks();
                setDeltaMovement(Vec3.ZERO);
                getNavigation().stop();
                playAction(m.vanishAnim(), vanishLeft);
                return;
            }
            playCues(server, m.vanishFx(), 1);
        } else {
            server.sendParticles(ParticleTypes.LARGE_SMOKE, getX(), getY() + 1, getZ(), 20, 0.4, 0.6, 0.4, 0.02);
        }
        discard();
    }

    private void tickMinion() {
        if (boss == null || boss.minion().isEmpty() || !(level() instanceof ServerLevel server)) {
            return;
        }
        BossKit.Minion m = boss.minion().get();
        minionTicks++;
        if (stunTicks > 0 && --stunTicks == 0) {
            m.stagger().flatMap(BossKit.Stagger::stunFx).ifPresent(fx -> FxNet.release(this, fxId(fx), false));
        }
        if (slowLeft > 0 && --slowLeft == 0) {
            slow = 0F;
        }
        boolean ownerGone = ownerUuid != null && !(server.getEntity(ownerUuid) instanceof GeoRpgMob owner
                && owner.isAlive() && !owner.isDefeated());
        if (ownerGone || m.lifetimeTicks() > 0 && minionTicks >= m.lifetimeTicks()
                || m.maxAttacks() > 0 && minionAttacksDone >= m.maxAttacks() && !isAttacking()) {
            vanish();
            return;
        }
        LivingEntity hunted = ownerTarget();
        if (getTarget() == null && hunted != null) {
            setTarget(hunted);
        }
    }

    /**
     * Quem o chefe deste invocado está caçando, se ele também pode atacar; senão null. Um pilar no meio esconde o
     * jogador do invocado, mas não do chefe: sem isto ele esquecia o alvo e ficava parado até ver o jogador de novo.
     */
    @javax.annotation.Nullable
    private LivingEntity ownerTarget() {
        GeoRpgMob owner = owner();
        LivingEntity hunted = owner == null || owner.isDefeated() ? null : owner.getTarget();
        return hunted != null && hunted.isAlive() && canAttack(hunted) ? hunted : null;
    }

    @Override
    protected boolean keepsChasing(@javax.annotation.Nullable LivingEntity target) {
        return super.keepsChasing(target) || target != null && target == ownerTarget();
    }

    /**
     * Fim ajoelhado (kit de chefe, "defeat"): a vida que chegaria a zero fica em 1; ele para de lutar, não leva mais
     * dano, toca a animação e fica no laço; quem lutou leva o crédito (quests "kill").
     */
    @Override
    public void setHealth(float health) {
        if (health <= 0F && !level().isClientSide && boss != null && boss.defeat().isPresent() && !isDefeated()
                && isAlive()) {
            super.setHealth(1F);
            defeat();
            return;
        }
        if (health <= 0F && !level().isClientSide && ownerUuid != null && vanishLeft == 0 && isAlive() && !isRemoved()
                && boss != null && boss.minion().map(m -> m.vanishTicks() > 0).orElse(false)) {
            super.setHealth(1F);                             // o lacaio morto sai pela saída dele, não pela morte do jogo
            vanish();
            return;
        }
        super.setHealth(health);
    }

    /** O giro do fim: até que tick da queda ele ainda se vira, e quantos graus por tick. */
    private static final int DEFEAT_TURN_TICKS = 24;
    private static final float DEFEAT_TURN_SPEED = 9F;

    private void defeat() {
        BossKit.Defeat d = boss.defeat().get();
        if (isAttacking()) {
            endAttack();
        }
        endGuard();
        guardBrokenTicks = 0;
        transitionTicks = 0;
        arcTo = null;
        setNoGravity(false);
        hazards.clear();
        entityData.set(DATA_DEFEATED, true);
        entityData.set(DATA_SILENCE, false);
        entityData.set(DATA_IDLE, d.loopAnim());
        LivingEntity witness = getTarget() != null ? getTarget() : level().getNearestPlayer(this, d.creditRange());
        defeatWitness = witness == null ? null : witness.getUUID();
        setTarget(null);
        getNavigation().stop();
        playAction(d.anim(), d.animTicks());
        defeatAnimTicks = d.animTicks();
        lines.event("defeat");
        if (level() instanceof ServerLevel server) {
            telemetry.report(server, "ajoelhou (vitória)", true);
            d.sounds().forEach(sound -> sound.play(server, this));
            d.particles().forEach(b -> b.emit(server, this, null));
            dismissMinions(server);
            com.oldstories.player.PlayerStatsEvents.reward(this, witness instanceof ServerPlayer sp ? sp : null);
            if (getMobId() != null) {
                for (Player p : server.getEntitiesOfClass(Player.class, getBoundingBox().inflate(d.creditRange()),
                        p -> !p.isSpectator())) {
                    if (p instanceof ServerPlayer sp) {
                        com.oldstories.quest.QuestManager.onKill(sp, getMobId());
                    }
                }
            }
        }
    }

    @Override
    public void knockback(double strength, double x, double z) {
        BossKit.Move extras = isAttacking() ? bossRunner.current() : null;
        if (isDefeated() || extras != null && extras.iai().map(BossKit.Iai::uninterruptible).orElse(false)) {
            return;
        }
        if (isBuried() || shellTicks > 0 && shellGuard.knockbackImmune()) {
            return;
        }
        super.knockback(strength, x, z);
    }

    public BossHazards getHazards() {
        return hazards;
    }

    /** Golpe que só sai como reação (a resposta da guarda): fica fora do sorteio. */
    private boolean isReactionOnly(int index) {
        return isShellOnly(index) || boss != null && boss.guard().isPresent() && boss.guard().get().riposte().equals(attacks.get(index).anim());
    }

    /** Começa o golpe {@code index} sem olhar o alcance (golpe de pilar, resposta da guarda). */
    public boolean forceAttack(LivingEntity target, int index) {
        if (index < 0 || index >= attacks.size() || isAttacking() || isTransitioning()) {
            return false;
        }
        return beginAttack(target, index);
    }

    public int attackIndex(String anim) {
        for (int i = 0; i < attacks.size(); i++) {
            if (attacks.get(i).anim().equals(anim)) {
                return i;
            }
        }
        return -1;
    }

    /** De quanto em quanto (blocos) o arco é conferido contra os blocos, e a folga do corpo nessa conta. */
    private static final double ARC_PROBE = 0.6;
    private static final double FIT_SLACK = 0.2;
    /** Dentro de um bloco por isto (ticks): volta para o último lugar em que cabia. */
    private static final int INSIDE_TICKS = 4;
    @javax.annotation.Nullable private Vec3 lastFit;
    private int insideTicks;

    /** Voa em parábola até {@code to} em {@code ticks} ticks (salto, pulo de pilar em pilar). */
    public void startArc(Vec3 to, int ticks, double height) {
        arcFrom = position();
        arcTo = to;
        arcTotal = Math.max(1, ticks);
        arcTicks = 0;
        arcHeight = height;
        setNoGravity(true);
        Vec3 d = to.subtract(arcFrom);
        if (d.horizontalDistanceSqr() > 1.0E-4) {
            float yaw = (float) (Mth.atan2(d.z, d.x) * Mth.RAD_TO_DEG) - 90F;
            setYRot(yaw);
            yBodyRot = yaw;
            yHeadRot = yaw;
        }
    }

    public boolean isArcing() {
        return arcTo != null;
    }

    /** O ponto do arco na fração {@code u} (0..1) do voo. */
    private static Vec3 arcPoint(Vec3 from, Vec3 to, double height, double u) {
        double top = Math.max(from.y, to.y) + height;
        double base = from.y + (to.y - from.y) * u;
        double mid = (from.y + to.y) / 2;
        return new Vec3(from.x + (to.x - from.x) * u, base + (top - mid) * 4 * u * (1 - u), from.z + (to.z - from.z) * u);
    }

    /** O corpo voa de {@code from} a {@code to} neste arco sem entrar em bloco nenhum? (a folga perdoa raspar numa quina) */
    public boolean arcClear(Vec3 from, Vec3 to, double height) {
        int n = Math.max(4, (int) Math.ceil(from.distanceTo(to) / ARC_PROBE));
        for (int k = 1; k <= n; k++) {
            if (!fitsAt(arcPoint(from, to, height, k / (double) n))) {
                return false;
            }
        }
        return true;
    }

    /** O corpo cabe com os pés em {@code at} (com a folga de {@link #FIT_SLACK})? */
    private boolean fitsAt(Vec3 at) {
        return level().noCollision(this, getDimensions(getPose()).makeBoundingBox(at).deflate(FIT_SLACK, 0, FIT_SLACK)
                .setMinY(at.y + FIT_SLACK));
    }

    private void tickArc() {
        if (arcTo == null) {
            return;
        }
        arcTicks++;
        double u = Math.min(1.0, arcTicks / (double) arcTotal);
        Vec3 at = arcPoint(arcFrom, arcTo, arcHeight, u);
        setPos(at.x, at.y, at.z);
        setDeltaMovement(Vec3.ZERO);
        getNavigation().stop();
        fallDistance = 0;
        if (arcTicks >= arcTotal) {
            arcTo = null;
            setNoGravity(false);
        }
    }

    /**
     * A rede de segurança dos movimentos que levam o corpo pela mão (arco, passo-relâmpago): se um deles acabou com ele
     * dentro de um bloco, volta para o último lugar em que cabia. Preso na pedra, ele não achava caminho e a luta parava.
     */
    private void tickInsideWall() {
        if (isArcing() || holdAirTicks > 0 || isDashing()) {
            return;
        }
        if (fitsAt(position())) {
            insideTicks = 0;
            if (onGround()) {
                lastFit = position();
            }
        } else if (++insideTicks >= INSIDE_TICKS && lastFit != null) {
            insideTicks = 0;
            telemetry().note("preso num bloco: volta para onde cabia");
            setPos(lastFit.x, lastFit.y, lastFit.z);
            setDeltaMovement(Vec3.ZERO);
            getNavigation().stop();
        }
    }

    public boolean isGuarding() {
        return guardTicks > 0;
    }

    public boolean isGuardBroken() {
        return guardBrokenTicks > 0;
    }

    /** Pode entrar na guarda agora (o duelista decide quando). */
    public boolean canGuard() {
        return boss != null && boss.guard().isPresent() && !isAttacking() && !isTransitioning() && guardTicks <= 0
                && guardBrokenTicks <= 0 && !isArcing() && level().getGameTime() >= guardReadyAt;
    }

    public void startGuard() {
        BossKit.Guard g = boss.guard().get();
        telemetry.note("entrou na guarda");
        guardTicks = g.maxTicks();
        guardReadyAt = level().getGameTime() + g.cooldownTicks();
        getNavigation().stop();
        playAction(g.anim(), g.maxTicks());
        g.enterSound().ifPresent(sound -> sound.play(level(), this));
    }

    private void endGuard() {
        if (guardTicks > 0 && boss != null) {
            clearActionIf(boss.guard().get().anim());
        }
        guardTicks = 0;
    }

    /** A resposta da guarda: a estocada de perto; em quem está longe demais para ela, o contra-ataque que fecha. */
    private int riposteFor(LivingEntity target, int riposte) {
        BossAi ai = bossAi();
        if (riposte < 0 || ai == null || attackGap(target) <= attacks.get(riposte).maxRange() + RIPOSTE_SLACK) {
            return riposte;
        }
        for (String name : ai.counters()) {
            int i = attackIndex(name);
            if (attackAvailable(i) && attacks.get(i).inRange(attackGap(target))) {
                setNextLead(ai.tactic(name).lead());
                telemetry.note("resposta de longe: " + name);
                return i;
            }
        }
        return riposte;
    }

    private static final double RIPOSTE_SLACK = 1.0;

    private void tickGuard() {
        if (guardTicks > 0 && --guardTicks == 0) {
            endGuard();
        }
        if (guardBrokenTicks > 0) {
            guardBrokenTicks--;
        }
        if (riposteIn >= 0 && --riposteIn < 0) {
            int index = attackIndex(boss.guard().get().riposte());
            if (riposteTarget != null && riposteTarget.isAlive()) {
                forceAttack(riposteTarget, riposteFor(riposteTarget, index));
            }
            riposteTarget = null;
        }
    }

    /**
     * Golpe recebido durante a guarda. Golpe comum de jogador pela frente: aparado (true = cancela o dano) e a
     * resposta vem logo depois. Skill que dói ("break_damage") ou crítico (o jogador caindo): a guarda quebra e o dano
     * passa.
     */
    private boolean guardReact(DamageSource source, float amount) {
        if (guardTicks <= 0 || !(source.getEntity() instanceof Player player) || !inArc(player, 200F)
                || source.getDirectEntity() == null) {       // sangramento, queimadura: não é um golpe
            return false;
        }
        BossKit.Guard g = boss.guard().get();
        // golpe comum: o clique do jogo, ou o golpe leve do corpo a corpo sem crítico (o pesado quebra a guarda)
        boolean plainHit = com.oldstories.combat.melee.MeleeStrike.isPlainHit(source, player);
        boolean critical = player.fallDistance > 0F && !player.onGround() && !player.isInWater();
        boolean weakSkill = !plainHit && !critical && !com.oldstories.combat.melee.MeleeStrike.isMelee(source)
                && amount < g.breakDamage();
        if (!plainHit && !weakSkill || critical) {
            telemetry.note(critical ? "guarda quebrada por crítico" : "guarda quebrada por skill");
            endGuard();
            guardBrokenTicks = g.brokenTicks();
            playAction(g.brokenAnim(), g.brokenTicks());
            g.breakSound().ifPresent(sound -> sound.play(level(), this));
            return false;
        }
        endGuard();
        telemetry.note("guarda aparou");
        g.parrySound().ifPresent(sound -> sound.play(level(), this));
        if (level() instanceof ServerLevel server) {
            if (g.parryFx().isPresent()) {
                bossRunner.playCue(server, g.parryFx().get(), player);
            } else {
                for (Burst b : g.parryParticles()) {
                    b.emit(server, this, player);
                }
            }
        }
        riposteIn = g.riposteDelay();
        riposteTarget = player;
        return true;
    }

    /** Bloco "boss" do JSON, ou null (servidor). */
    public BossKit getBossKit() {
        return boss;
    }

    /** "prefixo|alfa" dos ossos translúcidos (cliente e servidor); vazio = nenhum. */
    public String getTranslucentSpec() {
        return entityData.get(DATA_TRANSLUCENT);
    }

    /** Está no meio de um passo-relâmpago: a IA não mexe no movimento. */
    public boolean isDashing() {
        return isAttacking() && bossRunner.isDashing(attackTicks);
    }

    /**
     * O duelista pede um salto para trás? Verdade quando apanhou "backstep_after_hits" vezes na janela e a recarga
     * acabou; consome o pedido.
     */
    public boolean consumeBackstep(BossKit.Duel duel) {
        long now = level().getGameTime();
        while (!recentHurts.isEmpty() && now - recentHurts.peekFirst() > duel.backstepWindowTicks()) {
            recentHurts.pollFirst();
        }
        if (recentHurts.size() >= duel.backstepAfterHits() && now >= backstepReadyAt) {
            recentHurts.clear();
            backstepReadyAt = now + duel.backstepCooldownTicks();
            return true;
        }
        return false;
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
        if (level().isClientSide && (entityData.get(DATA_ATTACKING) || entityData.get(DATA_DEFEATED))) {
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
        } else {
            if (dormant != null) {
                tickDormant();
            }
            tickStill();
        }
    }

    /**
     * O relógio de quem não se mexe mais: o lacaio na saída dele e o chefe de joelhos. Os dois são "imóveis" para o
     * jogo, e imóvel não roda {@link #customServerAiStep}: sem isto a saída do lacaio nunca acabava (o soldado caído
     * ficava no mundo, segurando magia e golpe) e o fim ajoelhado perdia os efeitos, o laço da animação e a fala.
     */
    private void tickStill() {
        if (!(level() instanceof ServerLevel server) || isRemoved() || !isAlive() || vanishLeft <= 0 && !isDefeated()) {
            return;
        }
        if (vanishLeft > 0) {
            BossKit.Minion m = boss.minion().get();
            setDeltaMovement(Vec3.ZERO);
            playCues(server, m.vanishFx(), m.vanishTicks() - vanishLeft + 1);
            if (--vanishLeft == 0) {
                discard();
            }
            return;
        }
        rayRunner.age();                                     // o raio que estava no ar se apaga; ninguém mais o apagaria
        entityData.set(DATA_BEAMS, rayRunner.snapshot());
        lines.tick(server);
        updateNameplate();                                   // senão a placa fica com a vida de antes do último golpe
        if (defeatAnimTicks > 0) {
            BossKit.Defeat d = boss.defeat().get();
            int tick = d.animTicks() - defeatAnimTicks + 1;
            // cambaleando, ele se vira para quem o venceu; antes de cravar a espada já está no lugar
            if (tick <= DEFEAT_TURN_TICKS && defeatWitness != null
                    && server.getEntity(defeatWitness) instanceof LivingEntity witness) {
                turnTowards(witness, DEFEAT_TURN_SPEED);
            }
            playCues(server, d.fx(), tick);
            if (--defeatAnimTicks == 0) {
                if (server.getGameRules().getBoolean(net.minecraft.world.level.GameRules.RULE_DOMOBLOOT)) {
                    ServerPlayer winner = defeatWitness != null && server.getEntity(defeatWitness) instanceof ServerPlayer sp ? sp : null;
                    dropSpoils(getTopDamageDealer(winner), Vec3.directionFromRotation(0F, yBodyRot).scale(1.4));     // aos pés de quem venceu
                }
                clearAction();                               // entra o laço de joelhos
            }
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
                    .append(',').append(g.enter()).append(',').append(g.exit()).append(',').append(g.dir());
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
                if (f.length != 5 && f.length != 6) {
                    continue;
                }
                try {
                    parsed.add(new MobDefinition.Gait(f[0], Float.parseFloat(f[1]), Float.parseFloat(f[2]),
                            Float.parseFloat(f[3]), Float.parseFloat(f[4]), f.length == 6 ? f[5] : "forward"));
                } catch (NumberFormatException ignored) {
                    // entrada inválida: a marcha é ignorada
                }
            }
            clientGaits = List.copyOf(parsed);
            gaitDir = "forward";
            gaitIndex = 0;
            gaitTicks = 0;
        }
        return clientGaits;
    }

    /** As marchas de uma direção, da mais lenta para a mais rápida (sem nenhuma: as de frente). */
    private List<MobDefinition.Gait> gaitsToward(String dir) {
        List<MobDefinition.Gait> all = gaits();
        List<MobDefinition.Gait> out = new ArrayList<>();
        for (MobDefinition.Gait g : all) {
            if (g.dir().equals(dir)) {
                out.add(g);
            }
        }
        if (out.isEmpty() && !dir.equals("forward")) {
            return gaitsToward("forward");
        }
        return out;
    }

    /** A marcha que está tocando (null sem marchas). */
    private MobDefinition.Gait currentGait() {
        List<MobDefinition.Gait> list = gaitsToward(gaitDir);
        return list.isEmpty() ? null : list.get(Math.min(gaitIndex, list.size() - 1));
    }

    /**
     * Mede a velocidade horizontal real pela variação da posição neste tick (não pelo "limb swing", que
     * o vanilla limita e escala) e escolhe a marcha. Primeiro a direção: a velocidade contra o corpo (frente,
     * trás, direita, esquerda), em fatias de 90° com {@link #GAIT_DIR_SLACK} graus de folga para não ficar
     * trocando na diagonal. Depois, dentro da direção, a mais rápida cujo "enter" a velocidade alcança; só sai de
     * uma marcha quando a velocidade cai abaixo do "exit" dela; fica pelo menos {@link #GAIT_MIN_TICKS} numa marcha
     * (a troca de direção também espera, menos quando o mob muda de sentido de vez).
     */
    private void trackGait() {
        double dx = getX() - xo;
        double dz = getZ() - zo;
        double speedNow = Math.sqrt(dx * dx + dz * dz);
        clientSpeed += SPEED_SMOOTHING * (speedNow - clientSpeed);
        clientVelX += SPEED_SMOOTHING * (dx - clientVelX);
        clientVelZ += SPEED_SMOOTHING * (dz - clientVelZ);
        if (gaits().isEmpty()) {
            gaitIndex = 0;
            return;
        }
        gaitTicks++;
        // direção da velocidade contra o corpo: 0° = frente, +90° = direita dele
        if (clientSpeed > GAIT_DIR_MIN_SPEED) {
            float yaw = yBodyRot * Mth.DEG_TO_RAD;
            double fwd = clientVelX * -Mth.sin(yaw) + clientVelZ * Mth.cos(yaw);
            double right = clientVelX * -Mth.cos(yaw) + clientVelZ * -Mth.sin(yaw);
            double angle = Math.toDegrees(Math.atan2(right, fwd));
            String dir = gaitDirFor(angle, gaitDir);
            boolean reversed = gaitDir.equals("forward") && dir.equals("back") || gaitDir.equals("back") && dir.equals("forward")
                    || gaitDir.equals("left") && dir.equals("right") || gaitDir.equals("right") && dir.equals("left");
            if (!dir.equals(gaitDir) && (gaitTicks >= GAIT_MIN_TICKS || reversed)) {
                gaitDir = dir;
                gaitIndex = 0;
                gaitTicks = 0;
            }
        }
        List<MobDefinition.Gait> gaits = gaitsToward(gaitDir);
        if (gaits.size() < 2) {
            gaitIndex = 0;
            return;
        }
        int fastest = 0;
        for (int i = 1; i < gaits.size(); i++) {
            if (clientSpeed >= gaits.get(i).enter()) {
                fastest = i;
            }
        }
        int target = Math.min(gaitIndex, gaits.size() - 1);
        if (fastest > target) {
            target = fastest;
        } else if (target > 0 && clientSpeed < gaits.get(target).exit()) {
            target = Math.min(fastest, target - 1);
        }
        if (target != gaitIndex && gaitTicks >= GAIT_MIN_TICKS) {
            gaitIndex = target;
            gaitTicks = 0;
        }
    }

    /** A direção da marcha para um ângulo da velocidade (graus, 0 = frente, +90 = direita), com folga na borda. */
    private static String gaitDirFor(double angle, String current) {
        double a = Math.abs(angle);
        String raw = a <= 45 ? "forward" : a >= 135 ? "back" : angle > 0 ? "right" : "left";
        if (raw.equals(current)) {
            return raw;
        }
        // só troca passando a borda com folga (a borda fica a 45° de cada lado)
        double center = switch (current) {
            case "forward" -> 0;
            case "back" -> 180;
            case "right" -> 90;
            default -> -90;
        };
        double off = Math.abs(Mth.wrapDegrees(angle - center));
        return off > 45 + GAIT_DIR_SLACK ? raw : current;
    }

    /** Taxa da animação da marcha atual para a passada acompanhar o chão. */
    private double gaitRate() {
        MobDefinition.Gait gait = currentGait();
        if (gait == null) {
            return 1.0;
        }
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
            hazards.tick(server);
        }
        tickArc();
        if (boss != null) {
            tickInsideWall();
        }
        tickGuard();
        tickShell();
        tickMinion();
        if (level() instanceof ServerLevel server) {
            if (isTracked()) {
                BossDebug.tick(this, server);
            }
            lines.tick(server);
            if (summonIn >= 0 && --summonIn < 0 && pendingSummon != null) {
                runSummon(server, pendingSummon, !summonedOnce);
                summonedOnce = true;
                if (pendingSummon.everyTicks() > 0) {
                    summonIn = pendingSummon.everyTicks();
                } else {
                    pendingSummon = null;
                }
            }
        }
        if (flight != null && swim == null && isAlive() && !isAttacking() && !isTransitioning() && !flightControlled
                && vanishLeft <= 0
                && !returningToPerch && !entityData.get(DATA_DORMANT)) {
            hoverStep();
        }
        if (swim != null && isAlive()) {
            swimStep();
        }
        updateActionRate();
        tickHoldAir();
        tickRootMotion();
        if (actionTicksLeft > 0) {
            actionCarry += actionRate;
            while (actionCarry >= 1 && actionTicksLeft > 0) {
                actionCarry -= 1;
                if (--actionTicksLeft == 0) {
                    clearAction();
                }
            }
        }
        tickTemperament();
        if (isAttacking() && com.oldstories.combat.melee.WeaponEffects.isStunned(this) && !isDefeated()
                && !isUninterruptible()) {
            // atordoado pelo jogador (maça, queda do espadão; docs/COMBATE_CORPO_A_CORPO.md 6): larga o golpe
            endAttack(false);
            clearAction();
        }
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

    /**
     * Um tick do servidor no golpe: a linha do tempo anda {@link #actionRate} ticks (a armação acelerada pode andar
     * dois; a trava, nenhum) e cada tick dela passa por {@link #attackStep}.
     */
    private void runAttackTick() {
        attackClock += actionRate;
        int steps = 0;
        while (attack != null && attackTicks >= 0 && attackTicks < attackClock && hitchLeft == 0 && steps++ < 4) {
            attackStep();
        }
    }

    /** Um tick da linha do tempo do ataque: empurrões, partículas e golpes marcados para agora. */
    private void attackStep() {
        if (attackTicks == feintAt && feintInto >= 0) {
            if (!partnerConflict(feintInto)) {
                feint();
                return;
            }
            // o golpe da finta cairia em cima do da sombra: segue o golpe armado (regra de justiça, R4)
            feintAt = -1;
            feintInto = -1;
            if (isTracked()) {
                telemetry().note("finta segurada: a vez da sombra");
            }
        }
        if (attackTicks == hitchAt) {
            // a trava no meio do gesto: a linha do tempo e a animação param (actionRate 0) por hitchTicks
            hitchAt = -1;
            hitchLeft = hitchTicks;
            attackClock = attackTicks;         // o relógio não acumula durante a trava
            com.oldstories.lab.LabTap.held(this, telemetryPrefix() + attack.anim(), hitchTicks);
            if (isTracked()) {
                telemetry().note("trava em " + attack.anim());
            }
            return;
        }
        if (level() instanceof ServerLevel server) {
            Burst.emitAt(attack.effects(), attackTicks, server, this, attackTarget);
        }
        for (var timed : attack.sounds()) {
            if (timed.tick() == attackTicks) {
                timed.sound().play(level(), this);
            }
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
        tickEcho();
        for (MobAttack.Hit hit : attack.hits()) {
            int k = attackTicks - hit.tick();
            if (k < 0 || k > hit.window()) {
                continue;
            }
            // "once": não sai se o golpe já acertou antes da janela dele começar
            if (hit.once() && attackConnected && !sweeps.containsKey(hit)) {
                continue;
            }
            strike(hit, k);
        }
        if (flight == null && attack.brakesAt(attackTicks)) {
            Vec3 motion = getDeltaMovement();
            setDeltaMovement(motion.x * LUNGE_BRAKE, motion.y, motion.z * LUNGE_BRAKE);
        }
        if (level() instanceof ServerLevel server) {
            rayRunner.tick(server, attack, attackTicks, attackTarget);
            bossRunner.tick(server, attackTicks, attackTarget, phaseDamageMul());
            BossKit.Move m = bossRunner.current();
            if (m != null && m.iai().isPresent()) {
                BossKit.Iai iai = m.iai().get();
                entityData.set(DATA_SILENCE, attackTicks >= iai.silenceFromTick() && attackTicks < iai.silenceToTick());
            }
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

    /**
     * A finta (R3): o golpe armado é interrompido no "feints" dele e vira outro, ao alcance. Não gasta a recarga do que
     * foi fintado, não conta como golpe terminado (a IA não lê acerto nem erro dele) e a mira adiantada passa adiante.
     */
    private void feint() {
        int into = feintInto;
        LivingEntity target = attackTarget;
        int from = lastAttackIndex;
        float lead = attackLead;
        if (isTracked()) {
            telemetry().note("finta: " + attack.anim() + " -> " + attacks.get(into).anim());
        }
        endAttack(false);
        cooldownTicks = 0;
        if (from >= 0 && from < attackReadyAt.length) {
            attackReadyAt[from] = 0;
        }
        if (target != null && target.isAlive()) {
            nextLead = lead;
            beginAttack(target, into);
        }
    }

    private void endAttack() {
        endAttack(true);
    }

    /** {@code counted}: o golpe terminou de verdade (a IA lê se acertou); falso na finta. */
    private void endAttack(boolean counted) {
        // largado antes do último tick (finta, atordoado, troca de fase): os efeitos presos do golpe param
        boolean endedEarly = attack != null && attackTicks >= 0 && attackTicks < attack.lengthTicks();
        if (counted && attack != null) {
            lastAttackConnected = attackConnected;
            lastEndedAnim = attack.anim();
            attacksEnded++;
        }
        reportOpenSweeps();
        sweeps.clear();
        echoAims.clear();
        if (entityData.get(DATA_ECHO_YAW) != 0F) {
            entityData.set(DATA_ECHO_YAW, 0F);
        }
        feintAt = -1;
        feintInto = -1;
        hitchAt = -1;
        hitchLeft = 0;
        attackLead = 0F;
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
        BossKit.Phase current = currentBossPhase();
        if (current != null) {
            cooldownTicks = Math.round(cooldownTicks * current.base().cooldownMul());
        }
        cooldownTicks = Math.round(cooldownTicks * aiCurve().recovery());
        linkUntil = -1;
        if (counted && !endedEarly && attack != null && pendingFollowUp < 0) {
            openLink(attack);
        }
        bossRunner.end(attack != null && endedEarly);
        entityData.set(DATA_SILENCE, false);
        if (counted && boss != null && boss.minion().isPresent()) {
            minionAttacksDone++;
        }
        rayRunner.end();
        attack = null;
        entityData.set(DATA_ATTACKING, false);
    }

    /** Folga (graus) de cada lado da fatia que a lâmina varre num tick (golpe com "sweep"). */
    private static final float SWEEP_SLACK = 12F;

    /** Um impacto com janela em curso: quem já levou e o melhor desfecho contra o alvo, para a telemetria. */
    private static final class Sweep {
        final java.util.Set<UUID> struck = new java.util.HashSet<>();
        BossTelemetry.Outcome best;
        double bestExcess;
        boolean reported;
        String key;

        /** Guarda o desfecho deste tick se for "mais perto" que o melhor até aqui. */
        void consider(BossTelemetry.Outcome o, double excess) {
            if (best == null || rank(o) < rank(best) || rank(o) == rank(best) && excess < bestExcess) {
                best = o;
                bestExcess = excess;
            }
        }

        private static int rank(BossTelemetry.Outcome o) {
            return switch (o) {
                case HIT -> 0;
                case BLOCKED, SAFE -> 1;
                case ARC -> 2;
                case SIGHT, HEIGHT, LINE -> 3;
                case REACH -> 4;
                case NO_TARGET -> 5;
            };
        }
    }

    /** Os impactos com janela que acabaram sem fechar (o golpe terminou ou foi fintado): grava o melhor desfecho. */
    private void reportOpenSweeps() {
        if (!isTracked() && !com.oldstories.lab.LabTap.active()) {
            return;
        }
        for (Sweep sw : sweeps.values()) {
            if (!sw.reported && sw.best != null) {
                recordStrike(sw.key, sw.best, sw.bestExcess);
                sw.reported = true;
            }
        }
    }

    /** O desfecho de um impacto: na telemetria de chefe e na escuta do laboratório (docs/LAB_COMBATE.md 5.5). */
    private void recordStrike(String key, BossTelemetry.Outcome outcome, double excess) {
        if (isTracked()) {
            telemetry().strike(key, outcome, excess);
        }
        com.oldstories.lab.LabTap.impact(this, key, outcome, excess, attackTarget);
    }

    /** Dois impactos do mesmo mob a menos disto são o mesmo movimento: só o primeiro fere. */
    private static final int SAME_BLOW_TICKS = 4;
    /** Acima disto o golpe é da arena inteira (o Iai) e continua em caixa. */
    private static final float ROUND_REACH_MAX = 8F;

    /** Quando cada vítima levou o último impacto deste mob. */
    private final java.util.Map<UUID, Long> landedAt = new java.util.HashMap<>();

    /**
     * O dano de um impacto deste mob. A invulnerabilidade do vanilla (10 ticks depois de um dano, só passa o que for
     * maior) engolia o segundo golpe de toda sequência rápida: a garra dupla, a mordida dupla e os combos do Campeão
     * saíam na tela e não feriam (docs/BALANCO_COMBATE.md 7). Cada impacto já acerta uma vez só por conta própria, então
     * a invulnerabilidade que veio DESTE mob não vale contra o golpe seguinte dele; a que veio de outro continua, e um
     * bando não soma tudo no mesmo instante.
     */
    boolean hurtVictim(LivingEntity victim, DamageSource source, float damage) {
        long now = level().getGameTime();
        Long last = landedAt.get(victim.getUUID());
        if (last != null && now - last >= SAME_BLOW_TICKS && now - last <= victim.invulnerableDuration
                && victim.getLastDamageSource() != null && victim.getLastDamageSource().getEntity() == this) {
            victim.invulnerableTime = 0;
        }
        boolean landed = victim.hurt(source, damage);
        if (landed) {
            if (landedAt.size() > 16) {
                landedAt.values().removeIf(t -> now - t > victim.invulnerableDuration);
            }
            landedAt.put(victim.getUUID(), now);
        }
        return landed;
    }

    /**
     * Um impacto (ou um tick da janela dele, {@code k} de 0 a "window"): acerta só quem ainda está ao alcance, dentro
     * do arco (ou da fatia que a lâmina varre neste tick) e à vista; cada um uma vez por impacto. Sem "aoe" acerta
     * apenas o alvo da investida; com "aoe", todo jogador na área (golpes de garra largos).
     */
    private void strike(MobAttack.Hit hit, int k) {
        // A caixa vanilla não cresce em Y: sem folga, mob baixo (ou voador batendo de cima) erra por um degrau.
        double vertical = Math.max(hit.reachUp(), MIN_REACH_UP);
        AABB reach = getAttackBoundingBox().inflate(hit.reach(), vertical, hit.reach());
        float arc = Math.min(360F, hit.arc() * aiCurve().arcMul());
        float half = arc / 2F;
        float lo = -half;
        float hi = half;
        if (hit.window() > 0 && hit.sweep() != 0 && arc < 360F) {
            // a lâmina vai de um lado do arco ao outro ao longo da janela: neste tick vale a fatia por onde passou
            float u0 = k / (float) (hit.window() + 1);
            float u1 = (k + 1) / (float) (hit.window() + 1);
            float a0 = hit.sweep() * half * (1F - 2F * u0);
            float a1 = hit.sweep() * half * (1F - 2F * u1);
            lo = Math.max(-half, Math.min(a0, a1) - SWEEP_SLACK);
            hi = Math.min(half, Math.max(a0, a1) + SWEEP_SLACK);
        }
        boolean windowed = hit.window() > 0;
        Sweep sweep = null;
        if (windowed) {
            sweep = sweeps.computeIfAbsent(hit, h -> new Sweep());
            sweep.key = telemetryPrefix() + attack.anim() + "#" + (attack.hits().indexOf(hit) + 1);
        }
        // o Eco (R4): o impacto da sombra mede o arco a partir da direção que ela travou, não da frente dele
        Vec3 echoAim = echoAims.get(attack.hits().indexOf(hit));
        float baseYaw = echoAim == null ? getYRot() : yawTo(echoAim);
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
        if (boss != null && hit.reach() <= ROUND_REACH_MAX) {
            // Chefe e lacaio avisam a área no chão, em roda: a caixa do jogo pegaria 41% além do desenho nas quinas.
            double radius = reach.getXsize() * 0.5;
            hurt.removeIf(v -> {
                double edge = radius + v.getBbWidth() * 0.5;
                return v.position().subtract(position()).horizontalDistanceSqr() > edge * edge;
            });
        }
        if (sweep != null) {
            final Sweep sw = sweep;
            hurt.removeIf(v -> sw.struck.contains(v.getUUID()));
        }
        if (com.oldstories.lab.LabTap.active()) {
            com.oldstories.lab.LabTap.impactTick(this, telemetryPrefix() + attack.anim() + "#"
                    + (attack.hits().indexOf(hit) + 1), new com.oldstories.lab.LabTap.Geometry(reach, lo, hi, baseYaw,
                    arc >= 360F), attackTarget);
        }
        boolean connected = false;
        BossKit.Move extras = bossRunner.current();
        float safe = extras == null ? 0F : extras.iai().map(BossKit.Iai::safeRadius).orElse(0F);
        // telemetria: o desfecho contra o alvo da investida (quem está lutando), acertando ou não
        BossTelemetry.Outcome targetOutcome = null;
        double targetExcess = 0;
        for (LivingEntity victim : hurt) {
            BossTelemetry.Outcome miss = null;
            double excess = 0;
            float off = bearingOffset(victim, baseYaw);
            if (arc < 360F && (off < lo || off > hi)) {
                miss = BossTelemetry.Outcome.ARC;
                excess = off < lo ? lo - off : off - hi;
            } else if (!getSensing().hasLineOfSight(victim)) {
                miss = BossTelemetry.Outcome.SIGHT;
            } else if (safe > 0 && Math.sqrt(victim.distanceToSqr(getX(), victim.getY(), getZ())) <= safe) {
                // o Iai não pega quem está colado nele (dentro da guarda)
                miss = BossTelemetry.Outcome.SAFE;
            }
            if (miss == null) {
                float damage = (float) getAttributeValue(Attributes.ATTACK_DAMAGE) * hit.damage() * phaseDamageMul();
                // "block": "unblockable" no golpe: o escudo do jogador não segura (COMBATE_CORPO_A_CORPO C9)
                com.oldstories.combat.melee.ShieldBlock.setUnblockable(attack.unblockable());
                boolean landed;
                try {
                    landed = hurtVictim(victim, damageSources().mobAttack(this), damage);
                } finally {
                    com.oldstories.combat.melee.ShieldBlock.setUnblockable(false);
                }
                if (landed) {
                    connected = true;
                    attackConnected = true;
                    setLastHurtMob(victim);
                    if (extras != null && extras.pull().isPresent()) {
                        applyPull(victim, extras.pull().get());
                    } else {
                        applyPush(victim, hit);
                    }
                    if (extras != null && extras.hitEffect().isPresent()) {
                        applyHitEffect(victim, extras.hitEffect().get());
                    }
                    if (isTracked()) {
                        telemetry().damageDealt(damage, telemetryPrefix());
                    }
                    if (sweep != null) {
                        sweep.struck.add(victim.getUUID());
                    }
                    if (hit.hitFx().isPresent() && level() instanceof ServerLevel server) {
                        // R5: o acerto estala no peito de quem levou, virado do mob para ele
                        Vec3 dir = victim.position().subtract(position()).multiply(1, 0, 1);
                        FxNet.play(server, BossKit.fxId(hit.hitFx().get().replace("{phase}",
                                        Integer.toString(bossPhaseNumber()))),
                                victim.position().add(0, victim.getBbHeight() * 0.6, 0),
                                dir.lengthSqr() < 1.0E-4 ? new Vec3(0, 0, 1) : dir.normalize(), 0F, null, this,
                                List.of());
                    }
                } else {
                    miss = BossTelemetry.Outcome.BLOCKED;
                }
            }
            if (victim == attackTarget) {
                targetOutcome = miss == null ? BossTelemetry.Outcome.HIT : miss;
                targetExcess = excess;
            }
        }
        if (isTracked() || com.oldstories.lab.LabTap.active()) {
            if (targetOutcome == null) {
                if (attackTarget == null || !attackTarget.isAlive()) {
                    targetOutcome = BossTelemetry.Outcome.NO_TARGET;
                } else if (sweep != null && sweep.struck.contains(attackTarget.getUUID())) {
                    targetOutcome = BossTelemetry.Outcome.HIT;     // já levou antes, nesta janela
                } else {
                    targetOutcome = BossTelemetry.Outcome.REACH;
                    targetExcess = reachShort(reach, attackTarget);
                }
            }
            String key = telemetryPrefix() + attack.anim() + "#" + (attack.hits().indexOf(hit) + 1);
            if (sweep == null) {
                recordStrike(key, targetOutcome, targetExcess);
            } else if (!sweep.reported) {
                // com janela: grava uma vez, ao acertar ou no fim dela, com o desfecho mais perto de acertar
                sweep.consider(targetOutcome, targetExcess);
                if (targetOutcome == BossTelemetry.Outcome.HIT || k >= hit.window()) {
                    recordStrike(key, sweep.best, sweep.bestExcess);
                    sweep.reported = true;
                }
            }
        }
        if (connected && extras != null && extras.pull().map(pl -> "owner".equals(pl.toward()) && pl.strength() > 0)
                .orElse(false) && ownerUuid != null && level() instanceof ServerLevel server
                && server.getEntity(ownerUuid) instanceof GeoRpgMob owner && boss != null && boss.partner().isPresent()) {
            owner.partnerPulled(boss.partner().get().afterPull(), attack.anim());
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

    /** Graus do alvo em relação a {@code baseYaw} (a frente do mob, ou a mira do Eco): positivo à direita. */
    private float bearingOffset(Entity target, float baseYaw) {
        double dx = target.getX() - getX();
        double dz = target.getZ() - getZ();
        if (dx * dx + dz * dz < 1.0E-4) {
            return 0F;
        }
        float toTarget = (float) (Mth.atan2(dz, dx) * Mth.RAD_TO_DEG) - 90F;
        return Mth.degreesDifference(baseYaw, toTarget);
    }

    /** O yaw (graus, como o do mob) de quem olha daqui para {@code p}. */
    private float yawTo(Vec3 p) {
        double dx = p.x - getX();
        double dz = p.z - getZ();
        if (dx * dx + dz * dz < 1.0E-4) {
            return getYRot();
        }
        return (float) (Mth.atan2(dz, dx) * Mth.RAD_TO_DEG) - 90F;
    }

    /** Quanto faltou (blocos) para a caixa do golpe tocar a do alvo. */
    private static double reachShort(AABB reach, LivingEntity target) {
        AABB t = target.getHitbox();
        double dx = Math.max(0, Math.max(reach.minX - t.maxX, t.minX - reach.maxX));
        double dz = Math.max(0, Math.max(reach.minZ - t.maxZ, t.minZ - reach.maxZ));
        double dy = Math.max(0, Math.max(reach.minY - t.maxY, t.minY - reach.maxY));
        return Math.sqrt(dx * dx + dz * dz + dy * dy);
    }

    // --- Telemetria e depuração (R0) ---

    /** Chefe ou lacaio de chefe: grava telemetria. */
    public boolean isTracked() {
        return boss != null || ownerUuid != null;
    }

    /** O registro da luta: o do dono, para a sombra e os lacaios; o próprio, para o chefe. */
    public BossTelemetry telemetry() {
        if (ownerUuid != null && level() instanceof ServerLevel server
                && server.getEntity(ownerUuid) instanceof GeoRpgMob owner) {
            return owner.telemetry;
        }
        return telemetry;
    }

    /** "sombra:" (ou o id do lacaio) para o que um lacaio grava no registro do dono. */
    public String telemetryPrefix() {
        if (ownerUuid == null) {
            return "";
        }
        return getMobId() != null && getMobId().getPath().endsWith("shade") ? "sombra:" : getMobId() + ":";
    }

    public void setAiState(String state) {
        aiState = state;
    }

    /** O estado para o modo de depuração: o do corpo (golpe, troca, guarda...) ou o que a IA disse. */
    public String debugState() {
        if (vanishLeft > 0) {
            return "saindo";
        }
        if (stunTicks > 0) {
            return "atordoada";
        }
        if (isDefeated()) {
            return "derrotado";
        }
        if (isTransitioning()) {
            return "troca de fase";
        }
        if (isAttacking() && attack != null) {
            return "golpe " + attack.anim() + " " + attackTicks + "/" + attack.lengthTicks()
                    + (isDashing() ? " (passo)" : "");
        }
        if (guardBrokenTicks > 0) {
            return "guarda quebrada";
        }
        if (guardTicks > 0) {
            return "guarda";
        }
        if (isArcing()) {
            return "salto";
        }
        if (partnerAttacking()) {
            return "esperando a vez";
        }
        return aiState.isEmpty() ? "-" : aiState;
    }

    /** O golpe em curso (servidor; null fora de golpe). */
    public MobAttack currentAttack() {
        return attack;
    }

    public int currentAttackTick() {
        return attackTicks;
    }

    public BossMoveRunner getBossRunner() {
        return bossRunner;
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
        applyPush(getX(), getZ(), getYRot(), victim, hit.knockback(), hit.lift(), hit.push());
    }

    /**
     * O empurrão de um impacto ({@code knockback}, {@code lift}, {@code push}), a partir de um atacante na posição
     * (x, z) olhando para {@code yawDeg}. Estático para o laboratório de combate aplicar o mesmo empurrão nos
     * roteiros do corpo (docs/LAB_COMBATE.md 4.8).
     */
    public static void applyPush(double x, double z, float yawDeg, LivingEntity victim, float knockback, float lift,
                                 String push) {
        if (knockback > 0) {
            float yaw = yawDeg * Mth.DEG_TO_RAD;
            double dx = victim.getX() - x;
            double dz = victim.getZ() - z;
            switch (push) {
                case "out" -> victim.knockback(knockback, -dx, -dz);
                // para o mob, sem passar dele
                case "pull" -> victim.knockback(Math.min(knockback, Math.sqrt(dx * dx + dz * dz) / 6.0), dx, dz);
                case "side" -> {
                    // a direita do mob; a vítima sai para o lado da linha em que ela já está
                    double rx = -Mth.cos(yaw);
                    double rz = -Mth.sin(yaw);
                    double side = dx * rx + dz * rz >= 0 ? 1 : -1;
                    victim.knockback(knockback, -rx * side, -rz * side);
                }
                default -> victim.knockback(knockback, Mth.sin(yaw), -Mth.cos(yaw));
            }
        }
        if (lift > 0) {
            victim.setDeltaMovement(victim.getDeltaMovement().add(0, lift, 0));
        }
        if (knockback > 0 || lift > 0) {
            victim.hurtMarked = true;
        }
    }

    @Override
    public boolean hurt(DamageSource source, float amount) {
        // Trocando de fase: nada passa (menos /kill e o vazio).
        if (!level().isClientSide && isTransitioning() && !source.is(DamageTypeTags.BYPASSES_INVULNERABILITY)) {
            return false;
        }
        // a sombra solta (R4, D2): invulnerável, mas o golpe a empurra, atordoa ou deixa lenta
        if (!level().isClientSide && vanishLeft > 0 && !source.is(DamageTypeTags.BYPASSES_INVULNERABILITY)) {
            return false;                                    // lacaio saindo: o golpe já não muda nada
        }
        if (!level().isClientSide && !source.is(DamageTypeTags.BYPASSES_INVULNERABILITY) && boss != null
                && boss.minion().flatMap(BossKit.Minion::stagger).isPresent()
                && source.getEntity() instanceof Player player && !player.isCreative() && !player.isSpectator()) {
            stagger(source, player, amount, boss.minion().get().stagger().get());
            return false;
        }
        if (!level().isClientSide && !source.is(DamageTypeTags.BYPASSES_INVULNERABILITY) && (isDefeated()
                || boss != null && boss.minion().map(BossKit.Minion::invulnerable).orElse(false))) {
            return false;
        }
        // Guarda do duelista: o golpe comum é aparado; skill ou crítico quebram a guarda.
        if (!level().isClientSide && guardReact(source, amount)) {
            if (!firstParryDone) {
                firstParryDone = true;
                lines.event("first_parry");
            }
            return false;
        }
        if (!level().isClientSide && boss != null && !firstBigHitDone && amount >= getMaxHealth() * 0.06F
                && source.getEntity() instanceof Player) {
            firstBigHitDone = true;
            lines.event("first_big_hit");
        }
        if (!level().isClientSide && guardBrokenTicks > 0 && boss != null && boss.guard().isPresent()) {
            amount *= boss.guard().get().brokenDamageMul();
        }
        // Estátua que apanha acorda (antes do dano, para a animação de despertar vir no lugar da "hurt").
        if (!level().isClientSide && dormant != null && dormant.wakeOnDamage() && amount > 0
                && entityData.get(DATA_DORMANT) && wakeTicksLeft == 0 && surfaceTicksLeft == 0) {
            Player cause = source.getEntity() instanceof Player player ? player : null;
            if (burrow != null && resting && actionTicksLeft > dormant.restAnimTicks() / 2) {
                // mal começou a se enterrar: larga e revida, sem o bote de quem está fundo
                wakeTarget = cause == null ? null : cause.getUUID();
                finishWake();
            } else {
                startWake(cause);
            }
        }
        LivingEntity shellFoe = !level().isClientSide && shellGuard != null && amount > 0 && !isBuried()
                && !source.is(DamageTypeTags.BYPASSES_INVULNERABILITY)
                && source.getEntity() instanceof LivingEntity living && living != this ? living : null;
        if (shellFoe != null) {
            amount = shellAbsorb(shellFoe, amount);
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
        if (hurt && shellFoe != null && isAlive()) {
            countShellHit(shellFoe);
        }
        if (hurt && !level().isClientSide && boss != null && source.getEntity() instanceof Player) {
            telemetry().damageTaken(amount);
        }
        if (hurt && !level().isClientSide && boss != null && boss.duel().isPresent()
                && source.getEntity() instanceof Player) {
            recentHurts.addLast(level().getGameTime());
        }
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
        RawAnimation defaultIdle = RawAnimation.begin().thenLoop(prefix + ".idle");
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
                        // a guarda parada pode mudar com a fase (kit de chefe: "idle_anim")
                        String idleName = entityData.get(DATA_IDLE);
                        RawAnimation idle = ANIM_IDLE.equals(idleName) ? defaultIdle
                                : gaitAnims.computeIfAbsent(idleName, key -> RawAnimation.begin().thenLoop(prefix + "." + key));
                        return state.setAndContinue(idle);
                    }
                    MobDefinition.Gait gait = currentGait();
                    if (gait == null) {
                        return state.setAndContinue(walk);
                    }
                    // a troca de marcha (e de direção) usa a transição do controlador (TRANSITION_TICKS)
                    String anim = gait.anim();
                    return state.setAndContinue(gaitAnims.computeIfAbsent(anim,
                            key -> RawAnimation.begin().thenLoop(prefix + "." + key)));
                })
                .setAnimationSpeedHandler(GeoRpgMob::animationSpeed));

        // Registrado depois do "main": nos ossos que os dois tocam (pálpebras da fase, aro, suportes) é este que vale.
        RawAnimation first = RawAnimation.begin().thenLoop(prefix + ".phase1");
        RawAnimation breaking = RawAnimation.begin().thenPlay(prefix + ".phase_break").thenLoop(prefix + ".phase2");
        RawAnimation second = RawAnimation.begin().thenLoop(prefix + ".phase2");
        Map<Integer, RawAnimation> multi = new HashMap<>();
        controllers.add(new AnimationController<>(this, PHASE_CONTROLLER, TRANSITION_TICKS, state -> {
            int phase = entityData.get(DATA_PHASE);
            if (phase == PHASE_NONE) {
                return PlayState.STOP;
            }
            if (phase >= PHASE_MULTI) {
                // kit de chefe: "phase<n>" em laço; entrando nela, "phase_break<n>" uma vez antes
                return state.setAndContinue(multi.computeIfAbsent(phase, code -> {
                    int shown = (code - PHASE_MULTI) / 2;
                    boolean entering = (code - PHASE_MULTI) % 2 == 1;
                    return entering
                            ? RawAnimation.begin().thenPlay(prefix + ".phase_break" + shown).thenLoop(prefix + ".phase" + shown)
                            : RawAnimation.begin().thenLoop(prefix + ".phase" + shown);
                }));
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
     * Velocidade das animações deste controlador. As ações andam na velocidade da ação do servidor
     * ({@link #DATA_ACTION_RATE}: 1, a armação acelerada, 0 na trava), a mesma da linha do tempo do golpe, para os
     * golpes continuarem batendo com os ticks do JSON. A locomoção, com "gaits", acompanha a velocidade real a cada quadro
     * (o {@link PhasedAnimationController} integra o tempo, então mudar a taxa não faz a animação pular);
     * sem "gaits", usa o walk_anim_speed fixo do JSON.
     */
    private double animationSpeed() {
        if (!entityData.get(DATA_ACTION).isEmpty()) {
            return entityData.get(DATA_ACTION_RATE);
        }
        if (!walkingAnim) {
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
