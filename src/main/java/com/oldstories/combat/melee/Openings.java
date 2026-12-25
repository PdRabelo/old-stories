package com.oldstories.combat.melee;

import java.util.Map;
import java.util.WeakHashMap;

import com.oldstories.registry.ModEffects;
import com.oldstories.spell.SpellRules;

import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.entity.LivingEntity;

/**
 * O combo físico (docs/BALANCO_COMBATE.md 8): um golpe tira o alvo do eixo ({@code oldstories:unbalanced}, Desequilibrado)
 * e um golpe pesado cobra. Qualquer abertura serve para qualquer arremate ({@link SkillStrike.Combo}), e vale em chefe: o
 * estado não prende ninguém, só diz que o próximo arremate dói mais. Quem está atordoado ou no ar também está aberto.
 *
 * <p>O arremate gasta a abertura. Os outros acertos do mesmo golpe (a segunda adaga, a arrancada do machado) ainda a
 * aproveitam por {@code spent_ticks}.
 */
public final class Openings {
    private Openings() {}

    /** Quem teve a abertura gasta, e até quando ela ainda vale para o mesmo golpe. */
    private static final Map<LivingEntity, Long> SPENT = new WeakHashMap<>();

    /** Desequilibra {@code target}. Uma abertura mais longa que já esteja nele fica. */
    static void open(ServerPlayer player, LivingEntity target, int ticks) {
        if (ticks <= 0 || !target.isAlive()) {
            return;
        }
        SPENT.remove(target);
        target.addEffect(new MobEffectInstance(ModEffects.UNBALANCED, ticks, 0, false, false, true), player);
    }

    /** A magia que está ferindo agora é um arremate (o hurt é síncrono, no fio do servidor). */
    private static boolean spellFinish;

    /** O dano em curso é um arremate em quem estava aberto, de arma ou de magia. */
    public static boolean finishing() {
        return spellFinish || MeleeStrike.pendingFinish();
    }

    /**
     * Um acerto de magia com papel no combo: cobra a abertura se o alvo está aberto, e depois abre de novo se a magia abre.
     * {@code spent}: por quantos ticks os outros acertos da mesma magia (as setas do enxame) ainda aproveitam. Devolve se
     * feriu.
     */
    public static boolean spellHit(LivingEntity caster, LivingEntity target, net.minecraft.world.damagesource.DamageSource source,
                                   float amount, SkillStrike.Combo combo, int spent) {
        if (!(caster instanceof ServerPlayer player)) {
            return target.hurt(source, amount);
        }
        boolean finish = combo.finisher() > 1F && isOpen(target);
        spellFinish = finish;
        boolean hurt;
        try {
            hurt = target.hurt(source, finish ? amount * combo.finisher() : amount);
        } finally {
            spellFinish = false;
        }
        if (hurt && finish) {
            finish(player, target, spent);
        }
        if (hurt) {
            open(player, target, combo.opens());
        }
        return hurt;
    }

    /** Dá para arrematar agora? */
    public static boolean isOpen(LivingEntity target) {
        return target.hasEffect(ModEffects.UNBALANCED) || WeaponEffects.isStunned(target) || justSpent(target);
    }

    private static boolean justSpent(LivingEntity target) {
        Long until = SPENT.get(target);
        return until != null && target.level().getGameTime() <= until;
    }

    /** O arremate acertou quem estava aberto: gasta a abertura e mostra. */
    static void finish(ServerPlayer player, LivingEntity target) {
        finish(player, target, SpellRules.get().openings().spentTicks());
    }

    private static void finish(ServerPlayer player, LivingEntity target, int spent) {
        if (justSpent(target)) {
            return;                                   // o segundo acerto do mesmo arremate
        }
        SpellRules.Openings rules = SpellRules.get().openings();
        SPENT.put(target, target.level().getGameTime() + spent);
        target.removeEffect(ModEffects.UNBALANCED);
        rules.finishFx().ifPresent(fx -> MeleeStrike.playHit(player, fx, target, true));
    }
}
