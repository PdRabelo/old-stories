package com.oldstories.combat;

import java.util.Map;
import java.util.UUID;
import java.util.concurrent.ConcurrentHashMap;

import com.oldstories.entity.RpgMob;
import com.oldstories.equipment.Equipment;
import com.oldstories.equipment.EquipmentDefinition;
import com.oldstories.player.CharacterStats;
import com.oldstories.player.CombatRules;
import com.oldstories.player.PlayerStatsManager;

import net.minecraft.ChatFormatting;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.item.ItemStack;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.neoforge.event.entity.player.AttackEntityEvent;

/**
 * O golpe físico do jogador (docs/EQUIPAMENTO.md 3.4), enquanto o combate físico novo não existe: o ataque de arma do
 * jogo passa por aqui e o número dele é trocado pelo do mod.
 *
 * <ul>
 * <li><b>Requisito:</b> arma sem o requisito não ataca (aviso na tela).
 * <li><b>Acerto:</b> precisão (DES) contra a evasão do mob; erro visível ("Errou"). O crítico nunca erra.
 * <li><b>Dano em faixa:</b> o teto é o {@code physical_max} (FOR) mais o {@code physical_attack} da arma; o piso, o
 * {@code physical_floor}% do teto (DES). Cada golpe sorteia entre os dois.
 * <li><b>Crítico</b> ({@code crit_chance}, SOR): não sorteia, é o teto mais o {@code crit_bonus}%, e ignora a defesa.
 * <li>O golpe sem recarregar (clique afobado) vale menos, como no jogo: 20% + 80% × carga².
 * </ul>
 */
public final class PhysicalAttack {
    private PhysicalAttack() {}

    /** O golpe que o jogador acabou de dar: o alvo, a carga do ataque e o tick. */
    private record Swing(int target, float charge, long tick) {}

    /** O resultado: cancelar (erro ou sem requisito), o dano e se foi crítico. */
    public record Strike(boolean cancel, float amount, boolean crit) {}

    private static final Map<UUID, Swing> SWINGS = new ConcurrentHashMap<>();

    @SubscribeEvent
    public static void onAttack(AttackEntityEvent event) {
        if (!(event.getEntity() instanceof ServerPlayer player)) {
            return;
        }
        ItemStack weapon = player.getMainHandItem();
        EquipmentDefinition def = EquipmentDefinition.of(weapon);
        if (def != null && def.equipmentSlot() == net.minecraft.world.entity.EquipmentSlot.MAINHAND) {
            var missing = Equipment.missing(player, def);
            if (!missing.isEmpty()) {
                event.setCanceled(true);
                player.displayClientMessage(Equipment.describe(missing.get(0)).copy().withStyle(ChatFormatting.RED),
                        true);
                return;
            }
        }
        SWINGS.put(player.getUUID(), new Swing(event.getTarget().getId(), player.getAttackStrengthScale(0.5F),
                player.level().getGameTime()));
    }

    /** Resolve o golpe físico do jogador no alvo (chamado pelo {@link DamagePipeline}). */
    public static Strike resolve(ServerPlayer player, LivingEntity victim) {
        long now = player.level().getGameTime();
        Swing swing = SWINGS.get(player.getUUID());
        boolean fresh = swing != null && now - swing.tick() <= 1;
        float charge = fresh ? swing.charge() : 1F;
        boolean sweep = fresh && swing.target() != victim.getId();          // o arco do golpe pegou um vizinho
        CharacterStats stats = PlayerStatsManager.get(player).stats();
        float max = Math.max(1F, stats.get("physical_max") + stats.get("physical_attack"));
        float min = max * Math.min(100F, stats.get("physical_floor")) / 100F;
        float chargeFactor = 0.2F + 0.8F * charge * charge;
        var random = player.getRandom();
        boolean crit = !sweep && random.nextFloat() * 100F < stats.get("crit_chance");
        if (!crit && !sweep) {
            float evasion = victim instanceof RpgMob mob ? mob.getEvasion() : 0F;
            if (random.nextFloat() > CharacterStats.hitChance(stats.get("accuracy"), evasion)) {
                DamageNumbers.send(player, victim, 0, DamageNumbers.Kind.MISS);
                player.level().playSound(null, victim.blockPosition(), SoundEvents.PLAYER_ATTACK_NODAMAGE,
                        SoundSource.PLAYERS, 0.8F, 1.2F);
                return new Strike(true, 0F, false);
            }
        }
        float amount = crit ? max * (1F + stats.get("crit_bonus") / 100F) : min + random.nextFloat() * (max - min);
        amount *= chargeFactor;
        if (sweep) {
            amount *= CombatRules.rules().sweepFraction();
        } else {
            Equipment.wear(player, player.getMainHandItem(), 1);
        }
        return new Strike(false, amount, crit);
    }
}
