package com.oldstories.skill;

import javax.annotation.Nullable;

import com.oldstories.OldStories;
import com.oldstories.combat.DamageNumbers;
import com.oldstories.network.SyncSkillStatePayload;
import com.oldstories.player.ClassDefinition;
import com.oldstories.player.CombatRules;
import com.oldstories.player.PlayerStats;
import com.oldstories.player.PlayerStatsManager;
import com.oldstories.player.StatFormulas;
import com.oldstories.registry.ModAttachments;
import com.oldstories.spell.PlayerCaster;
import com.oldstories.spell.ShieldFx;
import com.oldstories.spell.SkillRun;
import com.oldstories.spell.SkillRuns;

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
        com.oldstories.lab.LabHooks.skillRequested(player, slot);   // laboratório de combate: mira vista pelo servidor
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
        PlayerCaster caster = new PlayerCaster(player);
        if (!caster.canPay(skill.definition().cost())) {
            feedback(player, Component.translatable("message.oldstories.skill.no_mana"));
            return;
        }

        int castTicks = skill.castTicks(stats);
        // A linha do tempo começa já na conjuração (alvo fixado, telegrafia, efeito de conjuração).
        state.cancelRun();
        state.run = SkillRuns.start(caster, skill, castTicks, false);
        if (castTicks <= 0) {
            release(player, stats, state, skill, now);
        } else {
            state.startCast(skill, now, now + castTicks);
            setCastingSlowdown(player, true);
        }
        sync(player);
    }

    /** A skill sai: paga o custo, inicia recargas e aplica o efeito (ou solta a linha do tempo V2). */
    private static void release(ServerPlayer player, PlayerStats stats, SkillState state, Skill skill, long now) {
        if (!new PlayerCaster(player).spend(skill.definition().cost())) {
            state.cancelRun();
            feedback(player, Component.translatable("message.oldstories.skill.no_mana"));
            return;
        }
        state.globalCooldownUntil = now + StatFormulas.GLOBAL_COOLDOWN_TICKS;
        if (skill.cooldownTicks() > 0) {
            state.cooldownUntil.put(skill.id().toString(), now + skill.cooldownTicks());
        }
        if (state.run != null) {
            state.run.release();
            state.run = null;
        }
    }

    public static void tick(ServerPlayer player) {
        SkillState state = state(player);
        long now = player.serverLevel().getGameTime();

        if (state.isCasting()) {
            if (player.isDeadOrDying()) {
                state.clearCast();
                state.cancelRun();
                return;
            }
            if (now >= state.castEnd) {
                // Relê a skill (pode ter mudado num /reload durante o cast).
                Skill skill = Skills.get(state.castingSkill.id());
                if (skill == null) {
                    state.clearCast();
                    state.cancelRun();
                    setCastingSlowdown(player, false);
                    sync(player);
                    return;
                }
                state.clearCast();
                setCastingSlowdown(player, false);
                release(player, PlayerStatsManager.get(player), state, skill, now);
                sync(player);
            } else if (player.tickCount % 3 == 0 && !hasCastVisual(state.castingSkill)) {
                player.serverLevel().sendParticles(ParticleTypes.ENCHANT, player.getX(), player.getY() + 1.0,
                        player.getZ(), 6, 0.4, 0.6, 0.4, 0.5);
            }
        }

        HandEffects.tick(player, state);

        if (state.shield > 0) {
            if (now >= state.shieldUntil) {
                clearShield(player, state, false);
            } else if (player.tickCount % 5 == 0 && state.shieldFx == null) {
                // Escudo V2 tem casca própria; estas faíscas vanilla só valem para o escudo legado.
                player.serverLevel().sendParticles(ParticleTypes.END_ROD, player.getX(), player.getY() + 1.0,
                        player.getZ(), 2, 0.5, 0.7, 0.5, 0.0);
            }
        }
    }

    /** Skill V2 com efeito de conjuração próprio: as partículas genéricas de conjuração não aparecem. */
    private static boolean hasCastVisual(Skill skill) {
        return skill.definition().timeline().map(spec -> spec.phases().cast().fx().isPresent()
                || spec.telegraph().isPresent()).orElse(false);
    }

    // --- Interrupção ---

    /** Chamado depois que o jogador leva dano na vida (o escudo já absorveu o que podia). */
    public static void onDamageTaken(ServerPlayer player, float damage) {
        SkillState state = state(player);
        if (!state.isCasting()) {
            return;
        }
        SkillRun run = state.run;
        if (run != null && !run.interruptible()) {
            return;
        }
        if (damage > 0 && damage >= StatFormulas.CAST_INTERRUPT_MIN_DAMAGE) {
            interrupt(player, state);
        }
    }

    private static void interrupt(ServerPlayer player, SkillState state) {
        state.clearCast();
        state.cancelRun();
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
        CombatRules.Dodge dodge = CombatRules.rules().dodge();
        float cost = dodgeCost(state, stats, now);
        if (now < state.dodgeCooldownUntil || stats.getStamina() < cost) {
            return;
        }
        state.dodgeChain = now - state.lastDodge <= dodge.fatigueWindowTicks() ? state.dodgeChain + 1 : 0;
        state.lastDodge = now;
        stats.setStamina(stats.getStamina() - cost);
        state.dodgeCooldownUntil = now + dodge.cooldownTicks();
        state.dodgeInvulnerableUntil = now + dodge.invulnerableTicks();    // janela fixa: atributo nenhum mexe

        if (state.isCasting()) {
            state.clearCast();
            state.cancelRun();
            setCastingSlowdown(player, false);
            sync(player);
        }
        player.serverLevel().sendParticles(ParticleTypes.CLOUD, player.getX(), player.getY() + 0.2, player.getZ(),
                6, 0.3, 0.1, 0.3, 0.02);
        player.level().playSound(null, player.blockPosition(), SoundEvents.PHANTOM_FLAP, SoundSource.PLAYERS,
                0.6F, 1.6F);
    }

    /**
     * O custo da próxima esquiva: o base, mais {@code fatigue_step}% por esquiva colada na anterior (dentro da janela
     * de fadiga), menos a parte que a AGI tira ({@code dodge_fatigue_reduction}).
     */
    public static float dodgeCost(SkillState state, PlayerStats stats, long now) {
        CombatRules.Dodge dodge = CombatRules.rules().dodge();
        int chain = now - state.lastDodge <= dodge.fatigueWindowTicks() ? state.dodgeChain + 1 : 0;
        float extra = chain * dodge.fatigueStep() / 100F * (1F - stats.stats().get("dodge_fatigue_reduction") / 100F);
        return dodge.cost() * (1F + Math.max(0F, extra));
    }

    /**
     * Laboratório de combate (docs/LAB_COMBATE.md): zera conjuração, recargas, escudo e a fadiga da esquiva, para
     * todo roteiro começar com o personagem descansado.
     */
    public static void resetForLab(ServerPlayer player) {
        SkillState state = state(player);
        state.cancelRun();
        state.clearCast();
        state.cooldownUntil.clear();
        state.globalCooldownUntil = 0;
        state.dodgeInvulnerableUntil = 0;
        state.dodgeCooldownUntil = 0;
        state.lastDodge = Long.MIN_VALUE / 2;
        state.dodgeChain = 0;
        state.shield = 0;
        state.shieldMax = 0;
        state.shieldUntil = 0;
        setCastingSlowdown(player, false);
        sync(player);
    }

    /** Durante a janela da esquiva, o jogador não leva dano. */
    public static boolean isDodging(ServerPlayer player) {
        return player.serverLevel().getGameTime() < state(player).dodgeInvulnerableUntil;
    }

    // --- Escudo ---

    public static void applyShield(ServerPlayer player, float amount, int durationTicks) {
        applyShield(player, amount, durationTicks, null);
    }

    /** Escudo com casca e quebra (evento {@code shield} da V2). Trocar o escudo solta a casca anterior, sem pulso. */
    public static void applyShield(ServerPlayer player, float amount, int durationTicks, @Nullable ShieldFx fx) {
        SkillState state = state(player);
        if (state.shieldFx != null) {
            state.shieldFx.end(player, true);
        }
        state.shield = amount;
        state.shieldMax = amount;
        state.shieldUntil = player.serverLevel().getGameTime() + durationTicks;
        state.shieldFx = fx;
        if (fx != null) {
            fx.begin(player);
        }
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
            ShieldFx fx = state.shieldFx;
            clearShield(player, state, true);
            player.level().playSound(null, player.blockPosition(), SoundEvents.AMETHYST_CLUSTER_BREAK,
                    SoundSource.PLAYERS, 0.8F, 1.0F);
            if (fx != null) {
                fx.onBreak(player);
            }
        } else {
            if (state.shieldFx != null) {
                state.shieldFx.onHit(player);
            }
            sync(player);
        }
        return damage - absorbed;
    }

    /** @param broke o dano zerou o escudo (a casca some na hora); falso = expirou (a casca toca a saída) */
    private static void clearShield(ServerPlayer player, SkillState state, boolean broke) {
        if (state.shieldFx != null) {
            state.shieldFx.end(player, broke);
            state.shieldFx = null;
        }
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
