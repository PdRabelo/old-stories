package com.oldstories.spell;

import java.util.Iterator;
import java.util.List;
import java.util.Map;
import java.util.WeakHashMap;

import com.oldstories.combat.melee.BossStun;
import com.oldstories.combat.melee.MeleeRules;
import com.oldstories.combat.melee.WeaponEffects;
import com.oldstories.entity.GeoRpgMob;
import com.oldstories.entity.RpgMob;
import com.oldstories.registry.ModEffects;

import net.minecraft.util.Mth;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.ClipContext;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;
import net.neoforged.bus.api.EventPriority;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.neoforge.event.entity.living.LivingFallEvent;
import net.neoforged.neoforge.event.entity.living.MobEffectEvent;
import net.neoforged.neoforge.event.tick.ServerTickEvent;

/**
 * O estado No ar ({@code oldstories:airborne}, docs/CLASSES_MAGO.md 6.2) no servidor. A porta é uma só, o evento do próprio
 * efeito (como o {@link BossStun}): por ela passam a Bolha, o Tremor, o Redemoinho e o comando.
 *
 * <ul>
 * <li>Recusam: chefe e {@code unmovable_mobs} ({@link BossStun#unmovable}), quem não pode ser tirado do lugar agora (enterrado,
 * em pedra, trocando de fase), o golpe que não se corta (o Iai do Campeão) e quem acabou de ser esmagado.
 * <li>Duração: o porte ({@link SpellRules.Airborne}) e os retornos decrescentes de {@code stun_returns}, com contador próprio.
 * <li>O corpo sobe até a altura do nível do efeito, boia e desce no fim. Voador só recebe o estado: não é erguido.
 * <li>Cai sem dano, acabe o efeito sozinho ou seja consumido.
 * </ul>
 *
 * <p>{@link #slam} é o contrário: crava no chão (evento {@code slam}, o Esmagar).
 */
public final class Airborne {
    private Airborne() {}

    /** Ticks depois do fim em que a queda ainda não machuca. */
    private static final int SOFT_TICKS = 60;
    /** Quanto o corpo segue andando para o lado por tick (o empurrão morre logo; o puxão do ciclone é renovado). */
    private static final double DRIFT = 0.85;
    private static final double MAX_RISE = 0.45;
    private static final double MAX_FALL = 0.35;

    private static final class Ride {
        double floor;
        final long since;
        final boolean lifted;
        /** Preso por uma bolha: não desce no fim; quem o solta é ela. */
        boolean heldUp;
        /** Ticks no chão antes de começar a subir (a água ainda fecha), e em quantos sobe (0: o das regras). */
        int delay;
        int rise;

        Ride(double floor, long since, boolean lifted) {
            this.floor = floor;
            this.since = since;
            this.lifted = lifted;
        }
    }

    /** Alguém sendo cravado: parado no alto até {@code dropAt}, e então para baixo. */
    private record Pin(long dropAt, long until, float speed) {}

    private static final Map<LivingEntity, Ride> RIDES = new WeakHashMap<>();
    /** Retornos decrescentes: a última vez que ficou No ar e quantas vieram em seguida (a conta do atordoamento). */
    private static final Map<LivingEntity, long[]> RETURNS = new WeakHashMap<>();
    private static final Map<LivingEntity, Long> SOFT = new WeakHashMap<>();
    private static final Map<LivingEntity, Pin> PINS = new WeakHashMap<>();
    private static boolean reapplying;

    public static boolean is(LivingEntity entity) {
        return entity.hasEffect(ModEffects.AIRBORNE);
    }

    /** Não pega agora, nem encurtado. */
    public static boolean refuses(LivingEntity target) {
        if (BossStun.unmovable(target) || PINS.containsKey(target)) {
            return true;
        }
        return target instanceof RpgMob mob && mob.isHeld() || target instanceof GeoRpgMob geo && !geo.canBeMoved();
    }

    // --- A porta ---

    @SubscribeEvent(priority = EventPriority.HIGH)
    public static void onApplicable(MobEffectEvent.Applicable event) {
        LivingEntity target = event.getEntity();
        MobEffectInstance effect = event.getEffectInstance();
        if (target.level().isClientSide || effect == null || !effect.is(ModEffects.AIRBORNE) || reapplying) {
            return;
        }
        if (refuses(target)) {
            event.setResult(MobEffectEvent.Applicable.Result.DO_NOT_APPLY);
            return;
        }
        if (target instanceof Player || effect.isInfiniteDuration()) {
            return;                                   // no jogador, quem encurta é o cc_reduction (EquipmentEvents)
        }
        int keep = Math.min(uncut, effect.getDuration());
        int ticks = keep + Math.round((effect.getDuration() - keep) * factor(target));
        if (ticks == effect.getDuration()) {
            return;
        }
        event.setResult(MobEffectEvent.Applicable.Result.DO_NOT_APPLY);
        if (ticks <= 0) {
            return;
        }
        reapplying = true;
        try {
            target.addEffect(new MobEffectInstance(effect.getEffect(), ticks, effect.getAmplifier(), effect.isAmbient(),
                    effect.isVisible(), effect.showIcon()), event.getEffectSource());
        } finally {
            reapplying = false;
        }
    }

    /** Ticks da próxima aplicação que o porte e os retornos não encurtam (a Bolha engolindo, antes de boiar). */
    private static int uncut;

    /** Deixa No ar por {@code ticks}, dos quais os primeiros {@code uncut} valem inteiros para qualquer porte. */
    static void apply(LivingEntity target, int ticks, int level, int uncut, LivingEntity source) {
        Airborne.uncut = uncut;
        try {
            target.addEffect(new MobEffectInstance(ModEffects.AIRBORNE, ticks, level, false, true, true), source);
        } finally {
            Airborne.uncut = 0;
        }
    }

    /** O porte vezes o próximo retorno decrescente. */
    private static float factor(LivingEntity target) {
        MeleeRules.StunReturns returns = MeleeRules.get().stunReturns();
        long now = target.level().getGameTime();
        long[] last = RETURNS.computeIfAbsent(target, k -> new long[] {Long.MIN_VALUE / 2, -1});
        last[1] = now - last[0] < returns.windowTicks() ? last[1] + 1 : 0;
        last[0] = now;
        List<Float> factors = returns.factors();
        float factor = SpellRules.get().airborne().size().getOrDefault(WeaponEffects.sizeOf(target), 1F);
        return factors.isEmpty() ? factor : factor * factors.get((int) (last[1] % factors.size()));
    }

    @SubscribeEvent
    public static void onAdded(MobEffectEvent.Added event) {
        LivingEntity target = event.getEntity();
        if (target.level().isClientSide || !event.getEffectInstance().is(ModEffects.AIRBORNE)) {
            return;
        }
        ride(target);
        SOFT.put(target, target.level().getGameTime() + event.getEffectInstance().getDuration() + SOFT_TICKS);
    }

    @SubscribeEvent
    public static void onRemove(MobEffectEvent.Remove event) {
        if (event.getEffect().is(ModEffects.AIRBORNE)) {
            ended(event.getEntity());
        }
    }

    @SubscribeEvent
    public static void onExpired(MobEffectEvent.Expired event) {
        if (event.getEffectInstance() != null && event.getEffectInstance().is(ModEffects.AIRBORNE)) {
            ended(event.getEntity());
        }
    }

    private static void ended(LivingEntity target) {
        if (!target.level().isClientSide && RIDES.remove(target) != null) {
            SOFT.put(target, target.level().getGameTime() + SOFT_TICKS);
        }
    }

    @SubscribeEvent
    public static void onFall(LivingFallEvent event) {
        LivingEntity target = event.getEntity();
        if (!target.level().isClientSide) {
            Long until = SOFT.get(target);
            if (until != null) {
                if (!is(target)) {
                    SOFT.remove(target);
                }
                if (target.level().getGameTime() <= until) {
                    event.setCanceled(true);
                }
            }
        }
    }

    // --- O corpo ---

    /**
     * Fica no alto até o último tick, em vez de descer no fim (a bolha estoura com ele em cima). {@code delay}: ticks no chão
     * antes de subir; {@code rise}: em quantos sobe (0: {@code rise_ticks} das regras). Quem já boiava não volta ao chão.
     */
    static void holdUp(LivingEntity target, int delay, int rise) {
        Ride ride = ride(target);
        ride.heldUp = true;
        if (ride.since == target.level().getGameTime()) {
            ride.delay = delay;
            ride.rise = rise;
        }
    }

    private static Ride ride(LivingEntity target) {
        return RIDES.computeIfAbsent(target, k -> {
            boolean lifted = !target.isNoGravity() && !target.isPassenger() && !target.isVehicle()
                    && !(target instanceof Player);
            return new Ride(target.onGround() ? target.getY() : ground(target, target.getY()), target.level().getGameTime(),
                    lifted);
        });
    }

    /** O chão embaixo do alvo, até 4 blocos; sem chão, {@code otherwise}. */
    private static double ground(LivingEntity target, double otherwise) {
        Vec3 feet = target.position().add(0, 0.2, 0);
        BlockHitResult hit = target.level().clip(new ClipContext(feet, feet.add(0, -4.2, 0), ClipContext.Block.COLLIDER,
                ClipContext.Fluid.NONE, target));
        return hit.getType() == HitResult.Type.MISS ? otherwise : hit.getLocation().y;
    }

    /** Um tick do efeito, antes de o corpo andar: a velocidade para cima ou para baixo que o leva à altura de agora. */
    public static void hover(LivingEntity target, int amplifier) {
        if (target.level().isClientSide) {
            return;
        }
        Ride ride = ride(target);
        target.resetFallDistance();
        MobEffectInstance effect = target.getEffect(ModEffects.AIRBORNE);
        if (!ride.lifted || effect == null || PINS.containsKey(target)) {
            return;
        }
        SpellRules.Airborne rules = SpellRules.get().airborne();
        long now = target.level().getGameTime();
        if ((now - ride.since) % 5 == 0) {
            ride.floor = ground(target, ride.floor);          // arrastado por um relevo: boia sobre o chão de agora
        }
        double up = smooth((now - ride.since + 1 - ride.delay) / (double) (ride.rise > 0 ? ride.rise : rules.riseTicks()));
        double down = effect.isInfiniteDuration() || ride.heldUp ? 1 : smooth((effect.getDuration() - 1) / (double) rules.fallTicks());
        double height = (rules.height() + amplifier * rules.heightPerLevel()) * Math.min(up, down);
        Vec3 v = target.getDeltaMovement();
        target.setDeltaMovement(v.x * DRIFT, Mth.clamp(ride.floor + height - target.getY(), -MAX_FALL, MAX_RISE), v.z * DRIFT);
        target.hasImpulse = true;
    }

    private static double smooth(double x) {
        double t = Mth.clamp(x, 0, 1);
        return t * t * (3 - 2 * t);
    }

    // --- Esmagar ---

    /**
     * Crava {@code target} no chão: fica parado no alto por {@code delay} ticks (os punhos se fecham), desce a {@code speed}
     * blocos por tick e fica atordoado até {@code stun} ticks depois (o atordoamento comum, com o porte e os retornos dele).
     */
    public static void slam(LivingEntity target, int delay, float speed, int stun) {
        if (!target.isAlive() || target.level().isClientSide || BossStun.unmovable(target)) {
            return;
        }
        target.removeEffect(ModEffects.AIRBORNE);
        long now = target.level().getGameTime();
        PINS.put(target, new Pin(now + delay, now + delay + Math.max(stun, 8), speed));
        SOFT.put(target, now + delay + SOFT_TICKS);
        target.setDeltaMovement(Vec3.ZERO);
        target.hasImpulse = true;
        if (stun > 0) {
            WeaponEffects.stun(target, delay + stun);
        }
    }

    @SubscribeEvent
    public static void onServerTick(ServerTickEvent.Post event) {
        for (Iterator<Map.Entry<LivingEntity, Pin>> it = PINS.entrySet().iterator(); it.hasNext(); ) {
            Map.Entry<LivingEntity, Pin> entry = it.next();
            LivingEntity target = entry.getKey();
            Pin pin = entry.getValue();
            long now = target.level().getGameTime();
            if (!target.isAlive() || target.isRemoved() || now >= pin.until()) {
                it.remove();
                continue;
            }
            boolean falling = now >= pin.dropAt();
            if (falling && target.onGround()) {
                continue;                             // já cravado: o resto é o atordoamento
            }
            target.setDeltaMovement(0, falling ? -pin.speed() : 0, 0);
            target.hasImpulse = true;
            target.resetFallDistance();
        }
    }
}
