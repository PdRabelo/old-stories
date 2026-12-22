package com.oldstories.entity;

import java.util.List;

import javax.annotation.Nullable;

import com.oldstories.fx.FxNet;
import com.oldstories.magic.Elements;
import com.oldstories.network.ClientBridge;
import com.oldstories.registry.ModEntities;
import com.oldstories.skill.Element;
import com.oldstories.spell.AffectKind;
import com.oldstories.spell.AffectRule;

import net.minecraft.core.particles.BlockParticleOption;
import net.minecraft.core.particles.ParticleOptions;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.network.syncher.EntityDataAccessor;
import net.minecraft.network.syncher.EntityDataSerializers;
import net.minecraft.network.syncher.SynchedEntityData;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.decoration.ArmorStand;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.entity.projectile.ProjectileUtil;
import net.minecraft.world.entity.projectile.ThrowableProjectile;
import net.minecraft.world.level.ClipContext;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.EntityHitResult;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;

/**
 * Projétil mágico sem gravidade. Com raio zero acerta um alvo; com raio maior que zero explode em área.
 * O elemento decide os combos (água molha; terra em alvo molhado vira lamaçal).
 *
 * <p><b>Visual.</b> Sem modelo. Com {@code flightFx} (skills V2, docs/FORJA_EFEITOS_V2.md): o id, a semente e o tick de
 * início vão como dados sincronizados e o cliente prende o efeito V2 de voo ao projétil ({@code FxClient}), segurado
 * enquanto ele existe; o impacto é efeito V2 ({@code FxNet}), virado pela face atingida (bloco: o voo refletido; mob: o
 * contrário do voo). No cliente, o projétil para no ponto do acerto até o servidor tirá-lo (o rastro não passa da
 * parede pelo ping). Sem {@code flightFx}: partículas e sons fixos por elemento, mandados pelo servidor (o impacto,
 * se houver {@code impactFx}, ainda é efeito V2 pelo {@code FxNet}).
 * Quem pode ser acertado decide a {@link AffectRule} (hoje: jogador não acerta jogador nem NPC; decoração só onde
 * o dono poderia quebrá-la).
 */
public class SpellProjectile extends ThrowableProjectile {
    private static final int MAX_LIFETIME_TICKS = 40;
    private int lifetimeTicks = MAX_LIFETIME_TICKS;
    private static final EntityDataAccessor<String> DATA_FX =
            SynchedEntityData.defineId(SpellProjectile.class, EntityDataSerializers.STRING);
    private static final EntityDataAccessor<Long> DATA_SEED =
            SynchedEntityData.defineId(SpellProjectile.class, EntityDataSerializers.LONG);
    private static final EntityDataAccessor<Long> DATA_START =
            SynchedEntityData.defineId(SpellProjectile.class, EntityDataSerializers.LONG);
    /** Quantos alvos ainda atravessa (o cliente também precisa: senão "pousa" o visual no primeiro). */
    private static final EntityDataAccessor<Integer> DATA_PIERCE =
            SynchedEntityData.defineId(SpellProjectile.class, EntityDataSerializers.INT);
    private static final ParticleOptions EARTH_DUST =
            new BlockParticleOption(ParticleTypes.BLOCK, Blocks.COARSE_DIRT.defaultBlockState());

    private float damage;
    /** Fração do dano perdida a cada alvo atravessado (0 = nenhuma). */
    private float pierceFalloff;
    /** Empurrão a mais no alvo, no sentido do voo (0 = só o do dano comum). */
    private float knockback;
    private float areaRadius;
    private Element element = Element.ARCANE;
    private int wetTicks;
    /** Efeito de partícula do impacto (pasta fx); null = o visual antigo, fixo no código. */
    private ResourceLocation impactFx;
    /** Já acertou (cliente): fica parado no ponto até o servidor tirá-lo. */
    private boolean landed;
    /** Efeito V2 do acerto que atravessa (null: o de impacto). */
    @Nullable private ResourceLocation pierceFx;
    /** Quem já foi atravessado (nos dois lados): não acerta de novo enquanto passa por dentro dele. */
    private final java.util.Set<Integer> pierced = new java.util.HashSet<>();

    /** Visual de voo no cliente (guardado pelo {@code FxClient}; Object para a classe comum não citar o cliente). */
    @Nullable public Object clientFx;

    public SpellProjectile(EntityType<? extends SpellProjectile> type, Level level) {
        super(type, level);
    }

    private SpellProjectile(LivingEntity shooter, Level level) {
        super(ModEntities.SPELL_PROJECTILE.get(), shooter, level);
    }

    public static void shoot(LivingEntity shooter, float damage, float areaRadius, float speed, Element element,
                             int wetTicks, ResourceLocation impactFx) {
        shoot(shooter, damage, areaRadius, speed, element, wetTicks, impactFx, null, 0L, Vec3.ZERO, 0F, 0, null, 0F, 0F);
    }

    /**
     * @param flightFx efeito V2 de voo (cliente) ou null para o visual antigo; com ele, {@code impactFx} é efeito V2
     * @param seed     semente do visual (a da skill)
     * @param muzzle   de onde sai, em relação ao olho: (frente, baixo, direita) em blocos; zero = do olho (o antigo).
     *                 Fora do olho, o voo mira no ponto da mira (bloco ou entidade que o olho vê até o alcance), então
     *                 o tiro continua indo para onde o jogador aponta; sair do olho deixava a fita colada na câmera.
     * @param range    alcance em blocos (vida = range / speed ticks); 0 = o padrão ({@link #MAX_LIFETIME_TICKS})
     * @param pierce   quantos alvos a mais atravessa (0 = para no primeiro; só sem raio de explosão)
     * @param pierceFx efeito V2 no acerto que atravessa (null: o de impacto)
     * @param pierceFalloff fração do dano que se perde a cada alvo atravessado (0,2: 100%, 80%, 64%...)
     * @param knockback empurrão a mais no alvo, no sentido do voo (a resistência a empurrão reduz)
     */
    public static void shoot(LivingEntity shooter, float damage, float areaRadius, float speed, Element element,
                             int wetTicks, @Nullable ResourceLocation impactFx, @Nullable ResourceLocation flightFx,
                             long seed, Vec3 muzzle, float range, int pierce, @Nullable ResourceLocation pierceFx,
                             float pierceFalloff, float knockback) {
        SpellProjectile projectile = new SpellProjectile(shooter, shooter.level());
        if (range > 0F) {
            projectile.lifetimeTicks = Math.max(1, (int) Math.ceil(range / speed));
        }
        if (flightFx != null) {
            projectile.entityData.set(DATA_FX, flightFx.toString());
            projectile.entityData.set(DATA_SEED, seed);
            projectile.entityData.set(DATA_START, shooter.level().getGameTime());
        }
        projectile.damage = damage;
        projectile.areaRadius = areaRadius;
        projectile.element = element;
        projectile.wetTicks = wetTicks;
        projectile.impactFx = impactFx;
        projectile.pierceFx = pierceFx;
        projectile.pierceFalloff = pierceFalloff;
        projectile.knockback = knockback;
        projectile.entityData.set(DATA_PIERCE, areaRadius > 0 ? 0 : Math.max(0, pierce));
        Vec3 look = shooter.getLookAngle();
        if (muzzle.lengthSqr() > 1.0E-6) {
            Vec3 eye = shooter.getEyePosition();
            Vec3 start = muzzle(shooter, eye, look, muzzle);
            if (start != null) {
                Vec3 aim = aimPoint(shooter, eye, look, speed * projectile.lifetimeTicks);
                projectile.setPos(start);
                look = aim.subtract(start).normalize();
            }
        }
        projectile.shoot(look.x, look.y, look.z, speed, 0F);
        shooter.level().addFreshEntity(projectile);
    }

    /** Ponto de saída fora do olho, ou null se o caminho do olho até ele bate num bloco (parede colada: sai do olho). */
    @Nullable
    private static Vec3 muzzle(LivingEntity shooter, Vec3 eye, Vec3 look, Vec3 muzzle) {
        Vec3 right = look.cross(new Vec3(0, 1, 0));
        right = right.lengthSqr() < 1.0E-6 ? Vec3.directionFromRotation(0, shooter.getYRot() + 90) : right.normalize();
        Vec3 start = eye.add(look.scale(muzzle.x)).add(0, -muzzle.y, 0).add(right.scale(muzzle.z));
        BlockHitResult hit = shooter.level().clip(new ClipContext(eye, start, ClipContext.Block.COLLIDER,
                ClipContext.Fluid.NONE, shooter));
        return hit.getType() == HitResult.Type.MISS ? start : null;
    }

    /** O que o olho vê na mira até {@code range}: a primeira entidade atingível, o bloco, ou o fim do alcance. */
    private static Vec3 aimPoint(LivingEntity shooter, Vec3 eye, Vec3 look, double range) {
        Vec3 end = eye.add(look.scale(range));
        BlockHitResult block = shooter.level().clip(new ClipContext(eye, end, ClipContext.Block.COLLIDER,
                ClipContext.Fluid.NONE, shooter));
        if (block.getType() != HitResult.Type.MISS) {
            end = block.getLocation();
        }
        EntityHitResult entity = ProjectileUtil.getEntityHitResult(shooter.level(), shooter, eye, end,
                shooter.getBoundingBox().expandTowards(end.subtract(eye)).inflate(1.0),
                e -> e != shooter && !e.isSpectator() && e.isPickable());
        return entity != null ? entity.getEntity().getBoundingBox().getCenter() : end;
    }

    @Override
    protected void defineSynchedData(SynchedEntityData.Builder builder) {
        builder.define(DATA_FX, "");
        builder.define(DATA_SEED, 0L);
        builder.define(DATA_START, 0L);
        builder.define(DATA_PIERCE, 0);
    }

    /** Efeito V2 de voo, ou null (visual antigo). */
    @Nullable
    public ResourceLocation getFlightFx() {
        String fx = entityData.get(DATA_FX);
        return fx.isEmpty() ? null : ResourceLocation.tryParse(fx);
    }

    public long getSeed() {
        return entityData.get(DATA_SEED);
    }

    /** Tick do mundo (servidor) em que o projétil saiu: o relógio do visual. */
    public long getStart() {
        return entityData.get(DATA_START);
    }

    @Override
    protected double getDefaultGravity() {
        return 0.0;
    }

    @Override
    public void tick() {
        if (landed) {
            //  cliente: acertou; parado no ponto até o servidor tirá-lo
            setOldPosAndRot();
            setDeltaMovement(Vec3.ZERO);
            ClientBridge.projectileTick.accept(this);
            return;
        }
        super.tick();
        if (level().isClientSide()) {
            ClientBridge.projectileTick.accept(this);
        } else if (level() instanceof ServerLevel serverLevel && !isRemoved()) {
            if (getFlightFx() == null) {
                trail(serverLevel);
            }
            if (tickCount > lifetimeTicks) {
                if (areaRadius > 0) {
                    explode(position(), getDeltaMovement().scale(-1));
                }
                discard();
            }
        }
    }

    private void trail(ServerLevel level) {
        switch (element) {
            case WATER -> {
                level.sendParticles(ParticleTypes.SPLASH, getX(), getY(), getZ(), 4, 0.08, 0.08, 0.08, 0.0);
                level.sendParticles(ParticleTypes.DRIPPING_WATER, getX(), getY(), getZ(), 1, 0.05, 0.05, 0.05, 0.0);
            }
            case EARTH -> level.sendParticles(EARTH_DUST, getX(), getY(), getZ(), 3, 0.08, 0.08, 0.08, 0.0);
            default -> level.sendParticles(areaRadius > 0 ? ParticleTypes.DRAGON_BREATH : ParticleTypes.WITCH,
                    getX(), getY(), getZ(), areaRadius > 0 ? 6 : 2, 0.05, 0.05, 0.05, 0.0);
        }
    }

    @Override
    protected boolean canHitEntity(Entity target) {
        return super.canHitEntity(target) && !pierced.contains(target.getId())
                && (!(target instanceof LivingEntity living) || affects(living));
    }

    private boolean affects(LivingEntity target) {
        return getOwner() instanceof LivingEntity owner
                ? AffectRule.canAffect(owner, target, AffectKind.DAMAGE)
                : !(target instanceof Player) && !(target instanceof NpcEntity) && !(target instanceof ArmorStand);
    }

    @Override
    protected void onHit(HitResult result) {
        super.onHit(result);
        //  atravessa (docs/CLASSES_MAGO.md 6.1, Projétil rank 5): acerta, segue, e nunca acerta o mesmo de novo
        if (result instanceof EntityHitResult through && entityData.get(DATA_PIERCE) > 0) {
            pierced.add(through.getEntity().getId());
            if (!level().isClientSide()) {
                entityData.set(DATA_PIERCE, entityData.get(DATA_PIERCE) - 1);
                hit(through.getEntity());
                damage *= 1F - pierceFalloff;
                if (level() instanceof ServerLevel serverLevel) {
                    ResourceLocation fx = pierceFx != null ? pierceFx : impactFx;
                    if (fx != null) {
                        FxNet.play(serverLevel, fx, result.getLocation(), getDeltaMovement(), 0F, null, getOwner(),
                                List.of());
                    }
                }
            }
            return;
        }
        if (level().isClientSide()) {
            if (getFlightFx() != null) {
                landed = true;
                setPos(result.getLocation());
                setDeltaMovement(Vec3.ZERO);
            }
            return;
        }
        Vec3 bounce = bounce(result);
        if (areaRadius > 0) {
            explode(result.getLocation(), bounce);
        } else {
            if (result instanceof EntityHitResult entityHit) {
                hit(entityHit.getEntity());
            }
            impact(result.getLocation(), bounce);
        }
        discard();
    }

    private void hit(Entity target) {
        boolean hurt = target.hurt(damageSources().indirectMagic(this, getOwner()), damage);
        // Mesmo se o golpe matou, o combo acontece (o lamaçal fica no chão para os outros).
        if (hurt && target instanceof LivingEntity living) {
            Vec3 v = getDeltaMovement();
            if (knockback > 0F && v.horizontalDistanceSqr() > 1.0E-6) {
                living.knockback(knockback, -v.x, -v.z);
            }
            Elements.onHit(getOwner() instanceof LivingEntity owner ? owner : null, living, element, wetTicks);
        }
    }

    /** Direção do impacto: bloco = o voo refletido na face; mob (ou nada) = o contrário do voo. */
    private Vec3 bounce(HitResult result) {
        Vec3 v = getDeltaMovement();
        if (result instanceof BlockHitResult block && result.getType() == HitResult.Type.BLOCK) {
            Vec3 n = Vec3.atLowerCornerOf(block.getDirection().getNormal());
            return v.subtract(n.scale(2 * v.dot(n)));
        }
        return v.scale(-1);
    }

    /** Efeito visual do impacto de projéteis de alvo único. */
    private void impact(Vec3 at, Vec3 bounce) {
        if (!(level() instanceof ServerLevel serverLevel)) {
            return;
        }
        if (getFlightFx() != null) {
            //  V2: o efeito traz o som; nada fixo aqui
            if (impactFx != null) {
                FxNet.play(serverLevel, impactFx, at, bounce, 0F, null, getOwner(), List.of());
            }
            return;
        }
        if (impactFx != null) {
            FxNet.play(serverLevel, impactFx, at, getDeltaMovement());
        }
        switch (element) {
            case WATER -> {
                if (impactFx == null) {
                    serverLevel.sendParticles(ParticleTypes.SPLASH, at.x, at.y, at.z, 20, 0.3, 0.3, 0.3, 0.1);
                }
                serverLevel.playSound(null, at.x, at.y, at.z, SoundEvents.GENERIC_SPLASH, SoundSource.PLAYERS, 0.5F, 1.4F);
            }
            case EARTH -> {
                if (impactFx == null) {
                    serverLevel.sendParticles(EARTH_DUST, at.x, at.y, at.z, 16, 0.25, 0.25, 0.25, 0.1);
                }
                serverLevel.playSound(null, at.x, at.y, at.z, SoundEvents.GRAVEL_BREAK, SoundSource.PLAYERS, 0.8F, 0.8F);
            }
            default -> {
            }
        }
    }

    private void explode(Vec3 center, Vec3 bounce) {
        if (!(level() instanceof ServerLevel serverLevel)) {
            return;
        }
        AABB area = new AABB(center, center).inflate(areaRadius);
        for (LivingEntity target : serverLevel.getEntitiesOfClass(LivingEntity.class, area,
                entity -> entity.isAlive() && affects(entity)
                        && entity.distanceToSqr(center) <= areaRadius * areaRadius)) {
            hit(target);
        }
        if (getFlightFx() != null) {
            //  V2: o efeito (com o raio da explosão) traz o som
            if (impactFx != null) {
                FxNet.play(serverLevel, impactFx, center, bounce, areaRadius, null, getOwner(), List.of());
            }
            return;
        }
        if (impactFx != null) {
            // Com efeito da pasta fx, ele substitui as partículas fixas (o som continua abaixo).
            FxNet.play(serverLevel, impactFx, center, getDeltaMovement());
        } else {
            ParticleOptions burst = switch (element) {
                case WATER -> ParticleTypes.SPLASH;
                case EARTH -> EARTH_DUST;
                default -> ParticleTypes.DRAGON_BREATH;
            };
            serverLevel.sendParticles(ParticleTypes.EXPLOSION, center.x, center.y, center.z, 1, 0, 0, 0, 0);
            serverLevel.sendParticles(burst, center.x, center.y, center.z, 40,
                    areaRadius / 2, areaRadius / 3, areaRadius / 2, 0.02);
        }
        serverLevel.playSound(null, center.x, center.y, center.z, SoundEvents.GENERIC_EXPLODE,
                SoundSource.PLAYERS, 0.6F, 1.4F);
    }

    /** Projéteis são efêmeros: não são salvos no mundo. */
    @Override
    public boolean shouldBeSaved() {
        return false;
    }
}
