package com.oldstories.entity;

import javax.annotation.Nullable;

import com.oldstories.network.ClientBridge;
import com.oldstories.registry.ModEntities;

import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.syncher.EntityDataAccessor;
import net.minecraft.network.syncher.EntityDataSerializers;
import net.minecraft.network.syncher.SynchedEntityData;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.Vec3;

/**
 * Efeito de skill que dura ou anda (furacão, lamaçal, tempestade, telegrafia), docs/FORJA_EFEITOS_V2.md seção 4.
 * Uma entidade sem colisão nem física: o jogo já sincroniza a posição, rastreia quem está perto e manda tudo para
 * quem chega depois. Ela só carrega poucos números (id do visual, semente, tick de início, raio, dono); quem
 * calcula o jogo é a {@code SkillRun}, e quem desenha é o cliente ({@code FxClient}, a partir do tick da zona).
 *
 * <p>Não é salva (zonas duram segundos). Se nenhuma skill a "tocar" por alguns ticks (servidor reiniciou a skill,
 * comando /kill na skill...), some sozinha. No cliente, quando ela some, o visual toca a saída e termina.
 */
public class SpellZone extends Entity {
    private static final EntityDataAccessor<String> DATA_FX =
            SynchedEntityData.defineId(SpellZone.class, EntityDataSerializers.STRING);
    private static final EntityDataAccessor<Long> DATA_SEED =
            SynchedEntityData.defineId(SpellZone.class, EntityDataSerializers.LONG);
    private static final EntityDataAccessor<Long> DATA_START =
            SynchedEntityData.defineId(SpellZone.class, EntityDataSerializers.LONG);
    private static final EntityDataAccessor<Float> DATA_RADIUS =
            SynchedEntityData.defineId(SpellZone.class, EntityDataSerializers.FLOAT);
    private static final EntityDataAccessor<Integer> DATA_OWNER =
            SynchedEntityData.defineId(SpellZone.class, EntityDataSerializers.INT);

    /** Ticks sem a skill tocar a zona antes de ela sumir sozinha. */
    private static final int ORPHAN_TICKS = 5;

    private int untouched;

    /** Visual desta zona no cliente (guardado pelo {@code FxClient}; Object para a classe comum não citar o cliente). */
    @Nullable public Object clientFx;

    private double lerpX;
    private double lerpY;
    private double lerpZ;
    private int lerpSteps;

    public SpellZone(EntityType<? extends SpellZone> type, Level level) {
        super(type, level);
        this.noPhysics = true;
    }

    /** Cria a zona no servidor, virada para {@code forward}. */
    public static SpellZone spawn(ServerLevel level, Vec3 pos, Vec3 forward, ResourceLocation fx, float radius,
                                  long seed, @Nullable Entity owner) {
        SpellZone zone = new SpellZone(ModEntities.SPELL_ZONE.get(), level);
        zone.setPos(pos);
        zone.setYRot((float) Math.toDegrees(Math.atan2(-forward.x, forward.z)));
        zone.entityData.set(DATA_FX, fx.toString());
        zone.entityData.set(DATA_SEED, seed);
        zone.entityData.set(DATA_START, level.getGameTime());
        zone.entityData.set(DATA_RADIUS, radius);
        zone.entityData.set(DATA_OWNER, owner == null ? -1 : owner.getId());
        level.addFreshEntity(zone);
        return zone;
    }

    @Override
    protected void defineSynchedData(SynchedEntityData.Builder builder) {
        builder.define(DATA_FX, "");
        builder.define(DATA_SEED, 0L);
        builder.define(DATA_START, 0L);
        builder.define(DATA_RADIUS, 1F);
        builder.define(DATA_OWNER, -1);
    }

    @Nullable
    public ResourceLocation getFx() {
        String fx = entityData.get(DATA_FX);
        return fx.isEmpty() ? null : ResourceLocation.tryParse(fx);
    }

    public long getSeed() {
        return entityData.get(DATA_SEED);
    }

    /** Tick do mundo (servidor) em que a zona nasceu: o relógio do visual. */
    public long getStart() {
        return entityData.get(DATA_START);
    }

    public float getRadius() {
        return entityData.get(DATA_RADIUS);
    }

    public void setRadius(float radius) {
        entityData.set(DATA_RADIUS, radius);
    }

    public int getOwnerId() {
        return entityData.get(DATA_OWNER);
    }

    /** Frente da zona (da rotação), para a base do visual. */
    public Vec3 forward() {
        double yaw = Math.toRadians(getYRot());
        return new Vec3(-Math.sin(yaw), 0, Math.cos(yaw));
    }

    /** A skill dona ainda cuida desta zona (chamado a cada tick pela {@code SkillRun}). */
    public void touch() {
        untouched = 0;
    }

    @Override
    public void tick() {
        setOldPosAndRot();
        if (level().isClientSide()) {
            if (lerpSteps > 0) {
                setPos(getX() + (lerpX - getX()) / lerpSteps, getY() + (lerpY - getY()) / lerpSteps,
                        getZ() + (lerpZ - getZ()) / lerpSteps);
                lerpSteps--;
            }
            ClientBridge.zoneTick.accept(this);
        } else if (++untouched > ORPHAN_TICKS) {
            discard();
        }
    }

    /** Zona que anda: o cliente desliza até a posição nova em vez de saltar. */
    @Override
    public void lerpTo(double x, double y, double z, float yRot, float xRot, int steps) {
        lerpX = x;
        lerpY = y;
        lerpZ = z;
        lerpSteps = Math.max(1, steps);
    }

    @Override
    public double lerpTargetX() {
        return lerpSteps > 0 ? lerpX : getX();
    }

    @Override
    public double lerpTargetY() {
        return lerpSteps > 0 ? lerpY : getY();
    }

    @Override
    public double lerpTargetZ() {
        return lerpSteps > 0 ? lerpZ : getZ();
    }

    @Override
    public boolean isAttackable() {
        return false;
    }

    @Override
    public boolean hurt(DamageSource source, float amount) {
        return false;
    }

    @Override
    public boolean ignoreExplosion(net.minecraft.world.level.Explosion explosion) {
        return true;
    }

    @Override
    public boolean shouldBeSaved() {
        return false;
    }

    @Override
    protected void readAdditionalSaveData(CompoundTag tag) {
    }

    @Override
    protected void addAdditionalSaveData(CompoundTag tag) {
    }
}
