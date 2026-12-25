package com.oldstories.combat.melee;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.Objects;
import java.util.UUID;
import java.util.concurrent.ConcurrentHashMap;

import javax.annotation.Nullable;

import com.oldstories.OldStories;
import com.oldstories.fx.FxNet;
import com.oldstories.player.CharacterStats;
import com.oldstories.player.PlayerStatsManager;
import com.oldstories.registry.ModEffects;
import com.oldstories.skill.SkillManager;

import net.minecraft.core.Holder;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.tags.DamageTypeTags;
import net.minecraft.tags.TagKey;
import net.minecraft.world.effect.MobEffect;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.phys.Vec3;
import net.neoforged.bus.api.EventPriority;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.neoforge.event.entity.living.LivingDamageEvent;
import net.neoforged.neoforge.event.entity.living.LivingDeathEvent;
import net.neoforged.neoforge.event.entity.living.LivingHealEvent;
import net.neoforged.neoforge.event.entity.living.LivingKnockBackEvent;
import net.neoforged.neoforge.event.entity.living.MobEffectEvent;
import net.neoforged.neoforge.event.entity.player.PlayerEvent;
import net.neoforged.neoforge.event.level.ExplosionKnockbackEvent;
import net.neoforged.neoforge.event.tick.PlayerTickEvent;

/**
 * Os estados do Guerreiro no servidor ({@link StateSpec}): Lâmina Faminta, Último Suspiro e Inabalável, e o Sangue Quente, que
 * também depende da vida de agora. Cada estado é um efeito do mod com a conta aqui: tirado o efeito (leite, comando, morte), o
 * estado acaba. O que ele soma nos números do personagem vai por {@code PlayerStats.setPassing}, e daí para o cliente.
 */
public final class WarriorStates {
    private WarriorStates() {}

    /** O que o Inabalável recusa. */
    private static final TagKey<MobEffect> CONTROL = TagKey.create(Registries.MOB_EFFECT,
            ResourceLocation.fromNamespaceAndPath(OldStories.MODID, "crowd_control"));
    private static final int BEAT_EVERY = 20;
    /** A ponta da arma em {@code player:blade}, e o punho em {@code player:arm}. */
    private static final Vec3 BLADE_TIP = new Vec3(16, 0, 0);
    /** Recusas seguidas soltam um aviso só. */
    private static final int PROC_EVERY = 5;

    private static final class Active {
        final StateSpec spec;
        long until;
        /** Último Suspiro: a vida que voltou enquanto durou. */
        float healed;
        boolean forgiven;
        long lastBeat = Long.MIN_VALUE / 2;
        long lastProc = Long.MIN_VALUE / 2;
        /** A arma em que os laços estão, e eles. */
        @Nullable ResourceLocation blade;
        List<BoneFx> held = List.of();
        /** Quando o próximo coração bate (0 = nenhum marcado). */
        long beatAt;
        boolean beatOff;
        /** Quando o farrapo chega na lâmina de cada mão (0 = nenhum no ar). */
        final long[] landAt = new long[2];

        Active(StateSpec spec, long until) {
            this.spec = spec;
            this.until = until;
        }
    }

    private static final Map<UUID, Map<String, Active>> ACTIVE = new ConcurrentHashMap<>();
    /** A vida do alvo antes do golpe que está passando (o hurt é síncrono, no fio do servidor). */
    private static final Map<Integer, Float> BEFORE = new HashMap<>();

    private static Holder<MobEffect> effect(String state) {
        return switch (state) {
            case StateSpec.HUNGRY_BLADE -> ModEffects.HUNGRY_BLADE;
            case StateSpec.LAST_BREATH -> ModEffects.LAST_BREATH;
            default -> ModEffects.UNSHAKABLE;
        };
    }

    @Nullable
    private static Active active(LivingEntity entity, String state) {
        Map<String, Active> states = entity instanceof ServerPlayer ? ACTIVE.get(entity.getUUID()) : null;
        Active a = states == null ? null : states.get(state);
        return a != null && entity.level().getGameTime() < a.until && entity.hasEffect(effect(state)) ? a : null;
    }

    /** Nada atordoa, empurra nem corta o preparo deste jogador agora. */
    public static boolean unshakable(LivingEntity entity) {
        return active(entity, StateSpec.UNSHAKABLE) != null;
    }

    // --- Começo e fim ---

    public static void start(ServerPlayer player, StateSpec spec) {
        Map<String, Active> states = ACTIVE.computeIfAbsent(player.getUUID(), k -> new HashMap<>());
        Active old = states.remove(spec.state());
        if (old != null) {
            finish(player, old);
        }
        Active a = new Active(spec, player.level().getGameTime() + spec.ticks());
        states.put(spec.state(), a);
        show(player, a);
        spec.fx().ifPresent(fx -> FxNet.play(player.serverLevel(), fx, player.position(), facing(player), 0F, null, player,
                List.of()));
        loop(player, a);
        if (spec.state().equals(StateSpec.UNSHAKABLE)) {
            List<Holder<MobEffect>> held = new ArrayList<>();
            player.getActiveEffects().forEach(e -> {
                if (e.getEffect().is(CONTROL)) {
                    held.add(e.getEffect());
                }
            });
            held.forEach(player::removeEffect);
        }
        spec.push().ifPresent(push -> {
            double reach = push.radius() + 3.0;
            for (LivingEntity t : player.level().getEntitiesOfClass(LivingEntity.class,
                    player.getBoundingBox().inflate(reach, 2.0, reach), t -> MeleeStrike.isTarget(player, t))) {
                if (t.position().subtract(player.position()).horizontalDistance() - t.getBbWidth() / 2.0 <= push.radius()
                        && WeaponEffects.SIZES.indexOf(WeaponEffects.sizeOf(t))
                                <= WeaponEffects.SIZES.indexOf(push.maxSize())) {
                    WeaponEffects.push(player, t, push.distance());
                }
            }
        });
        passing(player);
    }

    private static void show(ServerPlayer player, Active a) {
        player.addEffect(new MobEffectInstance(effect(a.spec.state()), a.spec.ticks(), 0, false, false, a.spec.icon()));
    }

    /** Os laços do estado, presos ao corpo e à arma que está na mão agora. */
    private static void loop(ServerPlayer player, Active a) {
        if (a.spec.attach().isEmpty()) {
            return;
        }
        a.blade = WeaponFamilies.current(player);
        WeaponFamily family = WeaponFamilies.get(a.blade);
        a.held = family == null ? a.spec.attach().stream().filter(f -> f.bone().equals(BoneFx.HEAD) || f.bone().equals(BoneFx.BODY))
                        .toList()
                : BoneFx.resolve(a.spec.attach(), family, null);
        BoneFx.hold(player, a.spec.state(), (int) (a.until - player.level().getGameTime()), a.held);
    }

    private static void unloop(ServerPlayer player, Active a) {
        if (!a.held.isEmpty()) {
            a.held = List.of();
            BoneFx.hold(player, a.spec.state(), 0, List.of());
        }
    }

    /** Quem chega perto depois vê os laços que já estão acesos. */
    @SubscribeEvent
    public static void onStartTracking(PlayerEvent.StartTracking event) {
        if (event.getTarget() instanceof ServerPlayer who && event.getEntity() instanceof ServerPlayer viewer) {
            Map<String, Active> states = ACTIVE.get(who.getUUID());
            if (states != null) {
                states.values().stream().filter(a -> !a.held.isEmpty()).forEach(a -> BoneFx.sendTo(viewer, who, a.spec.state(),
                        (int) (a.until - who.level().getGameTime()), a.held));
            }
        }
    }

    /** O estado acabou, pelo tempo ou porque tiraram o efeito: a conta do Último Suspiro chega aqui. */
    private static void finish(ServerPlayer player, Active a) {
        unloop(player, a);
        player.removeEffect(effect(a.spec.state()));
        float due = a.forgiven ? 0F : bill(a.healed, a.spec.debt());
        if (due > 0F && player.isAlive()) {
            player.setHealth(settle(player.getHealth(), due));
        }
        if (due > 0F || a.spec.debt() <= 0F) {
            a.spec.endFx().ifPresent(fx -> onBody(player, fx));
        }
    }

    // --- As contas do Último Suspiro, sem mundo ---

    /** Quanto do dano passa: a vida para em 1. */
    static float floor(float health, float damage) {
        return Math.min(damage, Math.max(0F, health - 1F));
    }

    static float bill(float healed, float debt) {
        return healed * debt / 100F;
    }

    /** A vida depois da conta: nunca mata, nem dá vida a quem está abaixo de 1. */
    static float settle(float health, float due) {
        return Math.min(health, Math.max(1F, health - due));
    }

    // --- O tick ---

    /** Antes dos outros sistemas do tick: o empurrão recusado não pode cortar preparo nem ir para o cliente. */
    @SubscribeEvent(priority = EventPriority.HIGHEST)
    public static void onPlayerTick(PlayerTickEvent.Post event) {
        if (!(event.getEntity() instanceof ServerPlayer player)) {
            return;
        }
        Map<String, Active> states = ACTIVE.get(player.getUUID());
        if (states != null) {
            long now = player.level().getGameTime();
            for (Active a : List.copyOf(states.values())) {
                if (now >= a.until || !player.isAlive() || !player.hasEffect(effect(a.spec.state()))) {
                    states.remove(a.spec.state(), a);
                    finish(player, a);
                    continue;
                }
                if (!a.spec.attach().isEmpty() && !Objects.equals(a.blade, WeaponFamilies.current(player))) {
                    loop(player, a);
                }
                if (a.beatAt > 0 && now >= a.beatAt) {
                    a.beatAt = 0;
                    a.spec.landing().beatFx().ifPresent(fx -> FxNet.playOnBone(player.serverLevel(), fx, player,
                            a.beatOff ? BoneFx.ARM_OFF : BoneFx.ARM, BLADE_TIP, facing(player), 0F));
                }
                for (int hand = 0; hand < 2; hand++) {
                    if (a.landAt[hand] > 0 && now >= a.landAt[hand]) {
                        a.landAt[hand] = 0;
                        String bone = hand == 0 ? BoneFx.EDGE : BoneFx.EDGE_OFF;
                        a.spec.landing().landFx().ifPresent(fx -> FxNet.playOnBone(player.serverLevel(), fx, player, bone,
                                BLADE_TIP, facing(player), 0F));
                    }
                }
            }
            if (states.isEmpty()) {
                ACTIVE.remove(player.getUUID());
            }
        }
        Active firm = active(player, StateSpec.UNSHAKABLE);
        if (firm != null && player.hurtMarked && !SkillManager.isDodging(player)) {
            Vec3 v = player.getDeltaMovement();
            player.hurtMarked = false;
            player.setDeltaMovement(0, Math.min(v.y, 0.0), 0);
            if (v.horizontalDistance() > 0.05 || v.y > 0.1) {
                refused(player, firm);
            }
        }
        passing(player);
    }

    /** O que os estados e o Sangue Quente somam agora nos números do personagem. */
    private static void passing(ServerPlayer player) {
        var stats = PlayerStatsManager.get(player);
        float speed = 0F;
        Active firm = active(player, StateSpec.UNSHAKABLE);
        Active hungry = active(player, StateSpec.HUNGRY_BLADE);
        Active breath = active(player, StateSpec.LAST_BREATH);
        for (Active a : new Active[] {firm, hungry, breath}) {
            speed += a == null ? 0F : a.spec.attackSpeed();
        }
        if (player.getHealth() < player.getMaxHealth() * 0.25F) {
            speed += stats.stats().get("attack_speed_below_quarter");
        }
        stats.setPassing(speed == 0F ? Map.of() : Map.of("attack_speed", speed));
    }

    /** Quanto o dano físico deste jogador rende agora (estados e Sangue Quente). Etapa do {@code DamagePipeline}. */
    public static float damageFactor(ServerPlayer player) {
        CharacterStats stats = PlayerStatsManager.get(player).stats();
        float more = lowHealth(player.getHealth() / Math.max(1F, player.getMaxHealth()),
                stats.get("damage_below_half"), stats.get("damage_below_quarter"));
        Map<String, Active> states = ACTIVE.get(player.getUUID());
        if (states != null) {
            for (String state : StateSpec.STATES) {
                Active a = active(player, state);
                more += a == null ? 0F : a.spec.damage();
            }
        }
        return 1F + more / 100F;
    }

    /** Sangue Quente: abaixo de metade da vida; abaixo de um quarto soma de novo. */
    static float lowHealth(float share, float half, float quarter) {
        return (share < 0.5F ? half : 0F) + (share < 0.25F ? quarter : 0F);
    }

    // --- Lâmina Faminta ---

    @SubscribeEvent(priority = EventPriority.LOWEST)
    public static void onDamage(LivingDamageEvent.Pre event) {
        LivingEntity victim = event.getEntity();
        if (victim.level().isClientSide) {
            return;
        }
        Active breath = active(victim, StateSpec.LAST_BREATH);
        if (breath != null && !event.getSource().is(DamageTypeTags.BYPASSES_INVULNERABILITY)) {
            float damage = event.getNewDamage();
            float health = victim.getHealth();
            if (damage > floor(health, damage)) {
                event.setNewDamage(floor(health, damage));
                breath.spec.procFx().filter(fx -> due(breath, victim)).ifPresent(fx -> onBody((ServerPlayer) victim, fx));
            }
        }
        if (event.getSource().getEntity() instanceof ServerPlayer player && player != victim
                && active(player, StateSpec.HUNGRY_BLADE) != null) {
            BEFORE.put(victim.getId(), victim.getHealth());
        }
    }

    @SubscribeEvent
    public static void onDamaged(LivingDamageEvent.Post event) {
        LivingEntity victim = event.getEntity();
        Float before = victim.level().isClientSide ? null : BEFORE.remove(victim.getId());
        if (before == null || !(event.getSource().getEntity() instanceof ServerPlayer player)) {
            return;
        }
        Active a = active(player, StateSpec.HUNGRY_BLADE);
        boolean blade = MeleeStrike.isMelee(event.getSource()) && !MeleeStrike.pendingBody();
        if (a == null || !blade && !(a.spec.bleed() && event.getSource().is(WeaponEffects.BLEED))) {
            return;
        }
        float heal = (before - Math.max(0F, victim.getHealth())) * a.spec.heal() / 100F;
        if (heal <= 0F || !player.isAlive()) {
            return;
        }
        player.heal(heal);
        Vec3 from = victim.position().add(0, victim.getBbHeight() * 0.55, 0);
        Vec3 to = chest(player).subtract(from);
        boolean off = blade && MeleeStrike.pendingOff();
        a.spec.procFx().ifPresent(fx -> FxNet.playToBone(player.serverLevel(), fx, from, player,
                off ? BoneFx.BLADE_OFF : BoneFx.BLADE, BLADE_TIP.scale(0.6),
                to.lengthSqr() < 1.0E-4 ? facing(player) : to.normalize(), (float) Math.max(0.5, to.length())));
        long now = player.level().getGameTime();
        if (a.landAt[off ? 1 : 0] == 0) {
            a.landAt[off ? 1 : 0] = now + Math.max(1, a.spec.landing().delay());
        }
        if (now - a.lastBeat >= BEAT_EVERY) {
            a.lastBeat = now;
            a.beatOff = off;
            a.beatAt = now + Math.max(1, a.spec.landing().delay());
        }
    }

    // --- Matar, morrer e curar ---

    @SubscribeEvent(priority = EventPriority.LOWEST)
    public static void onDeath(LivingDeathEvent event) {
        LivingEntity victim = event.getEntity();
        if (victim.level().isClientSide) {
            return;
        }
        if (active(victim, StateSpec.LAST_BREATH) != null
                && !event.getSource().is(DamageTypeTags.BYPASSES_INVULNERABILITY)) {
            event.setCanceled(true);                        // quem matou sem passar pelo dano (setHealth de outro sistema)
            victim.setHealth(1F);
            return;
        }
        if (!(event.getSource().getEntity() instanceof ServerPlayer player) || player == victim) {
            return;
        }
        for (String state : StateSpec.STATES) {
            Active a = active(player, state);
            if (a == null) {
                continue;
            }
            if (a.spec.onKill().equals("forgive")) {
                a.forgiven = true;
            } else if (a.spec.onKill().equals("renew")) {
                a.until = player.level().getGameTime() + a.spec.ticks();
                show(player, a);
                loop(player, a);
            }
        }
    }

    @SubscribeEvent(priority = EventPriority.LOWEST)
    public static void onHeal(LivingHealEvent event) {
        LivingEntity entity = event.getEntity();
        Active a = active(entity, StateSpec.LAST_BREATH);
        if (a != null && event.getAmount() > 0F) {
            a.healed += Math.min(event.getAmount(), Math.max(0F, entity.getMaxHealth() - entity.getHealth()));
        }
    }

    // --- Inabalável ---

    @SubscribeEvent(priority = EventPriority.HIGHEST)
    public static void onApplicable(MobEffectEvent.Applicable event) {
        Active a = active(event.getEntity(), StateSpec.UNSHAKABLE);
        if (a != null && event.getEffectInstance() != null && event.getEffectInstance().getEffect().is(CONTROL)) {
            event.setResult(MobEffectEvent.Applicable.Result.DO_NOT_APPLY);
            refused((ServerPlayer) event.getEntity(), a);
        }
    }

    @SubscribeEvent(priority = EventPriority.HIGHEST)
    public static void onKnockback(LivingKnockBackEvent event) {
        Active a = active(event.getEntity(), StateSpec.UNSHAKABLE);
        if (a != null) {
            event.setCanceled(true);
            refused((ServerPlayer) event.getEntity(), a);
        }
    }

    @SubscribeEvent
    public static void onExplosion(ExplosionKnockbackEvent event) {
        if (event.getAffectedEntity() instanceof ServerPlayer player) {
            Active a = active(player, StateSpec.UNSHAKABLE);
            if (a != null) {
                event.setKnockbackVelocity(Vec3.ZERO);
                refused(player, a);
            }
        }
    }

    private static void refused(ServerPlayer player, Active a) {
        if (due(a, player)) {
            a.spec.procFx().ifPresent(fx -> FxNet.play(player.serverLevel(), fx, player.position(), facing(player), 0F,
                    null, player, List.of()));
        }
    }

    private static boolean due(Active a, LivingEntity entity) {
        long now = entity.level().getGameTime();
        if (now - a.lastProc < PROC_EVERY) {
            return false;
        }
        a.lastProc = now;
        return true;
    }

    private static void onBody(ServerPlayer player, ResourceLocation fx) {
        FxNet.playOnBone(player.serverLevel(), fx, player, BoneFx.BODY, Vec3.ZERO, facing(player), 0F);
    }

    private static Vec3 chest(Player player) {
        return player.position().add(0, player.getBbHeight() * 0.65, 0);
    }

    private static Vec3 facing(Player player) {
        return Vec3.directionFromRotation(0F, player.getYRot());
    }

    // --- Limpeza ---

    /** Sair do jogo não foge da conta: ela é paga antes de o personagem ser salvo. */
    @SubscribeEvent
    public static void onLogout(PlayerEvent.PlayerLoggedOutEvent event) {
        Map<String, Active> states = ACTIVE.remove(event.getEntity().getUUID());
        if (states != null && event.getEntity() instanceof ServerPlayer player) {
            states.values().forEach(a -> finish(player, a));
        }
    }

    @SubscribeEvent
    public static void onRespawn(PlayerEvent.PlayerRespawnEvent event) {
        ACTIVE.remove(event.getEntity().getUUID());
    }

    /** Efeito salvo sem a conta (o servidor caiu no meio): o ícone sozinho mentiria. */
    @SubscribeEvent
    public static void onLogin(PlayerEvent.PlayerLoggedInEvent event) {
        for (String state : StateSpec.STATES) {
            event.getEntity().removeEffect(effect(state));
        }
    }

    /** O laboratório recomeçou: sem estado e sem conta. */
    static void reset(ServerPlayer player) {
        Map<String, Active> states = ACTIVE.remove(player.getUUID());
        if (states != null) {
            states.values().forEach(a -> {
                a.forgiven = true;
                finish(player, a);
            });
        }
    }
}
