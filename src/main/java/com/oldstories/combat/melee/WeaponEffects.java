package com.oldstories.combat.melee;

import java.util.ArrayList;
import java.util.Iterator;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.UUID;
import java.util.WeakHashMap;

import javax.annotation.Nullable;

import com.oldstories.OldStories;
import com.oldstories.entity.RpgMob;
import com.oldstories.registry.ModEffects;

import net.minecraft.core.Holder;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.ResourceKey;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.damagesource.DamageType;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.phys.Vec3;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.neoforge.event.tick.ServerTickEvent;

/**
 * Os efeitos de arma (docs/COMBATE_CORPO_A_CORPO.md 6): a chance soma a da família, o {@code effect_chance} do
 * personagem e o bônus do golpe; a natureza do mob resiste (metade da chance e da duração, nunca imunidade); o porte
 * decide quem cai e quanto dura o atordoamento; o atordoamento tem retornos decrescentes.
 *
 * <p>O sangramento conta aqui (o dano depende do golpe que abriu o corte): {@code percent}% do dano do golpe espalhado
 * pelos {@code ticks}, de meio em meio segundo, como dano físico de quem cortou (a defesa vale em cada pingo).
 */
public final class WeaponEffects {
    private WeaponEffects() {}

    public static final ResourceKey<DamageType> BLEED =
            ResourceKey.create(Registries.DAMAGE_TYPE, ResourceLocation.fromNamespaceAndPath(OldStories.MODID, "bleed"));

    /** Os portes, do menor para o maior. */
    public static final List<String> SIZES = List.of("small", "medium", "large", "boss");

    /** De quantos em quantos ticks o sangramento pinga. */
    private static final int BLEED_INTERVAL = 10;

    /** Um corte aberto: o dano que falta e os ticks que faltam. */
    private static final class Cut {
        float left;
        int ticksLeft;
        final UUID by;

        Cut(float left, int ticksLeft, UUID by) {
            this.left = left;
            this.ticksLeft = ticksLeft;
            this.by = by;
        }
    }

    /** Os cortes abertos de cada alvo. */
    private static final Map<LivingEntity, List<Cut>> CUTS = new WeakHashMap<>();
    /** A armadura rachada: a fração por acúmulo de quem rachou por último. */
    private static final Map<LivingEntity, Float> CRACK = new WeakHashMap<>();
    /** Retornos decrescentes do atordoamento: o último atordoamento e quantos vieram em seguida. */
    private static final Map<LivingEntity, long[]> STUNS = new WeakHashMap<>();

    /** O golpe acertou: sorteia e aplica o efeito da arma. */
    static void onHit(ServerPlayer player, MeleeMachine.Swing swing, @Nullable WeaponEffect effect, LivingEntity target,
                      float damage, float effectChance, int stacks) {
        if (effect == null || effect.always()) {
            return;                                   // perfurar e o crítico da adaga já entraram no número
        }
        MeleeRules rules = MeleeRules.get();
        WeaponFamily.MoveEffect move = swing.move().effect();
        float nature = rules.natureFactor(natureOf(target), effect.type());
        float chance = move.sure() ? 100F : (effect.chance() + effectChance + move.bonus()) * nature;
        if (chance <= 0F || player.getRandom().nextFloat() * 100F >= chance) {
            return;
        }
        switch (effect.type()) {
            case "bleed" -> bleed(player, target, damage * effect.percent() / 100F,
                    Math.max(1, Math.round(effect.ticks() * nature)), effect.maxStacks(), stacks);
            case "stun" -> stun(target, effect.ticks());
            case "knockdown" -> knockdown(player, target, effect);
            case "armor_crack" -> crack(target, effect, stacks);
            default -> { }
        }
    }

    // --- Sangramento ---

    private static void bleed(ServerPlayer player, LivingEntity target, float total, int ticks, int maxStacks,
                              int stacks) {
        List<Cut> cuts = CUTS.computeIfAbsent(target, k -> new ArrayList<>());
        for (int i = 0; i < stacks; i++) {
            if (cuts.size() >= maxStacks) {
                cuts.remove(0);                       // o mais velho dá lugar (com 1, o corte renova)
            }
            cuts.add(new Cut(total, ticks, player.getUUID()));
        }
        int longest = cuts.stream().mapToInt(c -> c.ticksLeft).max().orElse(ticks);
        target.addEffect(new MobEffectInstance(ModEffects.BLEEDING, longest, cuts.size() - 1, false, false, true),
                player);
    }

    @SubscribeEvent
    public static void onServerTick(ServerTickEvent.Post event) {
        if (CUTS.isEmpty()) {
            return;
        }
        for (Iterator<Map.Entry<LivingEntity, List<Cut>>> it = CUTS.entrySet().iterator(); it.hasNext(); ) {
            Map.Entry<LivingEntity, List<Cut>> entry = it.next();
            LivingEntity target = entry.getKey();
            if (!target.isAlive() || !(target.level() instanceof ServerLevel server)) {
                it.remove();
                continue;
            }
            boolean drip = target.tickCount % BLEED_INTERVAL == 0;
            float due = 0F;
            UUID by = null;
            for (Iterator<Cut> cit = entry.getValue().iterator(); cit.hasNext(); ) {
                Cut cut = cit.next();
                if (drip) {
                    int steps = Math.max(1, cut.ticksLeft / BLEED_INTERVAL);
                    float part = cut.left / steps;
                    cut.left -= part;
                    due += part;
                    by = cut.by;
                }
                cut.ticksLeft--;
                if (cut.ticksLeft <= 0 || cut.left <= 0.01F) {
                    cit.remove();
                }
            }
            if (due > 0.05F) {
                Entity source = by == null ? null : server.getEntity(by);
                Optional<Holder.Reference<DamageType>> type = server.registryAccess()
                        .registryOrThrow(Registries.DAMAGE_TYPE).getHolder(BLEED);
                DamageSource damage = type.isPresent() ? new DamageSource(type.get(), null, source)
                        : server.damageSources().generic();
                target.hurt(damage, due);
            }
            if (entry.getValue().isEmpty()) {
                it.remove();
            }
        }
    }

    // --- Atordoar e derrubar ---

    /** Atordoa pelo porte e pelos retornos decrescentes; devolve os ticks aplicados (0 = não pegou). */
    public static int stun(LivingEntity target, int ticks) {
        if (BossStun.refuses(target)) {
            return 0;                                 // nem conta como tentativa nos retornos decrescentes
        }
        MeleeRules rules = MeleeRules.get();
        float factor = rules.sizeStun().getOrDefault(sizeOf(target), 1F);
        long now = target.level().getGameTime();
        long[] last = STUNS.computeIfAbsent(target, k -> new long[] {Long.MIN_VALUE / 2, -1});
        List<Float> factors = rules.stunReturns().factors();
        last[1] = now - last[0] < rules.stunReturns().windowTicks() ? last[1] + 1 : 0;
        last[0] = now;
        if (!factors.isEmpty()) {
            factor *= factors.get((int) (last[1] % factors.size()));
        }
        int applied = Math.round(ticks * factor);
        return applied > 0 && target.addEffect(new MobEffectInstance(ModEffects.STUNNED, applied, 0, false, false, true))
                ? applied : 0;
    }

    /** O espadão: empurra (até o porte médio) e o mob pequeno cai. */
    private static void knockdown(ServerPlayer player, LivingEntity target, WeaponEffect effect) {
        String size = sizeOf(target);
        if (size.equals("large") || size.equals("boss")) {
            return;
        }
        push(player, target, effect.distance());
        if (size.equals("small") && effect.ticks() > 0) {
            stun(target, effect.ticks());
        }
    }

    /** O controle do golpe de uma skill: vale o maior empurrão e o maior atordoamento que pegam o porte do alvo. */
    static void control(ServerPlayer player, LivingEntity target, List<SkillStrike.Control> controls) {
        int size = SIZES.indexOf(sizeOf(target));
        float push = 0F;
        float lift = 0F;
        int stun = 0;
        for (SkillStrike.Control c : controls) {
            if (size <= SIZES.indexOf(c.maxSize())) {
                push = Math.max(push, c.push());
                stun = Math.max(stun, c.stun());
                lift = Math.max(lift, c.lift());
            }
        }
        if (push > 0F) {
            push(player, target, push);
        }
        if (lift > 0F && DashCarry.movable(target, "large")) {
            double up = liftSpeed(lift);
            Vec3 v = target.getDeltaMovement();
            target.setDeltaMovement(push > 0F ? v.x : 0.0, up, push > 0F ? v.z : 0.0);
            target.hasImpulse = true;
            target.hurtMarked = true;
            stun += stun > 0 ? airTicks(up) : 0;                   // o atordoamento conta de quando ele cai
        }
        if (stun > 0) {
            stun(target, stun);
        }
    }

    /** A velocidade para cima que ergue {@code blocks} (gravidade 0,08 e arrasto 0,98 por tick, os do jogo). */
    static double liftSpeed(double blocks) {
        double low = 0.0;
        double high = 4.0;
        for (int i = 0; i < 24; i++) {
            double mid = (low + high) / 2.0;
            double y = 0.0;
            for (double v = mid; v > 0.0; v = (v - 0.08) * 0.98) {
                y += v;
            }
            if (y < blocks) {
                low = mid;
            } else {
                high = mid;
            }
        }
        return high;
    }

    /** Ticks no ar, saindo do chão a {@code speed} e voltando à mesma altura. */
    static int airTicks(double speed) {
        double y = 0.0;
        double v = speed;
        int ticks = 0;
        do {
            y += v;
            v = (v - 0.08) * 0.98;
            ticks++;
        } while (y > 0.0 && ticks < 200);
        return ticks;
    }

    /** Empurra o alvo para longe do jogador, uns {@code distance} blocos. */
    static void push(ServerPlayer player, LivingEntity target, float distance) {
        Vec3 away = new Vec3(target.getX() - player.getX(), 0, target.getZ() - player.getZ());
        away = away.lengthSqr() < 1.0E-4 ? player.getLookAngle().multiply(1, 0, 1) : away;
        away = away.normalize();
        double resist = 1.0 - Math.min(1.0, target.getAttributeValue(Attributes.KNOCKBACK_RESISTANCE));
        double speed = distance * 0.45 * resist;
        if (speed > 0) {
            target.setDeltaMovement(away.x * speed, Math.max(target.getDeltaMovement().y, 0.25), away.z * speed);
            target.hasImpulse = true;
            target.hurtMarked = true;
        }
    }

    // --- Rachar armadura ---

    private static void crack(LivingEntity target, WeaponEffect effect, int stacks) {
        MobEffectInstance current = target.getEffect(ModEffects.ARMOR_CRACK);
        int have = current == null ? 0 : current.getAmplifier() + 1;
        int now = Math.min(effect.maxStacks(), have + stacks);
        CRACK.put(target, effect.percent() / 100F);
        target.addEffect(new MobEffectInstance(ModEffects.ARMOR_CRACK, Math.max(1, effect.ticks()), now - 1, false,
                false, true));
    }

    /** Multiplica a defesa física do alvo (armadura rachada: 1 − acúmulos × fração). */
    public static float defenseFactor(LivingEntity target) {
        MobEffectInstance crack = target.getEffect(ModEffects.ARMOR_CRACK);
        if (crack == null) {
            return 1F;
        }
        float per = CRACK.getOrDefault(target, 0.03F);
        return Math.max(0F, 1F - (crack.getAmplifier() + 1) * per);
    }

    // --- Porte e natureza ---

    /** O porte do alvo ({@code small}, {@code medium}, {@code large}, {@code boss}); fora do mod, pelo tamanho. */
    public static String sizeOf(LivingEntity target) {
        if (target instanceof RpgMob mob) {
            return mob.getSize();
        }
        if (target instanceof Player) {
            return "medium";
        }
        float volume = target.getBbWidth() * target.getBbWidth() * target.getBbHeight();
        return volume < 0.35F ? "small" : volume > 4F ? "large" : "medium";
    }

    @Nullable
    public static String natureOf(LivingEntity target) {
        return target instanceof RpgMob mob ? mob.getNature() : null;
    }

    /** O alvo não age: atordoado ou No ar. */
    public static boolean isStunned(LivingEntity entity) {
        return entity.hasEffect(ModEffects.STUNNED) || entity.hasEffect(ModEffects.AIRBORNE);
    }
}
