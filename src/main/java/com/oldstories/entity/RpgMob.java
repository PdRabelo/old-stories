package com.oldstories.entity;

import java.util.HashMap;
import java.util.Iterator;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.UUID;
import java.util.function.Predicate;

import javax.annotation.Nullable;

import com.oldstories.entity.goal.LeashedMeleeAttackGoal;
import com.oldstories.entity.goal.ReturnHomeGoal;
import com.oldstories.entity.goal.UseAbilityGoal;
import com.oldstories.mob.MobBehavior;
import com.oldstories.mob.MobDefinition;
import com.oldstories.mob.MobSounds;
import com.oldstories.mob.fx.SoundSpec;
import com.oldstories.registry.ModEffects;
import com.oldstories.zone.SpawnZone;

import net.minecraft.core.BlockPos;
import net.minecraft.network.chat.Component;
import net.minecraft.network.syncher.EntityDataAccessor;
import net.minecraft.network.syncher.EntityDataSerializers;
import net.minecraft.network.syncher.SynchedEntityData;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.ai.attributes.AttributeInstance;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.ai.goal.FloatGoal;
import net.minecraft.world.entity.ai.goal.Goal;
import net.minecraft.world.entity.ai.goal.LookAtPlayerGoal;
import net.minecraft.world.entity.ai.goal.RandomLookAroundGoal;
import net.minecraft.world.entity.ai.goal.RandomStrollGoal;
import net.minecraft.world.entity.ai.goal.RangedBowAttackGoal;
import net.minecraft.world.entity.ai.goal.target.HurtByTargetGoal;
import net.minecraft.world.entity.ai.goal.target.NearestAttackableTargetGoal;
import net.minecraft.world.entity.monster.Monster;
import net.minecraft.world.entity.monster.RangedAttackMob;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.entity.projectile.AbstractArrow;
import net.minecraft.world.entity.projectile.Arrow;
import net.minecraft.world.entity.projectile.ProjectileUtil;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;

/**
 * Mob genérico do mod. Uma única entidade; o que muda entre mobs vem da {@link MobDefinition} (JSON).
 * Não é salvo no mundo: mobs vêm das zonas de spawn, que os recriam quando necessário.
 */
public class RpgMob extends Monster implements RangedAttackMob, TexturedHumanoid {
    private static final EntityDataAccessor<String> DATA_TEXTURE =
            SynchedEntityData.defineId(RpgMob.class, EntityDataSerializers.STRING);

    /** Velocidade das flechas; o dano final da flecha é velocidade × dano base. */
    private static final float ARROW_VELOCITY = 1.6F;
    /** Passou deste tempo tentando voltar para casa, teleporta. */
    private static final int RETURN_HOME_TIMEOUT_TICKS = 200;

    /** A cada quantos ticks o alvo é reavaliado pela tabela de agro. */
    private static final int THREAT_CHECK_TICKS = 10;
    /** A cada quantos ticks a placa de nome (com a vida) é atualizada. */
    private static final int NAMEPLATE_UPDATE_TICKS = 4;

    private int shownHealth = -1;

    private MobDefinition definition;
    /** Id da definição (ex.: oldstories:wolf), usado pelas quests de matar. */
    private ResourceLocation mobId;
    private BlockPos home;
    /** Área do acampamento. A coleira conta a partir da borda dela. */
    private AABB territory;
    private int leashRange = SpawnZone.DEFAULT_LEASH_RANGE;
    private boolean returningHome;
    private int returningTicks;
    /** Agro: dano causado por cada jogador. O mob persegue quem causou mais. */
    private final Map<UUID, Float> threat = new HashMap<>();
    /** Agro a mais que não é dano (a provocação que acabou): conta para o alvo, nunca para o crédito da morte. */
    private final Map<UUID, Float> grudge = new HashMap<>();
    /** Provocado: o alvo fica preso neste jogador até {@link #tauntedUntil} (tick do mundo). */
    private UUID taunter;
    private long tauntedUntil;

    /** Não começa golpe nem habilidade até este tick do mundo (teve o golpe cortado pelo Golpe de Escudo). */
    private long silencedUntil;
    /** Nas mãos de um jogador, ou voando do arremesso: sem IA. Quem prende e solta é o {@code combat.melee.HurlServer}. */
    private boolean held;

    // Não precisa de setPersistenceRequired(): removeWhenFarAway() retorna false, então o mob nunca some sozinho.
    public RpgMob(EntityType<? extends RpgMob> type, Level level) {
        super(type, level);
    }

    public static AttributeSupplier.Builder createAttributes() {
        return Monster.createMonsterAttributes()
                .add(Attributes.MAX_HEALTH, 20)
                .add(Attributes.ATTACK_DAMAGE, 2)
                .add(Attributes.MOVEMENT_SPEED, 0.25)
                .add(Attributes.FOLLOW_RANGE, 16)
                .add(Attributes.FLYING_SPEED, 0.3);
    }

    @Override
    protected void defineSynchedData(SynchedEntityData.Builder builder) {
        super.defineSynchedData(builder);
        builder.define(DATA_TEXTURE, DEFAULT_TEXTURE);
    }

    /** Os objetivos de IA dependem do comportamento, então são adicionados em {@link #applyDefinition}. */
    @Override
    protected void registerGoals() {
    }

    public ResourceLocation getMobId() {
        return mobId;
    }

    /**
     * Configura o mob a partir da definição. Chamar uma única vez, antes de adicionar ao mundo
     * (uma segunda chamada duplicaria os objetivos de IA).
     */
    public void applyDefinition(ResourceLocation mobId, MobDefinition definition) {
        if (this.definition != null) {
            throw new IllegalStateException("applyDefinition chamado duas vezes no mesmo mob");
        }
        this.definition = definition;
        this.mobId = mobId;

        setBaseAttribute(Attributes.MAX_HEALTH, definition.health());
        setBaseAttribute(Attributes.ATTACK_DAMAGE, definition.damage());
        setBaseAttribute(Attributes.MOVEMENT_SPEED, definition.speed());
        setBaseAttribute(Attributes.FOLLOW_RANGE, definition.followRange());
        setBaseAttribute(Attributes.KNOCKBACK_RESISTANCE, definition.defenses().knockbackResistance());
        setBaseAttribute(Attributes.SCALE, definition.scale());
        setHealth(getMaxHealth());

        entityData.set(DATA_TEXTURE, pickTexture(definition).toString());
        updateNameplate();

        definition.mainHand().ifPresent(item -> setItemSlot(EquipmentSlot.MAINHAND, new ItemStack(item)));
        setDropChance(EquipmentSlot.MAINHAND, 0F);

        // Quem nada ("swim") não boia: fica dentro d'água.
        boolean swimmer = definition.swim().isPresent();
        if (!swimmer) {
            goalSelector.addGoal(0, new FloatGoal(this));
        }
        goalSelector.addGoal(1, new ReturnHomeGoal(this, definition.movement().returnHome()));
        if (!definition.abilities().isEmpty()) {
            goalSelector.addGoal(2, new UseAbilityGoal(this, definition.abilities()));
        }
        if (definition.behavior() == MobBehavior.RANGED) {
            goalSelector.addGoal(3, new RangedBowAttackGoal<>(this, 1.0, definition.attackIntervalTicks(),
                    definition.attackRange()));
        } else {
            goalSelector.addGoal(3, createMeleeGoal());
        }
        goalSelector.addGoal(5, createStrollGoal());
        goalSelector.addGoal(6, new LookAtPlayerGoal(this, Player.class, 8F));
        goalSelector.addGoal(7, new RandomLookAroundGoal(this));

        // O alerta por dano só chega a mobs da mesma família (sem família: só a quem também não tem), e não a quem
        // dorme: a estátua acorda pelas regras do poleiro, não por ser "alertada".
        // O mob neutro ("temperament") não caça e não chama ninguém na hora: a alcateia dele vem pelo uivo.
        boolean neutral = definition.temperament().isPresent();
        HurtByTargetGoal hurtBy = new HurtByTargetGoal(this) {
            @Override
            protected void alertOther(Mob other, LivingEntity target) {
                if (other instanceof RpgMob rpg && java.util.Objects.equals(rpg.getFamily(), RpgMob.this.getFamily())
                        && !(rpg instanceof GeoRpgMob geo && geo.isDormant())) {
                    super.alertOther(other, target);
                }
            }

            @Override
            public boolean canContinueToUse() {
                return super.canContinueToUse() || keepsChasing(getTarget());
            }
        };
        targetSelector.addGoal(1, neutral ? hurtBy : hurtBy.setAlertOthers());
        if (!neutral) {
            // Quem nada só caça quem está na água.
            targetSelector.addGoal(2, swimmer
                    ? new HuntPlayerGoal(this, LivingEntity::isInWater)
                    : new HuntPlayerGoal(this, null));
        }
    }

    /** Caça quem vê no "follow_range" e, se foi ferido por ele, não larga ao passar dessa distância. */
    private static final class HuntPlayerGoal extends NearestAttackableTargetGoal<Player> {
        private final RpgMob rpgMob;

        HuntPlayerGoal(RpgMob mob, @Nullable Predicate<LivingEntity> only) {
            super(mob, Player.class, 10, true, false, only);
            this.rpgMob = mob;
        }

        @Override
        public boolean canContinueToUse() {
            return super.canContinueToUse() || rpgMob.keepsChasing(rpgMob.getTarget());
        }
    }

    // --- Sons próprios ("sounds" no JSON); o que faltar fica com o padrão de monstro ---

    private Optional<MobSounds> ownSounds() {
        return definition == null ? Optional.empty() : definition.sounds();
    }

    @Override
    public void playAmbientSound() {
        Optional<SoundSpec> own = ownSounds().flatMap(MobSounds::ambient);
        if (own.isEmpty()) {
            super.playAmbientSound();
        } else if (getTarget() == null) {
            // em luta quem fala são os sons dos golpes
            own.get().play(level(), this);
        }
    }

    @Override
    public int getAmbientSoundInterval() {
        return ownSounds().map(MobSounds::ambientIntervalTicks).orElseGet(super::getAmbientSoundInterval);
    }

    @Override
    protected void playHurtSound(DamageSource source) {
        Optional<SoundSpec> own = ownSounds().flatMap(MobSounds::hurt);
        if (own.isEmpty()) {
            super.playHurtSound(source);
        } else {
            own.get().play(level(), this);
        }
    }

    @Override
    protected void playStepSound(BlockPos pos, net.minecraft.world.level.block.state.BlockState state) {
        Optional<SoundSpec> own = ownSounds().flatMap(MobSounds::step);
        if (own.isEmpty()) {
            super.playStepSound(pos, state);
        } else {
            own.get().play(level(), this);
        }
    }

    @Override
    protected SoundEvent getDeathSound() {
        return ownSounds().flatMap(MobSounds::death).map(SoundSpec::sound).orElseGet(super::getDeathSound);
    }

    /** Troca a textura em jogo (a segunda fase de um mob). */
    protected void setTexture(String texture) {
        entityData.set(DATA_TEXTURE, texture);
    }

    /** Sorteia a textura entre a do JSON e as "texture_variants" do modelo (cada mob nasce com a sua). */
    private ResourceLocation pickTexture(MobDefinition definition) {
        List<ResourceLocation> variants = definition.model().map(MobDefinition.Model::textureVariants).orElse(List.of());
        if (variants.isEmpty()) {
            return definition.texture();
        }
        int pick = getRandom().nextInt(variants.size() + 1);
        return pick == 0 ? definition.texture() : variants.get(pick - 1);
    }

    /** Família do mob (model.family do JSON), ou null. O alerta por dano e o "rally_cry" só valem dentro dela. */
    public String getFamily() {
        return definition == null ? null : definition.model().flatMap(MobDefinition.Model::family).orElse(null);
    }

    /** Objetivo de passeio. Mobs voadores trocam por um que anda no ar. */
    protected Goal createStrollGoal() {
        return new RandomStrollGoal(this, definition.movement().stroll(), 120);
    }

    /** Objetivo de ataque corpo a corpo. Mobs com animação de ataque trocam por um com telegrafia. */
    protected Goal createMeleeGoal() {
        return new LeashedMeleeAttackGoal(this, chaseSpeed());
    }

    /** Modificador de velocidade da perseguição ("movement.chase" do JSON, padrão 1,15). */
    protected double chaseSpeed() {
        return definition == null ? MobDefinition.Movement.DEFAULT.chase() : definition.movement().chase();
    }

    /** Definição aplicada (null antes de {@link #applyDefinition}). */
    protected MobDefinition getDefinition() {
        return definition;
    }

    private void setBaseAttribute(net.minecraft.core.Holder<net.minecraft.world.entity.ai.attributes.Attribute> attribute,
                                  double value) {
        AttributeInstance instance = getAttribute(attribute);
        if (instance != null) {
            instance.setBaseValue(value);
        }
    }

    /**
     * Define a casa e o território do mob. Ele passeia dentro do território e, se for puxado
     * além de {@code leashRange} blocos da borda, desiste, cura e volta para casa.
     */
    public void setHome(BlockPos home, AABB territory, int leashRange) {
        this.home = home.immutable();
        this.territory = territory;
        this.leashRange = leashRange;
        Vec3 center = territory.getCenter();
        int wanderRadius = (int) Math.max(8, Math.max(territory.getXsize(), territory.getZsize()) / 2);
        restrictTo(BlockPos.containing(center.x, home.getY(), center.z), wanderRadius);
    }

    // --- Voltar para casa (como em MMOs: puxou longe demais, o mob desiste, cura e volta) ---

    @Override
    protected void customServerAiStep() {
        super.customServerAiStep();
        tickTaunt();
        if (tickCount % NAMEPLATE_UPDATE_TICKS == 0) {
            updateNameplate();
        }
        if (!usesZoneLeash()) {
            // Volta própria (poleiro): só o agro por dano vale aqui.
            if (tickCount % THREAT_CHECK_TICKS == 0) {
                updateTargetFromThreat();
            }
            return;
        }
        if (home == null || territory == null) {
            return;
        }
        if (!returningHome && distanceSqrOutsideTerritory() > (double) leashRange * leashRange) {
            startReturningHome();
        }
        if (returningHome) {
            setTarget(null);
            // Voltando não revida; então também não perde vida: senão morria de longe, de costas.
            setHealth(getMaxHealth());
            returningTicks++;
            double homeDistanceSqr = distanceToSqr(home.getX() + 0.5, home.getY(), home.getZ() + 0.5);
            if (homeDistanceSqr < 9) {
                returningHome = false;
            } else if (returningTicks > RETURN_HOME_TIMEOUT_TICKS) {
                teleportTo(home.getX() + 0.5, home.getY(), home.getZ() + 0.5);
                returningHome = false;
            }
        } else if (tickCount % THREAT_CHECK_TICKS == 0) {
            updateTargetFromThreat();
        }
    }

    /** Desiste da luta: esquece quem o feriu, cura e volta para casa. */
    private void startReturningHome() {
        returningHome = true;
        returningTicks = 0;
        clearThreat();
        setTarget(null);
        setHealth(getMaxHealth());
    }

    /**
     * Placa de nome com nível e vida. Fica sempre visível em combate ou quando o mob está ferido;
     * fora disso, só aparece ao mirar nele.
     */
    protected void updateNameplate() {
        if (definition == null) {
            return;
        }
        int health = (int) Math.ceil(getHealth());
        int maxHealth = Math.round(getMaxHealth());
        if (health != shownHealth) {
            shownHealth = health;
            setCustomName(Component.translatable("entity.oldstories.rpg_mob.name_health",
                    definition.name(), definition.level(), health, maxHealth));
        }
        setCustomNameVisible(getTarget() != null || health < maxHealth);
    }

    /** Distância ao quadrado até a borda do território (zero se estiver dentro). */
    private double distanceSqrOutsideTerritory() {
        double dx = Math.max(0, Math.max(territory.minX - getX(), getX() - territory.maxX));
        double dy = Math.max(0, Math.max(territory.minY - getY(), getY() - territory.maxY));
        double dz = Math.max(0, Math.max(territory.minZ - getZ(), getZ() - territory.maxZ));
        return dx * dx + dy * dy + dz * dz;
    }

    // --- Preso e calado (skills corporais do Guerreiro) ---

    /** Não ataca por {@code ticks}. Vale o prazo maior. */
    public void silence(int ticks) {
        silencedUntil = Math.max(silencedUntil, level().getGameTime() + ticks);
    }

    public boolean isSilenced() {
        return held || level().getGameTime() < silencedUntil;
    }

    public void setHeld(boolean held) {
        this.held = held;
    }

    public boolean isHeld() {
        return held;
    }

    /** Agarrado não pensa, não anda e não gira. */
    @Override
    protected boolean isImmobile() {
        return held || super.isImmobile();
    }

    /** O golpe de quem não tem linha do tempo (humanoide) passa por aqui. */
    @Override
    public boolean doHurtTarget(net.minecraft.world.entity.Entity target) {
        boolean landed = !isSilenced() && super.doHurtTarget(target);
        if (com.oldstories.lab.LabTap.active() && !(this instanceof GeoRpgMob) && target instanceof LivingEntity victim) {
            com.oldstories.lab.LabTap.swing(this, victim, landed, false);
        }
        return landed;
    }

    // --- Agro por dano ---

    /** Chamado quando um jogador causa dano a este mob. */
    public void addThreat(Player player, float damage) {
        if (!returningHome && damage > 0) {
            threat.merge(player.getUUID(), damage, Float::sum);
        }
    }

    /** Até onde persegue quem o feriu: "chase_range" do JSON, ou 2x o "follow_range" se for maior. */
    private double chaseRange() {
        double range = definition == null ? 0 : definition.movement().chaseRange();
        return Math.max(range, getAttributeValue(Attributes.FOLLOW_RANGE) * 2);
    }

    /** O alvo é um jogador que o feriu e ainda está dentro do {@link #chaseRange}? Então ele não larga. */
    protected boolean keepsChasing(@Nullable LivingEntity target) {
        double range = chaseRange();
        return target instanceof Player player && threat.containsKey(player.getUUID()) && player.isAlive()
                && !player.isCreative() && !player.isSpectator() && !returningHome && canAttack(player)
                && distanceToSqr(player) <= range * range;
    }

    /**
     * Persegue o jogador que causou mais dano e ainda é um alvo válido. Se quem ele perseguia passou do
     * {@link #chaseRange} e não sobrou ninguém, desiste: cura e volta para casa (com poleiro, a volta é a dele).
     */
    private void updateTargetFromThreat() {
        if (threat.isEmpty() || taunter != null) {
            return;
        }
        double maxDistance = chaseRange();
        boolean lostTarget = false;
        Player best = null;
        float bestThreat = 0;
        Iterator<Map.Entry<UUID, Float>> it = threat.entrySet().iterator();
        while (it.hasNext()) {
            Map.Entry<UUID, Float> entry = it.next();
            Player player = level().getPlayerByUUID(entry.getKey());
            if (player == null || !player.isAlive() || player.isSpectator() || player.isCreative()
                    || distanceToSqr(player) > maxDistance * maxDistance) {
                lostTarget |= player != null && player.isAlive() && player == getTarget();
                it.remove();
                grudge.remove(entry.getKey());
                continue;
            }
            float value = aggro(entry);
            if (value > bestThreat) {
                best = player;
                bestThreat = value;
            }
        }
        if (best != null) {
            if (getTarget() != best) {
                setTarget(best);
            }
        } else if (lostTarget) {
            if (usesZoneLeash() && home != null) {
                startReturningHome();
            } else {
                setTarget(null);
            }
        }
    }

    /**
     * Jogador que causou mais dano a este mob e ainda está no mundo.
     * Se ninguém estiver na tabela de agro, retorna {@code fallback} (normalmente quem deu o último golpe).
     */
    public ServerPlayer getTopDamageDealer(ServerPlayer fallback) {
        ServerPlayer best = null;
        float bestDamage = 0;
        for (Map.Entry<UUID, Float> entry : threat.entrySet()) {
            if (level().getPlayerByUUID(entry.getKey()) instanceof ServerPlayer player && player.isAlive()
                    && entry.getValue() > bestDamage) {
                best = player;
                bestDamage = entry.getValue();
            }
        }
        return best != null ? best : fallback;
    }

    public boolean isReturningHome() {
        return returningHome;
    }

    /**
     * Usa a coleira da zona (puxou longe, cura na hora e volta para casa)? Mobs com volta própria
     * (o poleiro dormente do {@link GeoRpgMob}) desligam, para os dois sistemas não brigarem.
     */
    protected boolean usesZoneLeash() {
        return true;
    }

    /** Esquece a tabela de agro (o mob desistiu da luta). */
    protected void clearThreat() {
        threat.clear();
        grudge.clear();
        if (taunter != null) {
            taunter = null;
            removeEffect(ModEffects.TAUNTED);
        }
    }

    // --- Provocação (Brado do Guerreiro; quem chama é o spell.Taunts) ---

    private float aggro(Map.Entry<UUID, Float> entry) {
        return entry.getValue() + grudge.getOrDefault(entry.getKey(), 0F);
    }

    /** Pode ouvir uma provocação agora? Quem dorme, desistiu ou volta para casa não ouve. */
    protected boolean canHearTaunt(Player player) {
        return isAlive() && !returningHome && canAttack(player) && !player.isCreative() && !player.isSpectator();
    }

    /**
     * Prende o alvo em {@code player} por {@code ticks}, por cima da tabela de agro. As coleiras continuam valendo: puxado
     * longe demais, o mob desiste e a provocação acaba junto. Devolve falso se ele não ouviu.
     */
    public boolean taunt(Player player, int ticks) {
        if (!canHearTaunt(player)) {
            return false;
        }
        taunter = player.getUUID();
        tauntedUntil = level().getGameTime() + ticks;
        threat.putIfAbsent(taunter, 0F);
        setTarget(player);
        removeEffect(ModEffects.TAUNTED);               // o de outro provocador pode ser mais longo que este
        addEffect(new MobEffectInstance(ModEffects.TAUNTED, ticks, 0, false, false, false));
        return true;
    }

    /** Responde à provocação com a própria voz (a de parado; em luta ela não toca sozinha). */
    public void answerTaunt() {
        Optional<SoundSpec> own = ownSounds().flatMap(MobSounds::ambient);
        if (own.isPresent()) {
            own.get().play(level(), this);
        } else {
            super.playAmbientSound();
        }
    }

    private void tickTaunt() {
        if (taunter == null) {
            return;
        }
        Player player = level().getPlayerByUUID(taunter);
        double range = chaseRange();
        if (player == null || !player.isAlive() || !canHearTaunt(player) || distanceToSqr(player) > range * range
                || level().getGameTime() >= tauntedUntil) {
            endTaunt();
        } else if (getTarget() != player) {
            setTarget(player);
        }
    }

    /** Acabou: quem provocou fica empatado (um fio à frente) com o maior agro; quem bater mais que isso toma o alvo. */
    private void endTaunt() {
        UUID who = taunter;
        taunter = null;
        removeEffect(ModEffects.TAUNTED);
        float own = threat.getOrDefault(who, 0F);
        float top = own;
        for (Map.Entry<UUID, Float> entry : threat.entrySet()) {
            if (!entry.getKey().equals(who)) {
                top = Math.max(top, aggro(entry));
            }
        }
        grudge.merge(who, top - own + 0.01F, Math::max);
    }

    /** Provocado, só um alvo serve; largar (null) continua podendo, e o {@link #tickTaunt} retoma. */
    @Override
    public void setTarget(@Nullable LivingEntity target) {
        if (taunter != null && target != null && !target.getUUID().equals(taunter)) {
            return;
        }
        super.setTarget(target);
    }

    public BlockPos getHome() {
        return home;
    }

    // --- Ataque à distância ---

    @Override
    public void performRangedAttack(LivingEntity target, float power) {
        if (isSilenced()) {
            return;
        }
        ItemStack weapon = getItemInHand(ProjectileUtil.getWeaponHoldingHand(this, item -> item == Items.BOW));
        Arrow arrow = new Arrow(level(), this, new ItemStack(Items.ARROW), weapon);
        double dx = target.getX() - getX();
        double dy = target.getY(0.3333) - arrow.getY();
        double dz = target.getZ() - getZ();
        double horizontal = Math.sqrt(dx * dx + dz * dz);
        arrow.shoot(dx, dy + horizontal * 0.2, dz, ARROW_VELOCITY, 6F);
        arrow.setBaseDamage(definition == null ? 2 : definition.damage() / ARROW_VELOCITY);
        arrow.pickup = AbstractArrow.Pickup.DISALLOWED;
        playSound(SoundEvents.SKELETON_SHOOT, 1.0F, 1.0F / (getRandom().nextFloat() * 0.4F + 0.8F));
        level().addFreshEntity(arrow);
        com.oldstories.lab.LabTap.swing(this, target, false, true);
    }

    // --- Drops e XP (vêm da definição) ---

    @Override
    protected void dropCustomDeathLoot(ServerLevel level, DamageSource damageSource, boolean recentlyHit) {
        dropSpoils(getKillCredit(), net.minecraft.world.phys.Vec3.ZERO);
    }

    /** Solta o que a definição manda, a {@code aside} do corpo: na morte, ou no fim de quem perde sem morrer (o chefe de joelhos). */
    protected void dropSpoils(@Nullable LivingEntity winner, net.minecraft.world.phys.Vec3 aside) {
        if (definition == null) {
            return;
        }
        int luck = com.oldstories.equipment.Rolling.luckOf(winner);
        for (MobDefinition.Drop drop : definition.drops()) {
            if (getRandom().nextFloat() < drop.chance()) {
                int max = Math.max(drop.min(), drop.max());
                int count = drop.min() + getRandom().nextInt(max - drop.min() + 1);
                if (count > 0) {
                    ItemStack stack = drop.items().get(getRandom().nextInt(drop.items().size())).copyWithCount(count);
                    var fallen = spawnAtLocation(com.oldstories.equipment.Rolling.roll(stack, getRandom(), drop.least(), luck));
                    if (fallen != null) {
                        fallen.setPos(fallen.position().add(aside));
                    }
                }
            }
        }
    }

    /** XP do mod (não a XP vanilla) dada a quem mata. */
    public int getRpgXp() {
        return definition == null ? 0 : definition.xp();
    }

    /** Moedas dadas a quem mata: sorteadas entre coins_min e coins_max do JSON. */
    public int rollCoins() {
        if (definition == null) {
            return 0;
        }
        int min = Math.max(0, definition.rewards().coinsMin());
        int max = Math.max(min, definition.rewards().coinsMax());
        return min + getRandom().nextInt(max - min + 1);
    }

    /** Defesa reduz o dano físico recebido: dano × 100 / (100 + defesa). */
    public float getDefense() {
        return definition == null ? 0 : definition.defenses().defense();
    }

    /** Resistência reduz o dano mágico recebido, na mesma conta (docs/EQUIPAMENTO.md 3.3). */
    public float getResistance() {
        return definition == null ? 0 : definition.defenses().magicResistance();
    }

    /** Evasão: o golpe físico do jogador erra contra a precisão dele. */
    public float getEvasion() {
        return definition == null ? 0 : definition.defenses().evasion();
    }

    /** O porte ({@code small}, {@code medium}, {@code large}, {@code boss}): quem cai e quanto dura o atordoamento. */
    public String getSize() {
        return definition == null ? "medium" : definition.defenses().size();
    }

    /** A natureza (GDD 9.4), ou "" (nenhuma): resiste a certos efeitos de arma. */
    public String getNature() {
        return definition == null ? "" : definition.defenses().nature();
    }

    // --- Cliente ---

    @Override
    public String getTexture() {
        return entityData.get(DATA_TEXTURE);
    }

    // --- Persistência: mobs não são salvos; as zonas os recriam. ---

    @Override
    public boolean shouldBeSaved() {
        return false;
    }

    @Override
    public boolean removeWhenFarAway(double distanceToClosestPlayer) {
        return false;
    }
}
