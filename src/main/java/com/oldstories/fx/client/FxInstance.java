package com.oldstories.fx.client;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.HashSet;
import java.util.IdentityHashMap;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.function.BooleanSupplier;

import javax.annotation.Nullable;

import com.oldstories.entity.SpellZone;
import com.oldstories.fx.FxRandom;

import net.minecraft.client.Minecraft;
import net.minecraft.client.multiplayer.ClientLevel;
import net.minecraft.core.BlockPos;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.SpreadingSnowyDirtBlock;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;

/**
 * Um efeito V2 tocando no cliente (3.1): definição, origem, base (frente, cima, lado), semente, tick de início no
 * relógio do mundo, escala e, opcionalmente, uma entidade que ele segue.
 *
 * <p><b>Relógio.</b> O tempo do efeito é {@code gameTime - start}. Quem entra no alcance no meio do efeito vê o
 * efeito no ponto certo: os ticks que já passaram são tocados de uma vez, com as partículas nascendo
 * envelhecidas (só a janela da vida mais longa; o que já teria morrido não nasce). O atraso de rede desloca o
 * visual no máximo pelo ping.
 *
 * <p><b>Sustentação.</b> Efeito de zona ({@link SpellZone}) é "segurado" enquanto a zona existe, e efeito de
 * status no corpo enquanto o status valer ({@code holder}): o trecho {@code sustain} da definição se repete, cada
 * volta com a semente da volta ({@link #tickSeed()}), e quando quem segura solta, o efeito segue do fim do trecho
 * (saída) até acabar; solto antes do fim do trecho, pula direto para a saída. O relógio absoluto ({@code k}) nunca
 * volta; o tick do
 * efeito que as camadas recebem sai de {@link #effective(long)}. A zona também dá o raio (escala) a cada tick.
 *
 * <p><b>Passos.</b> Se alguma camada usa passos ({@code "shape": {"kind": "steps"}}, som com
 * {@code "trigger": "steps"}, pegadas do decalque), a instância acompanha quem anda dentro do alcance
 * ({@code "steps": {"stride", "reach"}} da definição) e solta um passo a cada passada, alternando o pé. É visual
 * local (cada cliente vê as entidades que tem), não sorteio: não precisa ser igual entre clientes.
 *
 * <p><b>Depuração.</b> {@code loop} recomeça ao fim; {@code slow} (câmera lenta) troca o relógio do mundo por
 * um relógio próprio que anda {@code 1/slow} por tick, e as partículas andam no mesmo passo. Sem zona, o
 * {@code /osfx play} segura a sustentação por {@code hold} ticks.
 */
final class FxInstance {
    /** Janela máxima de "alcançar" o efeito, em ticks. */
    private static final int MAX_CATCH_UP = 200;
    private static final long HELD = Long.MAX_VALUE;

    final FxDefinition def;
    final ClientLevel level;
    final long seed;
    final long start;
    final int owner;
    final boolean loop;
    final float timeScale;
    float scale;
    /** As camadas de som não tocam. */
    boolean mute;

    private Vec3 origin;
    private Vec3 forward;
    private Vec3 side;
    /** A direção com que nasceu (ou a última do projétil), sem achatar no plano. */
    private Vec3 rawForward;
    @Nullable private Vec3 fixedAim;
    private float rate = 1F;
    /** Só inclina num efeito que mira um ponto ({@link #aimAt}). */
    private Vec3 up = new Vec3(0, 1, 0);
    /** O ponto mirado: o osso de alguém. */
    @Nullable private Entity aimEntity;
    private String aimBone = "";
    private Vec3 aimOffset = Vec3.ZERO;
    @Nullable private Vec3 aimPoint;
    private Vec3 aimMoved = Vec3.ZERO;
    /** Em quem chegam as malhas com {@code tether} ({@link #tether}). */
    @Nullable private Entity tethered;
    @Nullable private Entity attached;
    /** Zona que segura este efeito (null = efeito pontual ou de status). */
    @Nullable final SpellZone zone;
    /** Quem segura a sustentação (zona viva, status valendo); null = só o "hold" do /osfx play. */
    @Nullable private final BooleanSupplier holder;
    /** Estado de cada camada nesta instância (malha do decalque, pegadas, som em laço). */
    final Map<FxLayer, Object> state = new IdentityHashMap<>();
    private Vec3 attachOffset = Vec3.ZERO;
    /** Osso do modelo da entidade seguida (R5: rastro da espada), ou null; o ponto no espaço do osso, em pixels. */
    @Nullable private String bone;
    /** Preso ao corpo, mas em cima da cabeça dele ({@code BoneAnchors.headShift}): o tornadinho do Atordoado. */
    private boolean overHead;
    private Vec3 boneOffset = Vec3.ZERO;
    /** Quanto a origem andou no último tick do cliente (mundo): projétil, zona que anda. */
    private Vec3 moved = Vec3.ZERO;
    private final Vec3[] sources;
    private Vec3[] localSources;
    /** O caminho dado quadro a quadro por quem pediu o efeito (camada {@code sheet}), no mundo. */
    @Nullable private List<Vec3> livePath;

    /** Próximo tick absoluto a tocar, e o relógio (em ticks absolutos do efeito). */
    private long next;
    private double clock;
    /** Tick absoluto em que a sustentação foi solta ({@link #HELD} = ainda segurada). */
    private long releaseAt;
    private long tickSeed;
    private boolean finished;
    private float quality = 1F;
    /** Último tick do efeito tocado (as camadas desenhadas usam com o tick parcial). */
    private int lastTick = -1;

    /** Passos deste tick: posição (mundo), direção do movimento (rad, no plano), pé esquerdo? */
    record Step(Vec3 pos, float yaw, boolean left) {}

    @Nullable private float[] groundColor;
    @Nullable private BlockPos groundAt;

    private final Map<Integer, double[]> walkers = new HashMap<>();
    private List<Step> steps = List.of();
    private Vec3[] localSteps = new Vec3[0];
    /** Onde os raios tocaram no último tick tocado (local; camada {@code bolt}, forma {@code strikes}). */
    private final List<Vec3> strikes = new ArrayList<>();
    private Vec3[] localStrikes = new Vec3[0];
    private final List<Vec3> roots = new ArrayList<>();
    private Vec3[] localRoots = new Vec3[0];

    FxInstance(FxDefinition def, ClientLevel level, Vec3 origin, Vec3 forward, long seed, long start, float radius,
               @Nullable Entity attached, int owner, List<Vec3> sources, boolean loop, float slow,
               @Nullable BooleanSupplier holder) {
        this.def = def;
        this.level = level;
        this.seed = seed;
        this.tickSeed = seed;
        this.start = start;
        this.scale = radius > 0 ? radius / def.radius : 1F;
        this.owner = owner;
        this.loop = loop;
        this.timeScale = slow > 1 ? 1F / slow : 1F;
        this.origin = origin;
        Vec3 flat = new Vec3(forward.x, 0, forward.z);
        this.forward = flat.lengthSqr() < 1.0E-6 ? new Vec3(1, 0, 0) : flat.normalize();
        this.side = new Vec3(-this.forward.z, 0, this.forward.x);
        this.rawForward = forward.lengthSqr() < 1.0E-8 ? this.forward : forward.normalize();
        this.attached = attached;
        this.zone = attached instanceof SpellZone z ? z : null;
        this.holder = holder != null ? holder : zone != null ? () -> !zone.isRemoved() : null;
        if (attached != null) {
            attachOffset = origin.subtract(attached.position());
        }
        this.sources = sources.toArray(Vec3[]::new);
        this.localSources = computeLocalSources();
        // Zona ou status: segurado até soltar. Pontual com sustentação (/osfx play): segurado por "hold" ticks.
        this.releaseAt = this.holder != null ? HELD : (def.sustains() ? def.sustainTo + def.hold : 0);
        //  começa "adiantado" se o pacote chegou depois do início (ou se o jogador entrou no alcance agora)
        long elapsed = level.getGameTime() - start;
        if (!usesOwnClock() && elapsed > 0) {
            this.next = Math.max(0, elapsed - Math.min(MAX_CATCH_UP, def.tail));
        }
        this.clock = usesOwnClock() ? 0 : elapsed;
    }

    private boolean usesOwnClock() {
        return loop || timeScale < 1F;
    }

    /** Ticks do efeito por tick de jogo, contados do começo; pedido antes do primeiro tick. */
    void rate(float rate) {
        if (rate > 0F && rate != 1F && !usesOwnClock()) {
            this.rate = rate;
            this.clock = elapsed();
            this.next = 0;
        }
    }

    /** O relógio do efeito pelo relógio do mundo. */
    private double elapsed() {
        return (level.getGameTime() - start) * (double) rate;
    }

    /** Fixa para onde apontam as malhas com {@code aim}. */
    void aimAlong(Vec3 direction) {
        fixedAim = direction.lengthSqr() > 1.0E-8 ? direction.normalize() : null;
    }

    /**
     * Para onde apontam as malhas com {@code aim}, no mundo: a direção fixada; senão a velocidade do projétil, o olhar de quem
     * o efeito segue ou, solto, a direção com que ele nasceu.
     */
    Vec3 aim(float partialTick) {
        if (fixedAim != null) {
            return fixedAim;
        }
        if (attached instanceof LivingEntity living) {
            return living.getViewVector(partialTick);
        }
        if (attached != null && attached.getDeltaMovement().lengthSqr() > 1.0E-6) {
            rawForward = attached.getDeltaMovement().normalize();       // parado no acerto: fica no último rumo
        }
        return rawForward;
    }

    Vec3 origin() {
        return origin;
    }

    Vec3 forwardDir() {
        return forward;
    }

    /**
     * Quanto a origem andou no último tick do cliente (mundo). Partícula com {@code along_path} nasce repartida nesse
     * segmento (sem buracos atrás de um projétil rápido); {@code inherit} soma uma parte dele à velocidade.
     */
    Vec3 moved() {
        return moved;
    }

    float quality() {
        return quality;
    }

    boolean finished() {
        return finished;
    }

    /** Soltar agora (pacote do servidor): a sustentação acaba e o efeito segue para a saída. */
    void release() {
        long now = Math.max(0, (long) Math.floor(usesOwnClock() ? clock : elapsed()));
        releaseAt = Math.min(releaseAt, now);
    }

    /** Parar agora: nada mais nasce nem é desenhado (as partículas já soltas terminam a vida). */
    void stop() {
        finished = true;
    }

    /** Leva um efeito solto (sem entidade) para outro ponto e o vira: o arco da mira do Arremesso. */
    void moveTo(Vec3 to, Vec3 facing) {
        Vec3 flat = new Vec3(facing.x, 0, facing.z);
        if (flat.lengthSqr() >= 1.0E-6) {
            forward = flat.normalize();
            side = new Vec3(-forward.z, 0, forward.x);
        }
        origin = to;
    }

    /** Troca o caminho que a camada {@code sheet} segue (o risco crescendo). */
    void setPath(List<Vec3> path) {
        livePath = path;
    }

    /** O caminho da camada {@code sheet}, no mundo: o vivo, ou os pontos do pacote; null = nenhum (a reta pela frente). */
    @Nullable
    List<Vec3> path() {
        return livePath != null ? livePath : sources.length >= 2 ? List.of(sources) : null;
    }

    /** Ainda segurado (zona viva, status valendo)? Falso também para efeito pontual. */
    boolean held() {
        return releaseAt == HELD;
    }

    Vec3[] localSources() {
        return localSources;
    }

    /** Passos deste tick (só no primeiro tick tocado do quadro). */
    List<Step> steps() {
        return steps;
    }

    Vec3[] localSteps() {
        return localSteps;
    }

    /**
     * Pontos (locais) onde os raios visíveis tocaram no tick tocado agora. As camadas {@code bolt} acrescentam durante
     * o tick, na ordem da lista; quem vem depois na lista (partícula {@code strikes}, luz em {@code strikes}) lê.
     */
    Vec3[] localStrikes() {
        return localStrikes;
    }

    /** De onde saíram os raios que tocaram neste tick (o primeiro ponto; strike: na nuvem). */
    Vec3[] localRoots() {
        return localRoots;
    }

    void addRoot(Vec3 local) {
        roots.add(local);
        localRoots = roots.toArray(Vec3[]::new);
    }

    void addStrike(Vec3 local) {
        strikes.add(local);
        localStrikes = strikes.toArray(Vec3[]::new);
    }

    /** Tick do efeito para as camadas desenhadas: o último tocado mais o tick parcial (-1 = nada tocado ainda). */
    float renderTick(float partialTick) {
        if (rate != 1F && lastTick >= 0) {
            return (float) (lastTick + clock - Math.floor(clock)) + partialTick * rate;
        }
        return lastTick < 0 ? -1 : lastTick + (usesOwnClock() ? 0 : partialTick);
    }

    /** Relógio contínuo em ticks (rolagem de textura): não volta na sustentação. */
    double renderClock(float partialTick) {
        return clock + (usesOwnClock() ? 0 : partialTick * rate);
    }

    @Nullable
    Entity attached() {
        return attached;
    }

    /** Preso a um rebite do escudo: as luzes dele saem com o item na mão ({@link FxClient#renderInHand}). */
    boolean inHand() {
        return bone != null && bone.startsWith(com.oldstories.combat.melee.BoneFx.RIVET);
    }

    /** O efeito é do próprio corpo de quem olha (preso a ele, ou dele e solto), em primeira pessoa. */
    boolean throughOwnEyes() {
        return ownBody() && net.minecraft.client.Minecraft.getInstance().options.getCameraType().isFirstPerson();
    }

    /** O efeito é do corpo de quem olha (preso a ele, ou dele e solto), em qualquer câmera. */
    boolean ownBody() {
        Entity eyes = net.minecraft.client.Minecraft.getInstance().getCameraEntity();
        return eyes != null && (attached != null ? attached == eyes : owner == eyes.getId());
    }

    /** Segue a cabeça de quem o efeito está preso, onde ela estiver (visual de estado com "head"). */
    void followHead() {
        overHead = attached != null;
    }

    private Vec3 headShift(float partialTick) {
        return overHead ? com.oldstories.client.render.BoneAnchors.headShift(attached, partialTick) : Vec3.ZERO;
    }

    /**
     * Prende a instância a um osso do modelo da entidade seguida (pacote com "bone"): a origem passa a ser o ponto
     * {@code offsetPx} do osso, quadro a quadro. Enquanto o osso não foi desenhado, fica nos pés da entidade.
     */
    void attachBone(String bone, Vec3 offsetPx) {
        if (attached == null || bone == null || bone.isEmpty()) {
            return;
        }
        this.bone = bone;
        this.boneOffset = offsetPx;
        com.oldstories.client.render.BoneAnchors.want(attached.getId(), bone);
        followEntity();
    }

    /**
     * Um efeito solto que voa até o ponto {@code offsetPx} do osso {@code bone} de {@code target} (a Lâmina Faminta: do mob à
     * arma): a frente aponta para lá, inclinação inclusive, e a escala é a distância. Sem o osso (arma guardada), vale
     * {@code fallback}. Durante o voo a base e a escala seguem o ponto, quadro a quadro, e {@link #aimMoved()} diz quanto ele
     * andou no tick.
     */
    void aimAt(Entity target, String bone, Vec3 offsetPx, Vec3 fallback) {
        this.aimEntity = target;
        this.aimBone = bone;
        this.aimOffset = offsetPx;
        this.aimPoint = com.oldstories.client.render.BoneAnchors.world(target, bone, offsetPx, 1F);
        pointTo(aimPoint == null ? fallback : aimPoint.subtract(origin), aimPoint != null);
    }

    private void pointTo(Vec3 to, boolean reach) {
        if (to.lengthSqr() < 1.0E-6) {
            return;
        }
        if (reach) {
            scale = (float) Math.max(0.5, to.length()) / def.radius;
        }
        forward = to.normalize();
        Vec3 flat = new Vec3(-forward.z, 0, forward.x);
        side = flat.lengthSqr() < 1.0E-6 ? new Vec3(0, 0, 1) : flat.normalize();
        up = side.cross(forward);
    }

    void tetherTo(@Nullable Entity target) {
        tethered = target;
    }

    /** Da origem até quem a corda prende ({@code at} = fração da altura dele), no mundo; null = ninguém (ou já sumiu). */
    @Nullable
    Vec3 tether(float partialTick, float at) {
        if (tethered == null && sources.length >= 2) {      // efeito de linha inteira: até o último ponto do pacote
            Vec3 line = sources[sources.length - 1].subtract(renderOrigin(partialTick));
            return line.lengthSqr() < 1.0E-4 ? null : line;
        }
        if (tethered == null || tethered.isRemoved()) {
            return null;
        }
        Vec3 to = tethered.getPosition(partialTick).add(0, tethered.getBbHeight() * at, 0)
                .subtract(renderOrigin(partialTick));
        return to.lengthSqr() < 1.0E-4 ? null : to;
    }

    boolean aims() {
        return aimEntity != null;
    }

    /** Quanto o ponto mirado andou no último tick do cliente. */
    Vec3 aimMoved() {
        return aimMoved;
    }

    private void followAim() {
        Vec3 now = aimEntity == null || aimEntity.isRemoved() ? null
                : com.oldstories.client.render.BoneAnchors.world(aimEntity, aimBone, aimOffset, 1F);
        aimMoved = now == null || aimPoint == null ? Vec3.ZERO : now.subtract(aimPoint);
        aimPoint = now;
        if (now != null) {
            pointTo(now.subtract(origin), true);
        }
    }

    /** Neste instante: o efeito com {@code turn} vira a frente para a do corpo da entidade seguida; o que mira, para o ponto. */
    void face(float partialTick) {
        if (aimEntity != null && !aimEntity.isRemoved()) {
            Vec3 at = com.oldstories.client.render.BoneAnchors.world(aimEntity, aimBone, aimOffset, partialTick);
            if (at != null) {
                pointTo(at.subtract(origin), true);
            }
        }
        if (!def.turn || !(attached instanceof LivingEntity body)) {
            return;
        }
        float yaw = net.minecraft.util.Mth.rotLerp(partialTick, body.yBodyRotO, body.yBodyRot);
        forward = Vec3.directionFromRotation(0F, yaw);
        side = new Vec3(-forward.z, 0, forward.x);
    }

    /** O osso seguido (camada {@code blade}) ou null. */
    @Nullable
    String bone() {
        return attached == null || attached.isRemoved() ? null : bone;
    }

    /** O ponto no espaço do osso (pixels), a ponta da lâmina na camada {@code blade}. */
    Vec3 boneOffset() {
        return boneOffset;
    }

    /** Origem no quadro: a da entidade seguida interpolada pelo tick parcial (zona que anda desliza sem degrau). */
    Vec3 renderOrigin(float partialTick) {
        if (attached == null || attached.isRemoved()) {
            return origin;
        }
        if (bone != null) {
            Vec3 at = com.oldstories.client.render.BoneAnchors.world(attached, bone, boneOffset.scale(def.boneAt), partialTick);
            if (at != null) {
                return at;
            }
        }
        return attached.getPosition(partialTick).add(attachOffset).add(headShift(partialTick));
    }

    /**
     * Cor do chão embaixo da origem (sRGB 0..1), para partículas com {@code ground_tint}: a cor de mapa do primeiro
     * bloco com colisão de {@code origem + 1} a {@code origem - 4}. Grama e micélio contam como terra (a poeira que
     * sobe de um campo é marrom, não verde). Sem chão, branco (a camada fica com a própria cor). Relida a cada
     * tick só se a instância andou de bloco.
     */
    float[] groundColor() {
        BlockPos at = BlockPos.containing(origin);
        if (groundColor == null || !at.equals(groundAt)) {
            groundAt = at;
            groundColor = new float[] {1, 1, 1};
            BlockPos.MutableBlockPos pos = new BlockPos.MutableBlockPos();
            for (int dy = 1; dy >= -4; dy--) {
                pos.set(at.getX(), at.getY() + dy, at.getZ());
                BlockState state = level.getBlockState(pos);
                if (state.isAir() || state.getCollisionShape(level, pos).isEmpty()) {
                    continue;
                }
                if (state.getBlock() instanceof SpreadingSnowyDirtBlock) {
                    state = Blocks.DIRT.defaultBlockState();
                }
                int col = state.getMapColor(level, pos).col;
                if (col != 0) {
                    groundColor = new float[] {(col >> 16 & 0xFF) / 255F, (col >> 8 & 0xFF) / 255F, (col & 0xFF) / 255F};
                }
                break;
            }
        }
        return groundColor;
    }

    /** Semente do tick que as camadas estão tocando: a da instância, misturada com a volta da sustentação. */
    long tickSeed() {
        return tickSeed;
    }

    /** Um ponto da pele da entidade seguida (forma {@code body}); sem entidade, a caixa de um jogador na origem. */
    @Nullable
    com.oldstories.client.render.BodySkin.Skin bodyPoint(FxRandom rnd, float top) {
        if (attached != null && !attached.isRemoved()) {
            return com.oldstories.client.render.BodySkin.point(attached, rnd, top);
        }
        var skin = com.oldstories.client.render.BodySkin.box(0.6, 1.8, rnd.nextDouble(), rnd.nextDouble(),
                rnd.nextDouble(), top);
        return new com.oldstories.client.render.BodySkin.Skin(origin.add(skin.pos()), skin.normal());
    }

    /** Tamanho do corpo seguido, 1 = jogador. */
    float bodyScale() {
        return attached == null || attached.isRemoved() ? 1F : com.oldstories.client.render.BodySkin.scale(attached);
    }

    /** (frente, cima, lado) local para o mundo, a partir da origem. */
    Vec3 toWorld(Vec3 local) {
        return origin.add(toWorldDir(local));
    }

    Vec3 toWorldDir(Vec3 local) {
        return new Vec3(forward.x * local.x + up.x * local.y + side.x * local.z,
                forward.y * local.x + up.y * local.y + side.y * local.z,
                forward.z * local.x + up.z * local.y + side.z * local.z);
    }

    private Vec3 toLocal(Vec3 world) {
        return toLocalDir(world.subtract(origin));
    }

    Vec3 toLocalDir(Vec3 d) {
        return new Vec3(d.dot(forward), d.dot(up), d.dot(side));
    }

    private Vec3[] computeLocalSources() {
        Vec3[] out = new Vec3[sources.length];
        for (int i = 0; i < sources.length; i++) {
            out[i] = toLocal(sources[i]);
        }
        return out;
    }

    void spawn(FxParticle particle) {
        Minecraft.getInstance().particleEngine.add(particle);
    }

    /**
     * Tick absoluto {@code k} → {tick do efeito, volta da sustentação}. Espelho em {@code art/forge/fx/v2/sim.py}.
     */
    private long[] effective(long k) {
        if (!def.sustains()) {
            return new long[] {k, 0};
        }
        long a = def.sustainFrom;
        long b = def.sustainTo;
        if (k < b) {
            //  solto antes do fim do trecho (conjuração encurtada): pula para a saída
            return k < releaseAt ? new long[] {k, 0} : new long[] {b + (k - releaseAt), 0};
        }
        long r = Math.max(releaseAt, b);
        if (k < r) {
            long span = b - a;
            return new long[] {a + (k - a) % span, (k - a) / span};
        }
        return new long[] {b + (k - r), 0};
    }

    /** Um tick do cliente: segue a entidade, avança o relógio e toca os ticks que ele cruzou. */
    void tick() {
        if (finished) {
            return;
        }
        Vec3 before = origin;
        followEntity();
        face(1F);
        if (aimEntity != null) {
            followAim();
        }
        moved = origin.subtract(before);
        if (releaseAt == HELD && holder != null && !holder.getAsBoolean()) {
            releaseAt = Math.max(0, (long) Math.floor(usesOwnClock() ? clock : elapsed()));
        }
        quality = FxSettings.instanceQuality(this);
        if (def.usesSteps) {
            trackSteps();
        }
        clock = usesOwnClock() ? clock + timeScale : elapsed();
        long now = (long) Math.floor(clock);
        while (next <= now) {
            long[] e = effective(next);
            if (e[0] >= def.length) {
                if (releaseAt == HELD) {
                    // Zona viva sem trecho de sustentação: o efeito já tocou inteiro; espera a zona sumir.
                    next = now + 1;
                    return;
                }
                if (e[0] < def.length + def.drawnTail) {
                    // Camadas desenhadas com cauda (destroços no ar): o relógio anda, nada nasce.
                    lastTick = (int) e[0];
                    next++;
                    continue;
                }
                if (loop) {
                    clock -= next;
                    now -= next;
                    next = 0;
                    continue;
                }
                finished = true;
                return;
            }
            tickSeed = e[1] == 0 ? seed : seed ^ FxRandom.mix(e[1]);
            strikes.clear();
            localStrikes = new Vec3[0];
            roots.clear();
            localRoots = new Vec3[0];
            int late = (int) Math.min(Integer.MAX_VALUE, now - next);
            for (FxLayer layer : def.layers) {
                if (FxDebug.enabled) {
                    long t0 = System.nanoTime();
                    layer.tick(this, (int) e[0], late);
                    FxDebug.layerTick(this, layer, System.nanoTime() - t0);
                } else {
                    layer.tick(this, (int) e[0], late);
                }
            }
            lastTick = (int) e[0];
            if (!steps.isEmpty()) {
                //  passos valem uma vez: num quadro que toca vários ticks de uma vez (atraso), só o primeiro os vê
                steps = List.of();
                localSteps = new Vec3[0];
            }
            next++;
        }
    }

    private void followEntity() {
        if (attached == null) {
            return;
        }
        if (attached.isRemoved()) {
            attached = null;
            if (releaseAt == HELD) {
                // A zona (ou quem tem o status) sumiu: a saída começa agora.
                releaseAt = Math.max(0, (long) Math.floor(usesOwnClock() ? clock : elapsed()));
            }
            return;
        }
        Vec3 onBone = bone == null ? null
                : com.oldstories.client.render.BoneAnchors.world(attached, bone, boneOffset.scale(def.boneAt), 1F);
        origin = onBone != null ? onBone : attached.position().add(attachOffset).add(headShift(1F));
        if (zone != null && zone.getRadius() > 0) {
            scale = zone.getRadius() / def.radius;
        }
        if (sources.length > 0) {
            localSources = computeLocalSources();
        }
    }

    /** Quem anda dentro do alcance: um passo a cada passada (ver o javadoc da classe). */
    private void trackSteps() {
        double reach = def.radius * scale * def.stepReach;
        AABB box = new AABB(origin.x - reach, origin.y - 2, origin.z - reach, origin.x + reach, origin.y + 3,
                origin.z + reach);
        List<Step> out = new ArrayList<>();
        Set<Integer> seen = new HashSet<>();
        for (LivingEntity e : level.getEntitiesOfClass(LivingEntity.class, box,
                e -> e.isAlive() && !e.isSpectator())) {
            double dx = e.getX() - origin.x;
            double dz = e.getZ() - origin.z;
            if (dx * dx + dz * dz > reach * reach) {
                continue;
            }
            seen.add(e.getId());
            double[] w = walkers.get(e.getId());
            if (w == null) {
                walkers.put(e.getId(), new double[] {e.getX(), e.getZ(), 0, 0});
                continue;
            }
            double mx = e.getX() - w[0];
            double mz = e.getZ() - w[1];
            w[0] = e.getX();
            w[1] = e.getZ();
            double moved = Math.sqrt(mx * mx + mz * mz);
            if (!e.onGround() || moved > 2 || moved < 1.0E-3) {
                continue;
            }
            double size = Math.max(0.6, Math.min(2.5, e.getBbWidth() / 0.6));
            w[2] += moved;
            if (w[2] < def.stepStride * size) {
                continue;
            }
            w[2] = 0;
            w[3] = 1 - w[3];
            boolean left = w[3] > 0.5;
            double foot = (left ? 1 : -1) * 0.13 * size;
            double nx = -mz / moved;
            double nz = mx / moved;
            out.add(new Step(new Vec3(e.getX() + nx * foot, e.getY(), e.getZ() + nz * foot),
                    (float) Math.atan2(mz, mx), left));
        }
        walkers.keySet().retainAll(seen);
        steps = out;
        localSteps = new Vec3[out.size()];
        for (int i = 0; i < out.size(); i++) {
            localSteps[i] = toLocal(out.get(i).pos());
        }
    }
}
