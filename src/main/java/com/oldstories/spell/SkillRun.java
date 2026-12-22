package com.oldstories.spell;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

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

    private final Caster caster;
    private final ResourceLocation skillId;
    private final SkillTimeline.Spec spec;
    private final ServerLevel level;
    private final Vec3 target;
    private final Vec3 forward;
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

    /** Último acerto de cada (evento, alvo), para o "hit_interval". */
    private final Map<Long, Long> lastHit = new HashMap<>();

    /** @param fixedTarget ponto-alvo dado (reação no lugar do alvo); null = o da mira do conjurador */
    SkillRun(Caster caster, ResourceLocation skillId, SkillTimeline.Spec spec, int castLength, boolean autoRelease,
             @Nullable Vec3 fixedTarget) {
        this.caster = caster;
        this.skillId = skillId;
        this.spec = spec;
        this.level = caster.level();
        this.castLength = Math.max(0, castLength);
        this.autoRelease = autoRelease;
        Vec3 look = caster.lookDirection();
        Vec3 flat = new Vec3(look.x, 0, look.z);
        this.forward = flat.lengthSqr() < 1.0E-6 ? new Vec3(1, 0, 0) : flat.normalize();
        this.heading = Math.atan2(forward.z, forward.x);
        this.target = fixedTarget != null ? fixedTarget : resolveTarget(spec.target());
        this.radius = spec.target().radius();
        this.seed = level.getRandom().nextLong();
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

    /** O ponto-alvo, fixado no começo da conjuração (a telegrafia mostra exatamente ele). */
    public Vec3 target() {
        return target;
    }

    @Nullable
    /** Direção da skill no plano (a da mira no começo da conjuração). */
    public Vec3 forward() {
        return forward;
    }

    /** Semente do visual do próximo projétil desta skill (um por tiro: cada um com o seu desenho). */
    public long projectileSeed() {
        return FxRandom.of(seed, FxRandom.hash("projectile"), projectileCount++).nextLong();
    }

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

    // --- Controle ---

    /** Começo: telegrafia e efeito de conjuração. Chamado por {@link SkillRuns#start}. */
    void begin() {
        spec.telegraph().ifPresent(t -> telegraph = SpellZone.spawn(level, target, forward, t.fx(), radius,
                FxRandom.of(seed, FxRandom.hash("telegraph")).nextLong(), caster.entity()));
        enterPhase(SpellPhase.CAST);
        for (TimelineEvent event : spec.events()) {
            event.action().prepare(this, castLength);
        }
    }

    /** O brilho da conjuração no conjurador: solta (saída) quando ela acaba, para quando é interrompida. */
    private void releaseCastFx(boolean stop) {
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
        releaseCastFx(false);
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
        if (zone != null && zonePhase != null && zoneEnd < 0) {
            discardZone();
        }
        phase = next;
        phaseTick = 0;
        SkillTimeline.Phase def = spec.phases().get(next);
        SkillTimeline.Anchor defaultAnchor = next == SpellPhase.CAST ? SkillTimeline.Anchor.CASTER
                : SkillTimeline.Anchor.TARGET;
        def.fx().ifPresent(fx -> {
            SkillTimeline.Anchor on = def.on().orElse(defaultAnchor);
            playFx(fx, on, on == SkillTimeline.Anchor.CASTER, def.radius());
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
        if (phase == SpellPhase.CAST && !released && !caster.entity().isAlive()) {
            cancel();
            return;
        }
        if (phase != null) {
            if (phase != SpellPhase.CAST || phaseTick < castLength) {
                List<TimelineEvent> events = spec.events();
                for (int i = 0; i < events.size(); i++) {
                    TimelineEvent event = events.get(i);
                    if (event.fires(phase, phaseTick)) {
                        event.action().run(this, i);
                    }
                }
            }
        }
        tickZone();
        if (phase == null) {
            if (zone == null) {
                finished = true;
            }
            return;
        }
        phaseTick++;
        switch (phase) {
            case CAST -> {
                if (phaseTick >= castLength && autoRelease) {
                    release();
                } else if (phaseTick > castLength + CAST_GRACE_TICKS) {
                    cancel();
                }
            }
            case ACTIVE -> {
                if (phaseTick >= spec.phases().active().ticks()) {
                    enterPhase(SpellPhase.RECOVER);
                }
            }
            case RECOVER -> {
                if (phaseTick >= spec.phases().recover().ticks()) {
                    if (zone != null && zoneEnd < 0) {
                        discardZone();
                    }
                    phase = null;
                    if (zone == null) {
                        finished = true;
                    }
                }
            }
        }
    }

    // --- Efeitos ---

    /** Toca um efeito V2 (pacote pontual). Raio -1 = o da skill no alvo/zona, o de projeto no conjurador. */
    void playFx(ResourceLocation fx, SkillTimeline.Anchor at, boolean attach, float fxRadius) {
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
        FxNet.play(level, fx, origin, forward, r, follow, caster.entity(), List.of());
    }

    /** Nasce a zona da skill (substitui a anterior). {@code ticks} 0 = até a fase atual acabar. */
    void spawnZone(ResourceLocation fx, SkillTimeline.Anchor at, float zoneRadius, int ticks) {
        discardZone();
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
    }

    private void tickZone() {
        if (telegraph != null) {
            telegraph.touch();
        }
        if (zone == null) {
            return;
        }
        if (zoneEnd >= 0 && level.getGameTime() >= zoneEnd) {
            discardZone();
            return;
        }
        zone.touch();
        if (motion != null) {
            moveZone(motion);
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
                case END -> discardZone();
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
        };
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
        Vec3 c = center(area.shape());
        float r = radius(area);
        if (c == null || r <= 0) {
            return List.of();
        }
        AABB box = new AABB(c.x - r, c.y - 1.5, c.z - r, c.x + r, c.y + area.height(), c.z + r);
        List<LivingEntity> out = new ArrayList<>();
        for (LivingEntity e : level.getEntitiesOfClass(LivingEntity.class, box, LivingEntity::isAlive)) {
            double dx = e.getX() - c.x;
            double dz = e.getZ() - c.z;
            double reach = r + e.getBbWidth() * 0.5;
            if (dx * dx + dz * dz <= reach * reach && AffectRule.canAffect(caster, e, kind)) {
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
