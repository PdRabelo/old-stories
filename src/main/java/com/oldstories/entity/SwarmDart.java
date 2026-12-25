package com.oldstories.entity;

import javax.annotation.Nullable;

import com.oldstories.network.ClientBridge;
import com.oldstories.registry.ModEntities;

import net.minecraft.core.particles.ParticleOptions;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.syncher.EntityDataAccessor;
import net.minecraft.network.syncher.EntityDataSerializers;
import net.minecraft.network.syncher.SynchedEntityData;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.level.ClipContext;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;

import org.joml.Vector3f;

/**
 * Uma seta do Enxame Rúnico ({@code spell.Swarm}): espera no leque em volta de quem conjura, acompanhando o corpo, e então voa
 * sozinha, em curva, até o alvo dela. Só o alvo a para; parede também.
 *
 * <p>Os dois lados fazem a mesma conta (espelho de {@code flight()} em {@code art/forge/fx/skills/rune_swarm.py}): a cada tick ela
 * vira até {@code turn} radianos, cada vez mais, e acelera de {@code speed}. Por isso os pacotes de posição são ignorados; quem
 * decide o acerto é o servidor.
 */
public class SwarmDart extends SpellProjectile {
    /** O voo: rapidez de saída e de chegada (blocos por tick), em quantos ticks chega lá, e o giro por tick (base e aumento). */
    public record Flight(float slow, float fast, int ramp, float turn, float turnGrow) {}

    /** O que a seta faz no servidor. */
    public interface Mind {
        /** Saiu do leque. */
        void left(SwarmDart dart);

        /** O alvo sumiu: outro, ou null para seguir até onde ele estava. */
        @Nullable
        LivingEntity next(SwarmDart dart);

        /** Encostou no alvo (ou numa parede, com {@code target} null). */
        void hit(SwarmDart dart, @Nullable LivingEntity target, Vec3 at);
    }

    private static final EntityDataAccessor<Integer> DATA_TARGET =
            SynchedEntityData.defineId(SwarmDart.class, EntityDataSerializers.INT);
    /** Para onde vai sem alvo. */
    private static final EntityDataAccessor<Vector3f> DATA_GOAL =
            SynchedEntityData.defineId(SwarmDart.class, EntityDataSerializers.VECTOR3);
    /** Lugar no leque e rumo de saída: (frente, cima, direita) de quem conjura. */
    private static final EntityDataAccessor<Vector3f> DATA_SLOT =
            SynchedEntityData.defineId(SwarmDart.class, EntityDataSerializers.VECTOR3);
    private static final EntityDataAccessor<Vector3f> DATA_HEADING =
            SynchedEntityData.defineId(SwarmDart.class, EntityDataSerializers.VECTOR3);
    /** Ticks até aparecer. */
    private static final EntityDataAccessor<Integer> DATA_BORN =
            SynchedEntityData.defineId(SwarmDart.class, EntityDataSerializers.INT);
    private static final EntityDataAccessor<Boolean> DATA_FLYING =
            SynchedEntityData.defineId(SwarmDart.class, EntityDataSerializers.BOOLEAN);
    /** (rapidez de saída, de chegada, giro) e (ticks até a rapidez toda, aumento do giro, 0). */
    private static final EntityDataAccessor<Vector3f> DATA_FLIGHT =
            SynchedEntityData.defineId(SwarmDart.class, EntityDataSerializers.VECTOR3);
    private static final EntityDataAccessor<Vector3f> DATA_FLIGHT_MORE =
            SynchedEntityData.defineId(SwarmDart.class, EntityDataSerializers.VECTOR3);

    /** A esta distância do centro do alvo, chegou. */
    private static final double REACH = 0.45;
    /** Altura do alvo em que ela mira (fração). */
    private static final double AIM_HEIGHT = 0.6;
    private static final int MAX_FLIGHT_TICKS = 60;
    /** Esquecida no leque (a conjuração sumiu sem avisar). */
    private static final int MAX_WAIT_TICKS = 200;
    /** Parada no leque, a velocidade é só o rumo, para o efeito apontar a seta. */
    private static final double STILL = 0.002;

    @Nullable private Mind mind;
    /** Ticks até sair, contados desde que a skill a armou (-1 = ainda não). */
    private int leaveIn = -1;
    /** Passo do voo. */
    private int step;
    @Nullable private Vec3 heading;
    private boolean arrived;
    /** Onde o alvo estava por último: se ele sumir, ela segue até lá. */
    @Nullable private Vec3 seen;

    public SwarmDart(EntityType<? extends SwarmDart> type, Level level) {
        super(type, level);
        noPhysics = true;
    }

    /** Nasce no leque de {@code owner}. {@code slot} e {@code heading}: (frente, cima, direita). */
    public static SwarmDart spawn(LivingEntity owner, ResourceLocation fx, long seed, Vec3 slot, Vec3 heading, int born,
                                  Flight flight, Mind mind) {
        SwarmDart dart = new SwarmDart(ModEntities.SWARM_DART.get(), owner.level());
        dart.setOwner(owner);
        dart.mind = mind;
        dart.setFlight(fx, seed);
        dart.entityData.set(DATA_SLOT, slot.toVector3f());
        dart.entityData.set(DATA_HEADING, heading.toVector3f());
        dart.entityData.set(DATA_BORN, born);
        dart.entityData.set(DATA_FLIGHT, new Vector3f(flight.slow(), flight.fast(), flight.turn()));
        dart.entityData.set(DATA_FLIGHT_MORE, new Vector3f(flight.ramp(), flight.turnGrow(), 0F));
        dart.waitAt(owner);
        owner.level().addFreshEntity(dart);
        return dart;
    }

    @Override
    protected void defineSynchedData(SynchedEntityData.Builder builder) {
        super.defineSynchedData(builder);
        builder.define(DATA_TARGET, -1);
        builder.define(DATA_GOAL, new Vector3f());
        builder.define(DATA_SLOT, new Vector3f());
        builder.define(DATA_HEADING, new Vector3f(1F, 0F, 0F));
        builder.define(DATA_BORN, 0);
        builder.define(DATA_FLYING, false);
        builder.define(DATA_FLIGHT, new Vector3f(0.45F, 1F, 0.08F));
        builder.define(DATA_FLIGHT_MORE, new Vector3f(7F, 0.045F, 0F));
    }

    /** A skill saiu: esta seta parte em {@code ticks}, para {@code target} ou, sem ninguém, para {@code goal}. */
    public void arm(int ticks, @Nullable LivingEntity target, Vec3 goal) {
        leaveIn = Math.max(ticks, entityData.get(DATA_BORN) - tickCount);
        aimFor(target, goal);
    }

    private void aimFor(@Nullable LivingEntity target, Vec3 goal) {
        entityData.set(DATA_GOAL, (target == null ? goal : center(target)).toVector3f());
        entityData.set(DATA_TARGET, target == null ? -1 : target.getId());
    }

    private static Vec3 center(Entity target) {
        return target.position().add(0, target.getBbHeight() * AIM_HEIGHT, 0);
    }

    @Nullable
    private LivingEntity target() {
        int id = entityData.get(DATA_TARGET);
        return id >= 0 && level().getEntity(id) instanceof LivingEntity living && living.isAlive() ? living : null;
    }

    /** (frente, cima, direita) de quem conjura para o mundo. */
    private static Vec3 around(Entity owner, Vector3f v) {
        Vec3 f = Vec3.directionFromRotation(0F, owner.getYRot());
        return new Vec3(f.x * v.x - f.z * v.z, v.y, f.z * v.x + f.x * v.z);
    }

    private void waitAt(Entity owner) {
        heading = around(owner, entityData.get(DATA_HEADING)).normalize();
        setPos(owner.position().add(around(owner, entityData.get(DATA_SLOT))));
        setDeltaMovement(heading.scale(STILL));
    }

    @Override
    public void tick() {
        baseTick();
        Entity owner = getOwner();
        if (!level().isClientSide()) {
            if (owner == null || owner.isRemoved() || owner.level() != level() || owner instanceof LivingEntity living && !living.isAlive()
                    || mind == null || step > MAX_FLIGHT_TICKS || leaveIn < 0 && tickCount > MAX_WAIT_TICKS) {
                discard();
                return;
            }
            if (!entityData.get(DATA_FLYING) && leaveIn >= 0 && leaveIn-- == 0) {
                waitAt(owner);
                entityData.set(DATA_FLYING, true);
                mind.left(this);
            }
        }
        if (arrived) {
            setDeltaMovement(Vec3.ZERO);                            // cliente: chegou; o servidor é quem a tira
        } else if (entityData.get(DATA_FLYING)) {
            fly();
        } else if (owner != null) {
            waitAt(owner);
        }
        if (level().isClientSide() && tickCount >= entityData.get(DATA_BORN)) {
            ClientBridge.projectileTick.accept(this);
        }
    }

    private void fly() {
        LivingEntity target = target();
        if (target == null && !level().isClientSide() && entityData.get(DATA_TARGET) >= 0) {
            target = mind.next(this);
            aimFor(target, seen != null ? seen : new Vec3(entityData.get(DATA_GOAL)));
        }
        if (target != null) {
            seen = center(target);
        }
        Vec3 goal = seen != null && entityData.get(DATA_TARGET) >= 0 ? seen : new Vec3(entityData.get(DATA_GOAL));
        Vec3 from = position();
        Vec3 to = goal.subtract(from);
        double dist = to.length();
        if (dist <= REACH) {
            arrive(target, from);
            return;
        }
        Vector3f a = entityData.get(DATA_FLIGHT);
        Vector3f b = entityData.get(DATA_FLIGHT_MORE);
        heading = turned(heading == null ? to.normalize() : heading, to.scale(1 / dist), a.z + b.y * step);
        double speed = Mth.lerp(Math.min(1F, step / Math.max(1F, b.x)), a.x, a.y);
        Vec3 next = from.add(heading.scale(Math.min(speed, dist)));
        step++;
        BlockHitResult wall = level().clip(new ClipContext(from, next, ClipContext.Block.COLLIDER, ClipContext.Fluid.NONE, this));
        Vec3 end = wall.getType() == HitResult.Type.MISS ? next : wall.getLocation();
        setDeltaMovement(end.subtract(from).lengthSqr() < 1.0E-6 ? heading.scale(STILL) : end.subtract(from));
        setPos(end);
        if (target != null) {
            AABB body = target.getBoundingBox().inflate(0.1);
            Vec3 touch = body.contains(from) ? from : body.clip(from, end).orElse(null);
            if (touch != null) {
                arrive(target, touch);
                return;
            }
        }
        if (wall.getType() != HitResult.Type.MISS) {
            arrive(null, end);
        }
    }

    /** {@code v} virado para {@code to} em até {@code max} radianos. */
    private static Vec3 turned(Vec3 v, Vec3 to, double max) {
        double cos = Mth.clamp(v.dot(to), -1.0, 1.0);
        double angle = Math.acos(cos);
        if (angle < 1.0E-4) {
            return to;
        }
        Vec3 side = to.subtract(v.scale(cos));
        if (side.lengthSqr() < 1.0E-10) {                           // para trás em cheio: vira por cima
            side = Math.abs(v.y) < 0.9 ? new Vec3(0, 1, 0).subtract(v.scale(v.y)) : new Vec3(1, 0, 0).subtract(v.scale(v.x));
        }
        double by = Math.min(angle, max);
        return v.scale(Math.cos(by)).add(side.normalize().scale(Math.sin(by))).normalize();
    }

    private void arrive(@Nullable LivingEntity target, Vec3 at) {
        if (level().isClientSide()) {
            arrived = true;
            setPos(at);
            return;
        }
        mind.hit(this, target, at);
        discard();
    }

    /** O rumo do voo. */
    public Vec3 heading() {
        return heading == null ? getDeltaMovement() : heading;
    }

    // --- Cada lado calcula o próprio caminho ---

    @Override
    public void lerpTo(double x, double y, double z, float yRot, float xRot, int steps) {
    }

    @Override
    public void lerpMotion(double x, double y, double z) {
    }

    @Override
    protected boolean canHitEntity(Entity target) {
        return false;
    }

    @Override
    public boolean save(CompoundTag tag) {
        return false;
    }

    /** Sem partícula de bolha nem respingo do vanilla. */
    @Override
    protected void doWaterSplashEffect() {
    }
}
