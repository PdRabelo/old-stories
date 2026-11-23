package com.oldstories.skill;

import com.oldstories.OldStories;
import com.oldstories.combat.DamageNumbers;
import com.oldstories.network.SyncSkillStatePayload;
import com.oldstories.player.ClassDefinition;
import com.oldstories.player.PlayerStats;
import com.oldstories.player.PlayerStatsManager;
import com.oldstories.player.StatFormulas;
import com.oldstories.registry.ModAttachments;

import net.minecraft.ChatFormatting;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.entity.ai.attributes.AttributeInstance;
import net.minecraft.world.entity.ai.attributes.AttributeModifier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.player.Player;
import net.neoforged.neoforge.network.PacketDistributor;

/**
 * Regras de uso de skills no servidor: validação, mana, recargas, conjuração, interrupção e escudo.
 * O cliente só pede ("usar o slot 2"); quem decide é sempre o servidor.
 */
public final class SkillManager {
    private SkillManager() {}

    private static final ResourceLocation CASTING_SLOWDOWN =
            ResourceLocation.fromNamespaceAndPath(OldStories.MODID, "casting_slowdown");

    public static SkillState state(Player player) {
        return player.getData(ModAttachments.SKILL_STATE);
    }

    // --- Uso ---

    public static void tryUse(ServerPlayer player, int slot) {
        if (player.isDeadOrDying() || player.isSpectator()) {
            return;
        }
        PlayerStats stats = PlayerStatsManager.get(player);
        ClassDefinition playerClass = stats.getClassDefinition();
        Skill skill = playerClass == null ? null : Skills.get(playerClass.skillInSlot(slot));
        if (skill == null) {
            return;
        }
        SkillState state = state(player);
        long now = player.serverLevel().getGameTime();

        if (state.isCasting() || now < state.globalCooldownUntil) {
            return;
        }
        long cooldownUntil = state.cooldownUntil(skill);
        if (now < cooldownUntil) {
            int seconds = (int) Math.ceil((cooldownUntil - now) / 20.0);
            feedback(player, Component.translatable("message.oldstories.skill.cooldown", seconds));
            return;
        }
        if (stats.getMana() < skill.manaCost()) {
            feedback(player, Component.translatable("message.oldstories.skill.no_mana"));
            return;
        }

        int castTicks = skill.castTicks(stats);
        if (castTicks <= 0) {
            release(player, stats, state, skill, now);
        } else {
            state.startCast(skill, now, now + castTicks);
            setCastingSlowdown(player, true);
            skill.onCastStart(player);
        }
        sync(player);
    }

    /** A skill sai: gasta mana, inicia recargas e aplica o efeito. */
    private static void release(ServerPlayer player, PlayerStats stats, SkillState state, Skill skill, long now) {
        stats.setMana(stats.getMana() - skill.manaCost());
        state.globalCooldownUntil = now + StatFormulas.GLOBAL_COOLDOWN_TICKS;
        if (skill.cooldownTicks() > 0) {
            state.cooldownUntil.put(skill.id().toString(), now + skill.cooldownTicks());
        }
        skill.execute(player, stats);
    }

    public static void tick(ServerPlayer player) {
        SkillState state = state(player);
        long now = player.serverLevel().getGameTime();

        if (state.isCasting()) {
            if (player.isDeadOrDying()) {
                state.clearCast();
                return;
            }
            if (now >= state.castEnd) {
                // Relê a skill (pode ter mudado num /reload durante o cast).
                Skill skill = Skills.get(state.castingSkill.id());
                if (skill == null) {
                    state.clearCast();
                    setCastingSlowdown(player, false);
                    sync(player);
                    return;
                }
                state.clearCast();
                setCastingSlowdown(player, false);
                PlayerStats stats = PlayerStatsManager.get(player);
                if (stats.getMana() >= skill.manaCost()) {
                    release(player, stats, state, skill, now);
                } else {
                    feedback(player, Component.translatable("message.oldstories.skill.no_mana"));
                }
                sync(player);
            } else if (player.tickCount % 3 == 0) {
                player.serverLevel().sendParticles(ParticleTypes.ENCHANT, player.getX(), player.getY() + 1.0,
                        player.getZ(), 6, 0.4, 0.6, 0.4, 0.5);
            }
        }

        HandEffects.tick(player, state);

        if (state.shield > 0) {
            if (now >= state.shieldUntil) {
                clearShield(player, state);
            } else if (player.tickCount % 5 == 0) {
                player.serverLevel().sendParticles(ParticleTypes.END_ROD, player.getX(), player.getY() + 1.0,
                        player.getZ(), 2, 0.5, 0.7, 0.5, 0.0);
            }
        }
    }

    // --- Interrupção ---

    /** Chamado depois que o jogador leva dano na vida (o escudo já absorveu o que podia). */
    public static void onDamageTaken(ServerPlayer player, float damage) {
        SkillState state = state(player);
        if (!state.isCasting()) {
            return;
        }
        if (damage > 0 && damage >= StatFormulas.CAST_INTERRUPT_MIN_DAMAGE) {
            interrupt(player, state);
        }
    }

    private static void interrupt(ServerPlayer player, SkillState state) {
        state.clearCast();
        setCastingSlowdown(player, false);
        state.globalCooldownUntil = player.serverLevel().getGameTime() + StatFormulas.GLOBAL_COOLDOWN_TICKS;
        feedback(player, Component.translatable("message.oldstories.skill.interrupted"));
        player.level().playSound(null, player.blockPosition(), SoundEvents.GLASS_BREAK, SoundSource.PLAYERS, 0.6F, 1.5F);
        sync(player);
    }

    private static void setCastingSlowdown(ServerPlayer player, boolean active) {
        AttributeInstance speed = player.getAttribute(Attributes.MOVEMENT_SPEED);
        if (speed == null) {
            return;
        }
        speed.removeModifier(CASTING_SLOWDOWN);
        if (active) {
            speed.addTransientModifier(new AttributeModifier(CASTING_SLOWDOWN, -StatFormulas.CASTING_SLOWDOWN,
                    AttributeModifier.Operation.ADD_MULTIPLIED_TOTAL));
        }
    }

    // --- Esquiva ---

    /**
     * Pedido de esquiva vindo do cliente. O impulso de movimento já foi aplicado no cliente
     * (o movimento do jogador é do cliente); aqui o servidor cobra a stamina e abre a janela
     * de invulnerabilidade. Esquivar cancela uma conjuração em andamento.
     */
    public static void tryDodge(ServerPlayer player) {
        if (player.isDeadOrDying() || player.isSpectator()) {
            return;
        }
        SkillState state = state(player);
        long now = player.serverLevel().getGameTime();
        PlayerStats stats = PlayerStatsManager.get(player);
        if (now < state.dodgeCooldownUntil || stats.getStamina() < StatFormulas.DODGE_STAMINA_COST) {
            return;
        }
        stats.setStamina(stats.getStamina() - StatFormulas.DODGE_STAMINA_COST);
        state.dodgeCooldownUntil = now + StatFormulas.DODGE_COOLDOWN_TICKS;
        state.dodgeInvulnerableUntil = now + StatFormulas.DODGE_INVULNERABLE_TICKS;

        if (state.isCasting()) {
            state.clearCast();
            setCastingSlowdown(player, false);
            sync(player);
        }
        player.serverLevel().sendParticles(ParticleTypes.CLOUD, player.getX(), player.getY() + 0.2, player.getZ(),
                6, 0.3, 0.1, 0.3, 0.02);
        player.level().playSound(null, player.blockPosition(), SoundEvents.PHANTOM_FLAP, SoundSource.PLAYERS,
                0.6F, 1.6F);
    }

    /** Durante a janela da esquiva, o jogador não leva dano. */
    public static boolean isDodging(ServerPlayer player) {
        return player.serverLevel().getGameTime() < state(player).dodgeInvulnerableUntil;
    }

    // --- Escudo ---

    public static void applyShield(ServerPlayer player, float amount, int durationTicks) {
        SkillState state = state(player);
        state.shield = amount;
        state.shieldMax = amount;
        state.shieldUntil = player.serverLevel().getGameTime() + durationTicks;
        sync(player);
    }

    /** O escudo absorve o dano antes de chegar na vida. Retorna o dano que sobra. */
    public static float absorbWithShield(ServerPlayer player, float damage) {
        SkillState state = state(player);
        if (state.shield <= 0 || damage <= 0) {
            return damage;
        }
        float absorbed = Math.min(state.shield, damage);
        state.shield -= absorbed;
        DamageNumbers.send(player, player, absorbed, DamageNumbers.Kind.ABSORBED);
        if (state.shield <= 0) {
            clearShield(player, state);
            player.level().playSound(null, player.blockPosition(), SoundEvents.AMETHYST_CLUSTER_BREAK,
                    SoundSource.PLAYERS, 0.8F, 1.0F);
        } else {
            sync(player);
        }
        return damage - absorbed;
    }

    private static void clearShield(ServerPlayer player, SkillState state) {
        state.shield = 0;
        state.shieldMax = 0;
        state.shieldUntil = 0;
        sync(player);
    }

    // --- Sincronização ---

    public static void sync(ServerPlayer player) {
        PlayerStats stats = PlayerStatsManager.get(player);
        PacketDistributor.sendToPlayer(player, SyncSkillStatePayload.from(stats.getClassDefinition(), state(player),
                player.serverLevel().getGameTime()));
    }

    private static void feedback(ServerPlayer player, Component message) {
        player.displayClientMessage(message.copy().withStyle(ChatFormatting.RED), true);
    }
}
