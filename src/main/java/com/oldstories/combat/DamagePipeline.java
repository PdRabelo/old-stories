package com.oldstories.combat;

import java.util.Map;
import java.util.concurrent.ConcurrentHashMap;

import com.oldstories.OldStories;
import com.oldstories.entity.RpgMob;
import com.oldstories.equipment.Equipment;
import com.oldstories.player.CharacterStats;
import com.oldstories.player.PlayerStatsManager;
import com.oldstories.skill.SkillManager;

import net.minecraft.core.registries.Registries;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.tags.DamageTypeTags;
import net.minecraft.tags.TagKey;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.damagesource.DamageType;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.neoforge.event.entity.living.LivingDamageEvent;
import net.neoforged.neoforge.event.entity.living.LivingIncomingDamageEvent;

/**
 * Todo o tratamento de dano do mod, num lugar só e em ordem explícita.
 * Para adicionar uma regra nova (ex.: afinidade por natureza), encaixe uma etapa na posição certa.
 *
 * <p>Dano <b>mágico</b> é o dos tipos da tag {@code oldstories:magic} (as skills, a magia vanilla); o resto é
 * <b>físico</b> (docs/EQUIPAMENTO.md 3).
 *
 * Antes do dano ({@link #onIncoming}), cada etapa pode cancelar ou alterar o valor:
 *   1. Fogo amigo     mobs do mod não ferem uns aos outros
 *   2. Golpe físico   o ataque de arma do jogador: requisito, acerto, faixa e crítico ({@link PhysicalAttack})
 *   3. Guerreiro     os estados e o Sangue Quente rendem dano físico
 *                     ({@link com.oldstories.combat.melee.WarriorStates#damageFactor})
 *   4. Esquiva        jogador na janela de esquiva não leva dano
 *   5. Escudo         a Barreira absorve antes de chegar na vida
 *   6. Defesas        físico × 100 / (100 + defesa), mágico × 100 / (100 + resistência), no mob e no jogador; o
 *                     crítico ignora a defesa
 *   7. Firme          o Brado tira uma parte do que sobrou ({@link com.oldstories.spell.Taunts}), físico ou mágico
 *
 * Depois do dano ({@link #onApplied}), com o valor final que saiu da vida:
 *   1. Jogador ferido marca o momento (regeneração, combate), interrompe conjuração e gasta a armadura
 *   2. Mob ferido     soma agro para quem bateu; o jogador que bateu fica "em combate" (regeneração de mana)
 *   3. Números de dano (o crítico aparece diferente)
 */
public final class DamagePipeline {
    private DamagePipeline() {}

    public static final TagKey<DamageType> MAGIC =
            TagKey.create(Registries.DAMAGE_TYPE, ResourceLocation.fromNamespaceAndPath(OldStories.MODID, "magic"));

    /** As vítimas de um crítico neste tick (para o número de dano sair como crítico). */
    private static final Map<Integer, Long> CRITS = new ConcurrentHashMap<>();

    // --- Antes do dano ---

    @SubscribeEvent
    public static void onIncoming(LivingIncomingDamageEvent event) {
        LivingEntity victim = event.getEntity();
        DamageSource source = event.getSource();
        Entity attacker = source.getEntity();

        // 0. Dano absoluto (/kill, vazio): passa direto, sem escudo nem defesa. O /kill vem como Float.MAX_VALUE
        // e qualquer conta em cima disso vira infinito e depois NaN na vida do jogador.
        if (source.is(DamageTypeTags.BYPASSES_INVULNERABILITY)) {
            return;
        }

        // 1. Fogo amigo
        if (victim instanceof RpgMob && attacker instanceof RpgMob) {
            event.setCanceled(true);
            return;
        }

        boolean magic = source.is(MAGIC);
        boolean crit = false;

        // 2. Golpe físico do jogador. O corpo a corpo já chega com o número feito (MeleeStrike): só o crítico vem dele.
        if (com.oldstories.combat.melee.MeleeStrike.isMelee(source)) {
            crit = com.oldstories.combat.melee.MeleeStrike.pendingCrit();
            if (crit) {
                CRITS.put(victim.getId(), victim.level().getGameTime());
            }
        } else if (attacker instanceof ServerPlayer player && !magic && source.getDirectEntity() == player
                && victim != player) {
            PhysicalAttack.Strike strike = PhysicalAttack.resolve(player, victim);
            if (strike.cancel()) {
                event.setCanceled(true);
                return;
            }
            event.setAmount(strike.amount());
            crit = strike.crit();
            if (crit) {
                CRITS.put(victim.getId(), victim.level().getGameTime());
            }
        }

        // 3. Vida baixa e estados do Guerreiro (Sangue Quente, Último Suspiro): o físico dele, sangramento incluído
        if (attacker instanceof ServerPlayer player && !magic && victim != player) {
            event.setAmount(event.getAmount() * com.oldstories.combat.melee.WarriorStates.damageFactor(player));
        }

        if (victim instanceof ServerPlayer player) {
            // 4. Esquiva
            if (SkillManager.isDodging(player)) {
                event.setCanceled(true);
                DamageNumbers.send(player, player, 0, DamageNumbers.Kind.DODGED);
                return;
            }
            // 4b. Bloqueio com escudo de mão (COMBATE_CORPO_A_CORPO 7.2): pela frente, gastando stamina
            event.setAmount(com.oldstories.combat.melee.ShieldBlock.onIncoming(player, source, event.getAmount()));
            // 5. Escudo
            float remaining = SkillManager.absorbWithShield(player, event.getAmount(), source.getSourcePosition());
            if (remaining <= 0) {
                event.setCanceled(true);
                return;
            }
            event.setAmount(remaining);
            // 6. Defesas do jogador
            CharacterStats stats = PlayerStatsManager.get(player).stats();
            event.setAmount(CharacterStats.reduce(event.getAmount(),
                    (magic ? stats.get("resistance") : stats.get("defense"))
                            * com.oldstories.effect.CrackedEffect.defenseFactor(player)));
            // 7. Firme
            event.setAmount(event.getAmount() * com.oldstories.spell.Taunts.damageFactor(player));
        }

        // 6. Defesas do mob
        if (victim instanceof RpgMob mob) {
            // físico: a armadura rachada (katar) tira um tanto, e a lança perfura (COMBATE_CORPO_A_CORPO 6)
            float value = magic ? mob.getResistance() : crit ? 0F : mob.getDefense()
                    * com.oldstories.combat.melee.WeaponEffects.defenseFactor(mob)
                    * (1F - com.oldstories.combat.melee.MeleeStrike.pendingPierce());
            // Rachado (Lança de Pedra): as duas defesas
            event.setAmount(CharacterStats.reduce(event.getAmount(),
                    value * com.oldstories.effect.CrackedEffect.defenseFactor(mob)));
        }
    }

    // --- Depois do dano ---

    @SubscribeEvent
    public static void onApplied(LivingDamageEvent.Post event) {
        float damage = event.getNewDamage();
        if (damage <= 0) {
            return;
        }
        LivingEntity victim = event.getEntity();
        Entity attacker = event.getSource().getEntity();

        // 1. Jogador ferido
        if (victim instanceof ServerPlayer player) {
            PlayerStatsManager.onHurt(player);
            SkillManager.onDamageTaken(player, damage);
            for (EquipmentSlot slot : new EquipmentSlot[]{EquipmentSlot.HEAD, EquipmentSlot.CHEST, EquipmentSlot.LEGS,
                    EquipmentSlot.FEET, EquipmentSlot.OFFHAND}) {
                Equipment.wear(player, player.getItemBySlot(slot), 1);     // só o que tem durabilidade do mod
            }
        }

        // 2. Mob ferido
        if (victim instanceof RpgMob mob && attacker instanceof Player player) {
            mob.addThreat(player, damage);
        }
        if (attacker instanceof ServerPlayer player && attacker != victim) {
            PlayerStatsManager.markCombat(player);
        }

        // 3. Números de dano
        if (attacker instanceof ServerPlayer source && source != victim) {
            Long critTick = CRITS.remove(victim.getId());
            boolean crit = critTick != null && victim.level().getGameTime() - critTick <= 1;
            boolean finish = com.oldstories.combat.melee.Openings.finishing();
            DamageNumbers.send(source, victim, damage, finish ? DamageNumbers.Kind.FINISH
                    : crit ? DamageNumbers.Kind.CRIT : DamageNumbers.Kind.DEALT);
        }
        if (victim instanceof ServerPlayer player) {
            DamageNumbers.send(player, player, damage, DamageNumbers.Kind.TAKEN);
        }
    }
}
