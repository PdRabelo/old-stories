package com.oldstories.magic;

import javax.annotation.Nullable;

import com.oldstories.registry.ModEffects;
import com.oldstories.skill.Element;
import com.oldstories.skill.Skill;
import com.oldstories.skill.Skills;
import com.oldstories.spell.PlayerCaster;
import com.oldstories.spell.SkillRuns;

import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.entity.LivingEntity;

/**
 * Regras de elemento ao acertar um alvo. Todo dano de skill com elemento passa por aqui.
 *   1. Reações ({@link Reaction}, {@code data/.../reaction/}): elemento do golpe + status do alvo conjuram uma
 *      skill V2 no lugar do alvo (terra em alvo molhado = Lamaçal).
 *   2. O status do próprio elemento: água aplica Molhado ({@code wetTicks}).
 * A reação vem antes: água em alvo molhado só renova o Molhado.
 */
public final class Elements {
    private Elements() {}

    /** @param attacker quem golpeou (o conjurador da reação); sem ele (ou não jogador, por ora) não há reação */
    public static void onHit(@Nullable LivingEntity attacker, LivingEntity target, Element element, int wetTicks) {
        if (!(target.level() instanceof ServerLevel)) {
            return;
        }
        react(attacker, target, element);
        if (element == Element.WATER && wetTicks > 0) {
            target.addEffect(new MobEffectInstance(ModEffects.WET, wetTicks, 0, false, true, true));
        }
    }

    private static void react(@Nullable LivingEntity attacker, LivingEntity target, Element element) {
        // o que casa com o alvo antes de qualquer uma acontecer: No ar e Molhado juntos dão Esmagar e Lamaçal
        java.util.List<Reaction> matching = Reaction.REACTIONS.all().stream()
                .filter(r -> r.when().element() == element && target.hasEffect(r.when().status()))
                .sorted(java.util.Comparator.comparingInt(Reaction::priority).reversed()).toList();
        for (Reaction reaction : matching) {
            // Conjurador genérico (5.1): hoje só o jogador; mob e NPC entram com a unificação das entidades.
            if (!(attacker instanceof ServerPlayer player)) {
                continue;
            }
            Skill skill = Skills.get(reaction.cast());
            if (skill == null || !skill.isTimeline()) {
                continue;
            }
            if (reaction.consume()) {
                target.removeEffect(reaction.when().status());
            }
            if (reaction.mergeDistance() > 0
                    && SkillRuns.near(reaction.cast(), target.position(), reaction.mergeDistance())) {
                continue;
            }
            com.oldstories.lab.LabTap.reaction(player, target, reaction.cast());
            // no chão embaixo dele: quem está No ar não ergue o Lamaçal junto
            SkillRuns.startAt(new PlayerCaster(player), skill, com.oldstories.spell.Captures.ground(target), target);
        }
    }
}
