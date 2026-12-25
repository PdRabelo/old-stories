package com.oldstories.combat.melee;

import java.util.List;

import com.oldstories.entity.GeoRpgMob;
import com.oldstories.entity.RpgMob;
import com.oldstories.registry.ModEffects;

import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.entity.LivingEntity;
import net.neoforged.bus.api.EventPriority;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.neoforge.event.entity.living.MobEffectEvent;

/**
 * Combo de atordoamento em chefe não existe (docs/CLASSE_GUERREIRO.md): atordoado uma vez, por quem for, o chefe fica
 * imune a todo atordoamento até {@code boss_immunity_ticks} ({@link MeleeRules.StunReturns}) depois do fim do último.
 *
 * <p>A porta é uma só, o evento do próprio efeito {@code stunned}: por ela passam a arma, as skills, o status em JSON e
 * o comando. O prazo fica nos dados salvos da entidade: descarregar o chunk não o zera. Durante o golpe que não se corta
 * (o Iai do Campeão) o atordoamento é recusado, sem gastar o prazo. O cambaleio e a guarda quebrada do próprio chefe não
 * usam este efeito e não passam por aqui.
 */
public final class BossStun {
    private BossStun() {}

    private static final String KEY = "oldstories_stun_immune_until";

    /** Chefe de verdade: porte {@code boss} ou kit de chefe. */
    private static boolean boss(LivingEntity target) {
        return target instanceof RpgMob mob && ("boss".equals(mob.getSize())
                || mob instanceof GeoRpgMob geo && geo.getBossKit() != null);
    }

    private static boolean listed(LivingEntity target, List<ResourceLocation> ids) {
        return target instanceof RpgMob mob && mob.getMobId() != null && ids.contains(mob.getMobId());
    }

    /** Fica imune depois de atordoado: chefe, ou um dos {@code boss_mobs} das regras. Não diz nada sobre tirá-lo do lugar. */
    public static boolean timed(LivingEntity target) {
        return boss(target) || listed(target, MeleeRules.get().stunReturns().bossMobs());
    }

    /** Ninguém o carrega, agarra nem arrasta, seja qual for o porte: chefe, ou um dos {@code unmovable_mobs} das regras. */
    public static boolean unmovable(LivingEntity target) {
        return boss(target) || listed(target, MeleeRules.get().stunReturns().unmovableMobs());
    }

    /** O atordoamento não pega agora. */
    public static boolean refuses(LivingEntity target) {
        if (target instanceof GeoRpgMob geo && geo.isUninterruptible()) {
            return true;
        }
        return timed(target) && (target.hasEffect(ModEffects.STUNNED)
                || immune(target.level().getGameTime(), target.getPersistentData().getLong(KEY)));
    }

    /** A conta do prazo, sem mundo: {@code until} é o primeiro tick em que volta a valer. */
    static boolean immune(long now, long until) {
        return now < until;
    }

    /** O prazo de um atordoamento de {@code ticks} que começa agora: conta do fim dele. */
    static long deadline(long now, int ticks, int immunity) {
        return now + Math.max(0, ticks) + immunity;
    }

    private static void start(LivingEntity target, int stunTicks) {
        if (timed(target)) {
            target.getPersistentData().putLong(KEY, deadline(target.level().getGameTime(), stunTicks,
                    MeleeRules.get().stunReturns().bossImmunityTicks()));
        }
    }

    @SubscribeEvent(priority = EventPriority.HIGH)
    public static void onApplicable(MobEffectEvent.Applicable event) {
        if (!event.getEntity().level().isClientSide && event.getEffectInstance() != null
                && event.getEffectInstance().is(ModEffects.STUNNED) && refuses(event.getEntity())) {
            event.setResult(MobEffectEvent.Applicable.Result.DO_NOT_APPLY);
        }
    }

    @SubscribeEvent
    public static void onAdded(MobEffectEvent.Added event) {
        if (!event.getEntity().level().isClientSide && event.getEffectInstance().is(ModEffects.STUNNED)) {
            start(event.getEntity(), event.getEffectInstance().getDuration());
        }
    }

    /** Tirado antes da hora: o prazo conta daí. */
    @SubscribeEvent
    public static void onRemove(MobEffectEvent.Remove event) {
        if (!event.getEntity().level().isClientSide && event.getEffect().is(ModEffects.STUNNED)
                && event.getEntity().hasEffect(ModEffects.STUNNED)) {
            start(event.getEntity(), 0);
        }
    }
}
