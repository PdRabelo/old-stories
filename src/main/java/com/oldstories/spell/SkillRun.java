package com.oldstories.spell;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.function.Consumer;

import javax.annotation.Nullable;

import com.oldstories.entity.SpellZone;
import com.oldstories.fx.FxNet;
import com.oldstories.fx.FxRandom;

import net.minecraft.core.BlockPos;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.level.ClipContext;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;

/**
 * Uma skill V2 acontecendo no servidor: a linha do tempo (fases e eventos), o ponto-alvo, a zona e a cadência de
 * acertos por alvo. Avançada uma vez por tick do servidor por {@link SkillRuns}.
 *
 * <p><b>Conjuração.</b> Quem controla o fim da conjuração é o conjurador (o jogador tem barra, lentidão,
 * interrupção e AGI no {@code SkillManager}): ele chama {@link #release()} ou {@link #cancel()}. Com
 * {@code autoRelease} (comando de teste, futuros mobs) a própria linha do tempo solta no fim da conjuração.
 *
 * <p><b>Tempos.</b> Os ticks de cada fase contam do começo dela. A semente da skill é sorteada uma vez; zonas e
 * movimento errante derivam dela, então todos os clientes desenham a mesma zona no mesmo lugar.
 */
public final class SkillRun {
    /** Conjuração esquecida (o controlador sumiu sem soltar nem cancelar): cancela depois disto. */
    private static final int CAST_GRACE_TICKS = 40;
    /** Projétil que nunca caiu (saiu do mundo carregado): a skill acaba depois disto. */
    private static final int FLIGHT_GRACE_TICKS = 120;
    /** Até esta altura do chão, o que o projétil acerta (o peito de um mob) conta como queda no chão. */
    private static final double LAND_DROP = 2.5;

    private final Caster caster;
    private final ResourceLocation skillId;
    private final SkillTimeline.Spec spec;
    private final ServerLevel level;
    private Vec3 target;
    private Vec3 forward;
    /** Ponto dado por quem começou a skill (reação): não segue a mira. */
    private final boolean fixed;
    /** Onde o projétil caiu, à espera do próximo tick da skill (null = ainda no ar). */
    @Nullable private Vec3 landing;
    /** Caiu no chão? Estouro no ar (mob voando) não deixa zona. */
    private boolean grounded = true;
    private final float radius;
    private final long seed;
    private final int castLength;
    private final boolean autoRelease;

    /** null = a linha do tempo acabou (só falta a zona com tempo próprio terminar). */
    @Nullable private SpellPhase phase = SpellPhase.CAST;
    private int phaseTick;
    private boolean released;
    /** Efeito da conjuração preso ao conjurador (solto quando a conjuração acaba, parado se for interrompida). */
    @Nullable private ResourceLocation castFx;
    /** Os do leque ("yaw" num "fx" preso ao conjurador, na conjuração): acabam junto com o {@link #castFx}. */
    private final java.util.Set<ResourceLocation> castExtras = new java.util.LinkedHashSet<>();
    private boolean finished;

    @Nullable private SpellZone telegraph;
    @Nullable private SpellZone zone;
    /** Tick do mundo em que a zona some (-1 = quando a fase em que nasceu acabar). */
    private long zoneEnd = -1;
    @Nullable private SpellPhase zonePhase;
    private int zoneCount;
    private int projectileCount;
    @Nullable private SpellActions.MoveZone motion;
    private double heading;
    /** As outras zonas do leque ("fan"): nascem e acabam com a principal, cada uma com a própria direção. */
    private final List<Branch> branches = new ArrayList<>();

    /** Conjuração de segurar, em quantos ticks enche e a carga com que saiu (1 = cheia). */
    @Nullable private final CastCharge chargeSpec;
    private final int fullTicks;
    private float charge = 1F;
    /** O alvo que levou a reação, para a forma {@code subject}. */
    @Nullable private LivingEntity subject;
    /** Marcas levantadas por eventos ("if" da linha do tempo). */
    private final java.util.Set<String> marks = new java.util.HashSet<>();

    /** Uma zona do leque além da principal. */
    private static final class Branch {
        final SpellZone zone;
        final Vec3 forward;
        @Nullable SpellActions.MoveZone motion;
        double heading;

        Branch(SpellZone zone, Vec3 forward) {
            this.zone = zone;
            this.forward = forward;
            this.heading = Math.atan2(forward.z, forward.x);
        }
    }

    /** Um cilindro que um evento alcança e a direção dele. */
    record Reach(Vec3 center, float radius, Vec3 forward) {}

    /** Último acerto de cada (evento, alvo), para o "hit_interval". */
    private final Map<Long, Long> lastHit = new HashMap<>();
    /** O que uma ação guarda entre um tick e outro desta skill (o risco, as setas), pela própria ação. */
    private final Map<SpellAction, Object> memory = new java.util.IdentityHashMap<>();

    /** @param fixedTarget ponto-alvo dado (reação no lugar do alvo); null = o da mira do conjurador */
    SkillRun(Caster caster, ResourceLocation skillId, SkillTimeline.Spec spec, int castLength, boolean autoRelease,
             @Nullable Vec3 fixedTarget) {
        this.caster = caster;
        this.skillId = skillId;
        this.spec = spec;
        this.level = caster.level();
        this.chargeSpec = spec.phases().cast().charge().orElse(null);
        this.fullTicks = Math.max(0, castLength);
        //  de segurar: a conjuração vai até a tecla soltar; quem não segura tecla solta cheia
        this.castLength = chargeSpec == null || autoRelease ? fullTicks : fullTicks + chargeSpec.holdTicks();
        this.autoRelease = autoRelease;
        this.fixed = fixedTarget != null;
        aim(fixedTarget != null ? fixedTarget : resolveTarget(spec.target()));
        this.radius = spec.target().radius();
        this.seed = level.getRandom().nextLong();
    }

    /** Trava o alvo e a direção da skill na mira de agora. */
    private void aim(Vec3 point) {
        Vec3 look = caster.lookDirection();
        Vec3 flat = new Vec3(look.x, 0, look.z);
        forward = flat.lengthSqr() < 1.0E-6 ? new Vec3(1, 0, 0) : flat.normalize();
        heading = Math.atan2(forward.z, forward.x);
        target = point;
    }

    // --- Acesso (eventos) ---

    public Caster caster() {
        return caster;
    }

    public ServerLevel level() {
        return level;
    }

    public ResourceLocation skillId() {
        return skillId;
    }

    /**
     * O ponto-alvo, que a telegrafia mostra: fixado no começo da conjuração ou, com {@code "lock": "release"}, na saída. Na
     * fase {@code land}, o ponto onde o projétil caiu.
     */
    public Vec3 target() {
        return target;
    }

    /** Direção da skill no plano (a da mira quando ela travou). */
    public Vec3 forward() {
        return forward;
    }

    /** Semente do visual do próximo projétil desta skill (um por tiro: cada um com o seu desenho). */
    public long projectileSeed() {
        return FxRandom.of(seed, FxRandom.hash("projectile"), projectileCount++).nextLong();
    }

    @Nullable
    public SpellZone zone() {
        return zone;
    }

    public boolean finished() {
        return finished;
    }

    public boolean casting() {
        return phase == SpellPhase.CAST && !released;
    }

    /** A conjuração desta skill pode ser interrompida por dano? */
    public boolean interruptible() {
        return spec.phases().cast().interruptible();
    }

    // --- Carga, marcas e alvo da reação ---

    /** Sai com esta carga (0 = o mínimo, 1 = cheia). */
    public void release(float charge) {
        if (!finished && !released) {
            this.charge = net.minecraft.util.Mth.clamp(charge, 0F, 1F);
            release();
        }
    }

    private float charged(java.util.function.ToDoubleFunction<CastCharge> least) {
        return chargeSpec == null ? 1F : (float) net.minecraft.util.Mth.lerp(charge, least.applyAsDouble(chargeSpec), 1.0);
    }

    /** Multiplica todo dano desta skill (1 sem carga). */
    public float power() {
        return charged(CastCharge::power);
    }

    /** Multiplica o alcance do projétil. */
    float rangeScale() {
        return charged(CastCharge::range);
    }

    /** Raio dos efeitos do projétil pela carga; 0 = o de projeto (skill sem carga). */
    float fxScale() {
        return chargeSpec == null ? 0F : charged(CastCharge::scale);
    }

    /** Saiu cheia? Skill sem carga sai sempre cheia. */
    boolean fullCharge() {
        return charge >= 1F;
    }

    void setSubject(@Nullable LivingEntity subject) {
        this.subject = subject;
        if (subject != null) {
            //  a frente é a de quem lançou para o alvo, e o porte dele é uma marca ("if": "large")
            marks.add(com.oldstories.combat.melee.WeaponEffects.sizeOf(subject));
            Vec3 d = subject.position().subtract(caster.entity().position()).multiply(1, 0, 1);
            if (d.lengthSqr() > 1.0E-4) {
                forward = d.normalize();
            }
        }
    }

    void remember(SpellAction action, Object state) {
        memory.put(action, state);
    }

    @Nullable
    Object recall(SpellAction action) {
        return memory.get(action);
    }

    /** Este efeito preso ao conjurador acaba com a conjuração. */
    void holdWithCast(ResourceLocation fx) {
        if (casting()) {
            castExtras.add(fx);
        }
    }

    boolean marked(String mark) {
        return marks.contains(mark);
    }

    void mark(String mark) {
        marks.add(mark);
    }

    // --- Controle ---

    private boolean locksOnRelease() {
        return spec.target().lock() == SkillTimeline.Lock.RELEASE;
    }

    private void showTelegraph() {
        spec.telegraph().ifPresent(t -> telegraph = SpellZone.spawn(level, target, forward, t.fx(), radius,
                FxRandom.of(seed, FxRandom.hash("telegraph")).nextLong(), caster.entity()));
    }

    /**
     * O projétil desta skill caiu em {@code point}. Só guarda: a fase {@code land} começa no tick da skill, que roda
     * depois das entidades do mesmo tick do servidor.
     */
    public void land(Vec3 point) {
        if (!finished && phase == SpellPhase.ACTIVE && landing == null) {
            landing = point;
        }
    }

    /** Quem recebe a queda do projétil, ou null se a skill não tem fase {@code land}. */
    @Nullable
    public Consumer<Vec3> landingListener() {
        return spec.phases().lands() ? this::land : null;
    }

    private void enterLand() {
        BlockHitResult down = level.clip(new ClipContext(landing.add(0, 0.25, 0), landing.add(0, -LAND_DROP, 0),
                ClipContext.Block.COLLIDER, ClipContext.Fluid.NONE, caster.entity()));
        grounded = down.getType() != HitResult.Type.MISS;
        target = grounded ? down.getLocation() : landing;
        discardTelegraph();
        enterPhase(SpellPhase.LAND);
    }

    /** Começo: telegrafia e efeito de conjuração. Chamado por {@link SkillRuns#start}. */
    void begin() {
        if (!locksOnRelease()) {
            showTelegraph();
        }
        enterPhase(SpellPhase.CAST);
        for (TimelineEvent event : spec.events()) {
            event.action().prepare(this, castLength);
        }
    }

    /** A carga encheu e a tecla continua apertada: o efeito cheio toma o lugar do de carregar. */
    private void showFullCharge() {
        chargeSpec.fxFull().ifPresent(fx -> {
            releaseCastFx(true);
            playFx(fx, SkillTimeline.Anchor.CASTER, true, -1F);
            castFx = fx;
        });
    }

    /** O brilho da conjuração no conjurador: solta (saída) quando ela acaba, para quando é interrompida. */
    private void releaseCastFx(boolean stop) {
        castExtras.forEach(fx -> FxNet.release(caster.entity(), fx, stop));
        castExtras.clear();
        if (castFx != null) {
            FxNet.release(caster.entity(), castFx, stop);
            castFx = null;
        }
    }

    /** Fim da conjuração: a skill sai (o custo já foi pago por quem chamou). */
    public void release() {
        if (finished || released) {
            return;
        }
        released = true;
        discardTelegraph();
        releaseCastFx(chargeSpec != null);              // a lança some da mão no tick em que voa
        if (locksOnRelease()) {
            if (!fixed) {
                aim(resolveTarget(spec.target()));
            }
            showTelegraph();
        }
        enterPhase(SpellPhase.ACTIVE);
    }

    /** Conjuração interrompida: nada de jogo acontece; telegrafia e zona somem. */
    public void cancel() {
        if (finished) {
            return;
        }
        discardTelegraph();
        releaseCastFx(true);
        discardZone();
        phase = null;
        finished = true;
        if (!released) {
            for (TimelineEvent event : spec.events()) {
                event.action().canceled(this);
            }
        }
    }

    private void enterPhase(SpellPhase next) {
        if (hasZone() && zonePhase != null && zoneEnd < 0) {
            discardZone();
        }
        phase = next;
        phaseTick = 0;
        SkillTimeline.Phase def = spec.phases().get(next);
        SkillTimeline.Anchor defaultAnchor = next == SpellPhase.CAST ? SkillTimeline.Anchor.CASTER
                : SkillTimeline.Anchor.TARGET;
        def.fx().ifPresent(fx -> {
            SkillTimeline.Anchor on = def.on().orElse(defaultAnchor);
            //  carga: o efeito foi escrito para "fx_ticks" e corre no tempo desta
            float rate = next == SpellPhase.CAST && chargeSpec != null && chargeSpec.fxTicks() > 0 && fullTicks > 0
                    ? chargeSpec.fxTicks() / (float) fullTicks : 1F;
            playFx(fx, on, on == SkillTimeline.Anchor.CASTER, def.radius(), forward, rate);
            if (next == SpellPhase.CAST && on == SkillTimeline.Anchor.CASTER) {
                castFx = fx;
            }
        });
        def.zone().ifPresent(fx -> spawnZone(fx, SkillTimeline.Anchor.TARGET, -1F, 0));
    }

    /** Um tick do servidor. */
    void tick() {
        if (finished) {
            return;
        }
        if (zone != null && zone.isRemoved()) {
            zone = null;
        }
        branches.removeIf(branch -> branch.zone.isRemoved());
        if (phase == SpellPhase.CAST && !released && !caster.entity().isAlive()) {
            cancel();
            return;
        }
        if (landing != null && phase == SpellPhase.ACTIVE) {
            enterLand();
        }
        if (phase != null) {
            //  esperando o projétil cair, a fase ativa já passou: os eventos dela não tocam de novo
            boolean flying = phase == SpellPhase.ACTIVE && spec.phases().lands() && phaseTick > 0
                    && phaseTick >= spec.phases().active().ticks();
            if (!flying && (phase != SpellPhase.CAST || phaseTick < castLength)) {
                List<TimelineEvent> events = spec.events();
                for (int i = 0; i < events.size(); i++) {
                    TimelineEvent event = events.get(i);
                    if (event.fires(phase, phaseTick) && event.allowed(marks)) {
                        String before = com.oldstories.lab.LabTap.enter(skillId);
                        try {
                            event.action().run(this, i);
                        } finally {
                            com.oldstories.lab.LabTap.leave(before);
                        }
                    }
                }
            }
        }
        tickZone();
        if (phase == null) {
            if (!hasZone()) {
                finished = true;
            }
            return;
        }
        phaseTick++;
        if (phase == SpellPhase.CAST && chargeSpec != null && !released && phaseTick == fullTicks && !autoRelease) {
            showFullCharge();
        }
        switch (phase) {
            case CAST -> {
                if (phaseTick >= castLength && autoRelease) {
                    release();
                } else if (phaseTick > castLength + CAST_GRACE_TICKS) {
                    cancel();
                }
            }
            case ACTIVE -> {
                if (spec.phases().lands()) {
                    if (phaseTick > spec.phases().active().ticks() + FLIGHT_GRACE_TICKS) {
                        discardTelegraph();
                        discardZone();
                        phase = null;
                        finished = true;
                    }
                } else if (phaseTick >= spec.phases().active().ticks()) {
                    discardTelegraph();
                    enterPhase(SpellPhase.RECOVER);
                }
            }
            case LAND -> {
                if (phaseTick >= spec.phases().land().ticks()) {
                    enterPhase(SpellPhase.RECOVER);
                }
            }
            case RECOVER -> {
                if (phaseTick >= spec.phases().recover().ticks()) {
                    if (hasZone() && zoneEnd < 0) {
                        discardZone();
                    }
                    phase = null;
                    if (!hasZone()) {
                        finished = true;
                    }
                }
            }
        }
    }

    // --- Efeitos ---

    /** Toca um efeito V2 (pacote pontual). Raio -1 = o da skill no alvo/zona, o de projeto no conjurador. */
    void playFx(ResourceLocation fx, SkillTimeline.Anchor at, boolean attach, float fxRadius) {
        playFx(fx, at, attach, fxRadius, forward, 1F);
    }

    /** @param facing frente do efeito; {@code rate}: ticks do efeito por tick de jogo */
    void playFx(ResourceLocation fx, SkillTimeline.Anchor at, boolean attach, float fxRadius, Vec3 facing, float rate) {
        Vec3 origin;
        Entity follow = null;
        float r = fxRadius;
        switch (at) {
            case CASTER -> {
                origin = caster.entity().position();
                follow = attach ? caster.entity() : null;
                if (r < 0) {
                    r = 0F;
                }
            }
            case ZONE -> {
                origin = zone != null ? zone.position() : target;
                follow = attach ? zone : null;
                if (r < 0) {
                    r = zone != null ? zone.getRadius() : radius;
                }
            }
            default -> {
                origin = target;
                if (r < 0) {
                    r = radius;
                }
            }
        }
        FxNet.play(level, fx, origin, facing, r, follow, caster.entity(), List.of(), 0, Vec3.ZERO, rate);
    }

    private boolean hasZone() {
        return zone != null || !branches.isEmpty();
    }

    /** {@code v} girado {@code degrees} no plano (positivo = para a direita). */
    static Vec3 turned(Vec3 v, float degrees) {
        double a = Math.toRadians(degrees);
        double cos = Math.cos(a);
        double sin = Math.sin(a);
        return degrees == 0F ? v : new Vec3(v.x * cos - v.z * sin, v.y, v.x * sin + v.z * cos);
    }

    /** Abre o leque: além da zona que acabou de nascer (para a frente), uma por ângulo de {@code fan}. */
    void spawnFan(ResourceLocation fx, List<Float> fan) {
        if (zone == null) {
            return;
        }
        for (float degrees : fan) {
            Vec3 ahead = turned(forward, degrees);
            branches.add(new Branch(SpellZone.spawn(level, zone.position(), ahead, fx, zone.getRadius(),
                    FxRandom.of(seed, FxRandom.hash("zone"), zoneCount++).nextLong(), caster.entity()), ahead));
        }
    }

    /**
     * Troca o visual da zona viva (o redemoinho que vira fogo): lugar, raio, tempo e movimento continuam. A nova nasce antes de
     * a velha sair, e a velha toca a própria saída por baixo dela: não pisca.
     */
    void swapZone(ResourceLocation fx) {
        if (zone == null) {
            return;
        }
        SpellZone old = zone;
        zone = SpellZone.spawn(level, old.position(), forward, fx, old.getRadius(), old.getSeed(), caster.entity());
        old.discard();
    }

    /** Nasce a zona da skill (substitui a anterior). {@code ticks} 0 = até a fase atual acabar. */
    void spawnZone(ResourceLocation fx, SkillTimeline.Anchor at, float zoneRadius, int ticks) {
        discardZone();
        if (!grounded && at != SkillTimeline.Anchor.CASTER) {
            return;                                         // estourou no ar: não há chão para a zona
        }
        Vec3 pos = at == SkillTimeline.Anchor.CASTER ? caster.entity().position() : target;
        float r = zoneRadius < 0 ? radius : zoneRadius;
        zone = SpellZone.spawn(level, pos, forward, fx, r, FxRandom.of(seed, FxRandom.hash("zone"), zoneCount++)
                .nextLong(), caster.entity());
        zoneEnd = ticks > 0 ? level.getGameTime() + ticks : -1;
        zonePhase = ticks > 0 ? null : phase;
        motion = null;
    }

    void setMotion(SpellActions.MoveZone move) {
        motion = move.mode() == SpellActions.Motion.STOP ? null : move;
        branches.forEach(branch -> branch.motion = motion);
    }

    private void tickZone() {
        if (telegraph != null) {
            telegraph.touch();
        }
        if (!hasZone()) {
            return;
        }
        if (zoneEnd >= 0 && level.getGameTime() >= zoneEnd) {
            discardZone();
            return;
        }
        for (Branch branch : List.copyOf(branches)) {
            branch.zone.touch();
            if (branch.motion != null) {
                moveBranch(branch, branch.motion);
            }
        }
        if (zone == null) {
            return;
        }
        zone.touch();
        if (motion != null) {
            moveZone(motion);
        }
    }

    /** Um passo de uma zona do leque: em linha reta na direção dela (os outros modos são só da principal). */
    private void moveBranch(Branch branch, SpellActions.MoveZone move) {
        Vec3 pos = branch.zone.position();
        Vec3 next = pos.add(branch.forward.scale(move.speed()));
        Double ground = groundY(next, pos.y);
        if (ground != null) {
            branch.zone.moveTo(next.x, ground, next.z);
        } else if (move.onBlocked() == SpellActions.Blocked.END) {
            branch.zone.discard();
            branches.remove(branch);
        } else {
            branch.motion = null;
        }
    }

    private void moveZone(SpellActions.MoveZone move) {
        Vec3 pos = zone.position();
        Vec3 step;
        switch (move.mode()) {
            case WANDER -> {
                double r = FxRandom.of(seed, FxRandom.hash("wander"), level.getGameTime()).nextDouble() * 2 - 1;
                heading += r * move.turn();
                step = new Vec3(Math.cos(heading), 0, Math.sin(heading)).scale(move.speed());
            }
            case FOLLOW -> {
                LivingEntity prey = nearestTarget(pos, move.range());
                if (prey == null) {
                    return;
                }
                Vec3 d = new Vec3(prey.getX() - pos.x, 0, prey.getZ() - pos.z);
                if (d.lengthSqr() < 0.04) {
                    return;
                }
                step = d.normalize().scale(Math.min(move.speed(), d.length()));
            }
            default -> step = forward.scale(move.speed());
        }
        Vec3 next = pos.add(step);
        Double ground = groundY(next, pos.y);
        if (ground == null) {
            // Parede ou buraco fundo: não anda; vira para o outro lado, para ali ou se desfaz.
            switch (move.onBlocked()) {
                case TURN -> heading += Math.PI * 0.75;
                case END -> {
                    if (branches.isEmpty()) {
                        discardZone();
                    } else {                                   // só esta onda bateu; as outras do leque seguem
                        zone.discard();
                        zone = null;
                    }
                }
                default -> motion = null;
            }
            return;
        }
        zone.moveTo(next.x, ground, next.z);
    }

    @Nullable
    private LivingEntity nearestTarget(Vec3 from, float range) {
        AABB box = new AABB(from, from).inflate(range, 4, range);
        LivingEntity best = null;
        double bestDist = Double.MAX_VALUE;
        for (LivingEntity e : level.getEntitiesOfClass(LivingEntity.class, box,
                e -> AffectRule.canAffect(caster, e, AffectKind.DAMAGE))) {
            double d = e.distanceToSqr(from);
            if (d < bestDist) {
                bestDist = d;
                best = e;
            }
        }
        return best;
    }

    /** Altura do chão perto de {@code near} (até 2 acima, 4 abaixo), ou null se não houver chão andável. */
    @Nullable
    private Double groundY(Vec3 at, double near) {
        int x = net.minecraft.util.Mth.floor(at.x);
        int z = net.minecraft.util.Mth.floor(at.z);
        int top = net.minecraft.util.Mth.floor(near) + 2;
        for (int y = top; y >= top - 6; y--) {
            BlockPos pos = new BlockPos(x, y, z);
            BlockPos below = pos.below();
            if (level.getBlockState(pos).getCollisionShape(level, pos).isEmpty()
                    && !level.getBlockState(below).getCollisionShape(level, below).isEmpty()) {
                double surface = level.getBlockState(below).getCollisionShape(level, below).max(
                        net.minecraft.core.Direction.Axis.Y);
                return below.getY() + surface;
            }
        }
        return null;
    }

    private void discardZone() {
        if (zone != null) {
            zone.discard();
            zone = null;
        }
        branches.forEach(branch -> branch.zone.discard());
        branches.clear();
        zoneEnd = -1;
        zonePhase = null;
        motion = null;
    }

    private void discardTelegraph() {
        if (telegraph != null) {
            telegraph.discard();
            telegraph = null;
        }
    }

    // --- Alvos ---

    /** Centro de uma forma: a zona (null se não houver), o ponto-alvo ou o conjurador. */
    @Nullable
    Vec3 center(SpellActions.Shape shape) {
        return switch (shape) {
            case ZONE -> zone != null ? zone.position() : null;
            case AREA -> target;
            case SELF -> caster.entity().position();
            case SUBJECT -> subject != null ? subject.position() : null;
        };
    }

    /** Os cilindros que a forma cobre agora: um, ou um por zona do leque. */
    List<Reach> reaches(SpellActions.Area area) {
        List<Reach> out = new ArrayList<>(1 + branches.size());
        Vec3 c = center(area.shape());
        float r = radius(area);
        if (c != null && r > 0) {
            out.add(new Reach(c, r, forward));
        }
        if (area.shape() == SpellActions.Shape.ZONE) {
            for (Branch branch : branches) {
                out.add(new Reach(branch.zone.position(), area.radius() >= 0 ? area.radius() : branch.zone.getRadius(),
                        branch.forward));
            }
        }
        return out;
    }

    float radius(SpellActions.Area area) {
        if (area.radius() >= 0) {
            return area.radius();
        }
        return area.shape() == SpellActions.Shape.ZONE && zone != null ? zone.getRadius() : radius;
    }

    /** Quem a forma alcança e a regra de afetar deixa. Cilindro: raio na horizontal, de 1,5 abaixo a "height" acima. */
    List<LivingEntity> targets(SpellActions.Area area, AffectKind kind) {
        if (area.shape() == SpellActions.Shape.SELF) {
            return AffectRule.canAffect(caster, caster.entity(), kind) ? List.of(caster.entity()) : List.of();
        }
        if (area.shape() == SpellActions.Shape.SUBJECT) {
            return subject != null && subject.isAlive() && AffectRule.canAffect(caster, subject, kind) ? List.of(subject)
                    : List.of();
        }
        List<Reach> reaches = reaches(area);
        if (reaches.size() == 1) {
            return within(reaches.get(0), area.height(), kind);
        }
        java.util.Set<LivingEntity> all = new java.util.LinkedHashSet<>();
        reaches.forEach(reach -> all.addAll(within(reach, area.height(), kind)));
        return List.copyOf(all);
    }

    List<LivingEntity> within(Reach reach, float height, AffectKind kind) {
        Vec3 c = reach.center();
        float r = reach.radius();
        AABB box = new AABB(c.x - r, c.y - 1.5, c.z - r, c.x + r, c.y + height, c.z + r);
        List<LivingEntity> out = new ArrayList<>();
        for (LivingEntity e : level.getEntitiesOfClass(LivingEntity.class, box, LivingEntity::isAlive)) {
            double dx = e.getX() - c.x;
            double dz = e.getZ() - c.z;
            double far = r + e.getBbWidth() * 0.5;
            if (dx * dx + dz * dz <= far * far &&AffectRule.canAffect(caster, e, kind)) {
                out.add(e);
            }
        }
        return out;
    }

    /** Cadência por alvo: falso se este evento acertou este alvo há menos de {@code interval} ticks. */
    boolean readyToHit(int eventIndex, LivingEntity target, int interval) {
        if (interval <= 0) {
            return true;
        }
        long key = ((long) eventIndex << 32) | (target.getId() & 0xFFFFFFFFL);
        long now = level.getGameTime();
        Long last = lastHit.get(key);
        if (last != null && now - last < interval) {
            return false;
        }
        lastHit.put(key, now);
        return true;
    }

    // --- Mira ---

    private Vec3 resolveTarget(SkillTimeline.Target t) {
        LivingEntity e = caster.entity();
        if (t.type() == SkillTimeline.TargetType.SELF || t.range() <= 0) {
            return e.position();
        }
        Vec3 eye = caster.eyePosition();
        Vec3 end = eye.add(caster.lookDirection().scale(t.range()));
        BlockHitResult hit = level.clip(new ClipContext(eye, end, ClipContext.Block.COLLIDER, ClipContext.Fluid.NONE, e));
        Vec3 point = hit.getType() == HitResult.Type.MISS ? end : hit.getLocation();
        // Cai até o chão (mirando o céu ou acertando uma parede).
        BlockHitResult down = level.clip(new ClipContext(point.add(0, 0.25, 0), point.add(0, -24, 0),
                ClipContext.Block.COLLIDER, ClipContext.Fluid.NONE, e));
        return down.getType() == HitResult.Type.MISS ? point : down.getLocation();
    }
}
