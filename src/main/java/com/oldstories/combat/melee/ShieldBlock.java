package com.oldstories.combat.melee;

import java.util.Map;
import java.util.UUID;
import java.util.concurrent.ConcurrentHashMap;

import javax.annotation.Nullable;

import com.oldstories.combat.DamageNumbers;
import com.oldstories.entity.SpellZone;
import com.oldstories.equipment.Equipment;
import com.oldstories.equipment.EquipmentDefinition;
import com.oldstories.equipment.EquipmentState;
import com.oldstories.player.PlayerStats;
import com.oldstories.player.PlayerStatsManager;
import com.oldstories.registry.ModEffects;

import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.tags.DamageTypeTags;
import net.minecraft.util.Mth;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.phys.Vec3;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.neoforge.event.entity.living.LivingShieldBlockEvent;

/**
 * O escudo (docs/COMBATE_CORPO_A_CORPO.md 7): segurar o botão direito com escudo na mão secundária bloqueia o que vem
 * pela frente, gastando stamina. É o uso de item do jogo (o escudo levantado aparece para todos), mas a conta é nossa:
 * o bloqueio do jogo (que zera o golpe) fica desligado.
 *
 * <ul>
 * <li>Bloqueia golpes de mob, projéteis e o impacto de skills de mob, dentro do {@code block_arc} do escudo à frente.
 * Zonas no chão, não. Golpe marcado {@code "block": "unblockable"} no JSON do mob passa direto (C9).
 * <li>Evita {@code block}% do dano. Custa {@code (base_cost + per_damage × dano) × block_cost%}.
 * <li>Sem stamina para pagar: a parte que deu é bloqueada e a guarda quebra (escudo abaixado, atordoado).
 * <li>Arma de duas mãos (espadão, katar): o escudo não levanta.
 * </ul>
 */
public final class ShieldBlock {
    private ShieldBlock() {}

    /** O golpe de mob que está passando agora é imbloqueável (marcado pelo mob em volta do hurt). */
    private static boolean unblockable;

    /** O mob marca o golpe que vai bater como imbloqueável (e desmarca logo depois). */
    public static void setUnblockable(boolean value) {
        unblockable = value;
    }

    /** A definição do escudo do item, ou null. */
    @Nullable
    public static EquipmentDefinition shieldOf(ItemStack stack) {
        EquipmentDefinition def = EquipmentDefinition.of(stack);
        return def != null && ("shield".equals(def.type()) || "shield".equals(def.family())) && !EquipmentState.of(stack).broken() ? def : null;
    }

    /** O escudo da mão secundária pode levantar (não há arma de duas mãos na principal). */
    public static boolean canRaise(Player player) {
        if (shieldOf(player.getOffhandItem()) == null) {
            return false;
        }
        WeaponFamily main = WeaponFamilies.get(WeaponFamilies.familyOf(player.getMainHandItem()));
        return main == null || main.hands() < 2;
    }

    /** O jogador está com o escudo levantado. */
    public static boolean isBlocking(Player player) {
        return player.isUsingItem() && player.getUsedItemHand() == InteractionHand.OFF_HAND
                && shieldOf(player.getUseItem()) != null && canRaise(player);
    }

    /**
     * Etapa do {@code DamagePipeline} (depois da esquiva, antes da Barreira): o dano que sobra depois do escudo.
     */
    public static float onIncoming(ServerPlayer player, DamageSource source, float amount) {
        boolean guard = DashServer.guarding(player);          // o Avanço de Muralha: erguido, de graça, virado para onde vai
        if (amount <= 0F || !guard && !isBlocking(player) || unblockable || source.is(DamageTypeTags.BYPASSES_INVULNERABILITY)
                || source.getDirectEntity() instanceof SpellZone) {
            return amount;
        }
        Vec3 from = source.getSourcePosition();
        if (from == null) {
            return amount;
        }
        ItemStack held = guard ? player.getOffhandItem() : player.getUseItem();
        EquipmentDefinition shield = shieldOf(held);
        if (shield == null) {
            return amount;
        }
        MeleeRules.Block rules = MeleeRules.get().block();
        PlayerStats stats = PlayerStatsManager.get(player);
        float arc = shield.stats().getOrDefault("block_arc", rules.defaultArc()) + stats.stats().get("block_arc_bonus");
        double dx = from.x - player.getX();
        double dz = from.z - player.getZ();
        if (dx * dx + dz * dz > 1.0E-4) {
            float toSource = (float) (Mth.atan2(-dx, dz) * Mth.RAD_TO_DEG);
            if (Math.abs(Mth.wrapDegrees(toSource - (guard ? DashServer.guardYaw(player) : player.getYHeadRot()))) > arc / 2F) {
                return amount;                        // veio de lado ou de trás
            }
        }
        float block = Mth.clamp((shield.stats().containsKey("block") ? Equipment.stat(held, shield, "block") : rules.defaultBlock())
                + stats.stats().get("block_bonus"), 0F, 100F) / 100F;
        float costMul = shield.stats().getOrDefault("block_cost", 100F) / 100F
                * (1F - Math.min(90F, stats.stats().get("block_cost_reduction")) / 100F);
        float cost = guard ? 0F : (rules.baseCost() + rules.perDamage() * amount) * costMul;
        float stamina = stats.getStamina();
        if (!guard) {
            Stamina.pause(player);
        }
        boolean broke = stamina < cost;
        if (broke) {
            block *= cost <= 0F ? 1F : stamina / cost;  // a parte que a stamina pagou
            stats.setStamina(0F);
        } else {
            stats.setStamina(stamina - cost);
        }
        float blocked = amount * block;
        if (blocked > 0.05F) {
            DamageNumbers.send(player, player, blocked, DamageNumbers.Kind.ABSORBED);
            Riposte.blocked(player);
        }
        player.level().playSound(null, player.blockPosition(), SoundEvents.SHIELD_BLOCK, SoundSource.PLAYERS, 0.9F,
                0.85F + player.getRandom().nextFloat() * 0.3F);
        if (broke) {
            breakGuard(player, rules);
        }
        return amount - blocked;
    }

    /** Guarda quebrada: escudo abaixado (não levanta por um tempo) e atordoado. */
    private static void breakGuard(ServerPlayer player, MeleeRules.Block rules) {
        ItemStack shield = player.getUseItem();
        player.stopUsingItem();
        // Maestria de Escudo: a guarda volta antes
        float keep = 1F - Math.min(100F, PlayerStatsManager.get(player).stats().get("guard_break_reduction")) / 100F;
        int broken = Math.round(rules.guardBreakTicks() * keep);
        if (!shield.isEmpty() && rules.raiseCooldownTicks() > 0) {
            player.getCooldowns().addCooldown(shield.getItem(),
                    Math.round(rules.raiseCooldownTicks() * keep) + broken);
        }
        if (broken > 0) {
            player.addEffect(new MobEffectInstance(ModEffects.STUNNED, broken, 0, false, false, true));
        }
        player.level().playSound(null, player.blockPosition(), SoundEvents.SHIELD_BREAK, SoundSource.PLAYERS, 1F, 0.9F);
    }

    /** O bloqueio do jogo fica desligado para o jogador: quem decide é {@link #onIncoming}. */
    @SubscribeEvent
    public static void onVanillaBlock(LivingShieldBlockEvent event) {
        if (event.getEntity() instanceof Player) {
            event.setBlocked(false);
        }
    }

    /**
     * A pausa da regeneração da stamina (7.3): depois de esquivar, bloquear um golpe ou usar skill, e enquanto o escudo
     * está levantado. Quem regenera ({@code PlayerStatsManager}) pergunta aqui.
     */
    public static final class Stamina {
        private Stamina() {}

        private static final Map<UUID, Long> PAUSED_UNTIL = new ConcurrentHashMap<>();

        public static void pause(ServerPlayer player) {
            int ticks = MeleeRules.get().staminaPauseTicks();
            if (ticks > 0) {
                PAUSED_UNTIL.put(player.getUUID(), player.level().getGameTime() + ticks);
            }
        }

        /** A stamina deste jogador está sem regenerar agora. */
        public static boolean paused(ServerPlayer player) {
            if (isBlocking(player)) {
                return true;
            }
            Long until = PAUSED_UNTIL.get(player.getUUID());
            if (until == null) {
                return false;
            }
            if (player.level().getGameTime() >= until) {
                PAUSED_UNTIL.remove(player.getUUID());
                return false;
            }
            return true;
        }

        public static void forget(UUID player) {
            PAUSED_UNTIL.remove(player);
        }
    }
}
