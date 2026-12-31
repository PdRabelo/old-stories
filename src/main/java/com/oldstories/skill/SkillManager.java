package com.oldstories.skill;

import javax.annotation.Nullable;

import com.oldstories.OldStories;
import com.oldstories.combat.DamageNumbers;
import com.oldstories.combat.melee.MeleeServer;
import com.oldstories.combat.melee.ShieldBlock;
import com.oldstories.combat.melee.WarriorStates;
import com.oldstories.combat.melee.WeaponEffects;
import com.oldstories.network.SyncSkillStatePayload;
import com.oldstories.player.CombatRules;
import com.oldstories.player.PlayerStats;
import com.oldstories.player.PlayerStatsManager;
import com.oldstories.player.StatFormulas;
import com.oldstories.registry.ModAttachments;
import com.oldstories.spell.HealthCost;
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
import net.minecraft.world.phys.Vec3;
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

    /** Sem tecla para segurar nem para andar: a skill de segurar solta cheia sozinha. */
    public static void tryUse(ServerPlayer player, int slot) {
        tryUse(player, slot, 0, 0, false);
    }

    /**
     * @param forward teclas de andar neste momento (-1, 0 ou 1; só a direção)
     * @param held    quem pediu segura uma tecla e vai avisar quando soltar ({@link #releaseKey})
     */
    public static void tryUse(ServerPlayer player, int slot, int forward, int left, boolean held) {
        com.oldstories.lab.LabHooks.skillRequested(player, slot);   // laboratório de combate: mira vista pelo servidor
        SkillState state = state(player);
        state.queued = null;                            // o pedido novo vale no lugar do guardado
        if (attempt(player, slot, forward, left, held)) {
            state.queued = new SkillState.Queued(slot, forward, left, held, false,
                    player.serverLevel().getGameTime() + CombatRules.rules().skillUse().queueTicks());
        }
    }

    /** O pedido guardado tenta de novo a cada tick, até sair ou vencer. */
    private static void retry(ServerPlayer player, SkillState state, long now) {
        SkillState.Queued q = state.queued;
        if (q == null) {
            return;
        }
        if (now > q.until() || !attempt(player, q.slot(), q.forward(), q.left(), q.held())) {
            state.queued = null;
            if (q.released() && state.isCasting() && state.castingSlot == q.slot()) {
                state.chargeReleased = true;            // a tecla da skill de segurar já tinha soltado
            }
        }
    }

    /** Usa a skill do slot, se der. Verdadeiro = agora não, mas daqui a pouco sim: guarda o pedido. */
    private static boolean attempt(ServerPlayer player, int slot, int forward, int left, boolean held) {
        if (player.isDeadOrDying() || player.isSpectator()) {
            return false;
        }
        PlayerStats stats = PlayerStatsManager.get(player);
        Skill skill = SkillTrees.skillInSlot(stats, slot);
        if (skill == null) {
            return false;
        }
        skill = skill.forWeapon(player);
        SkillState state = state(player);
        long now = player.serverLevel().getGameTime();
        if (state.canRecast(skill) && com.oldstories.spell.Captures.recast(player, skill.id())) {
            sync(player);                               // estoura quem ela prendeu: de graça, sem mexer na recarga
            return false;
        }
        state.setMove(forward, left);

        // a que não usa o corpo (Último Suspiro, Inabalável) sai no meio de qualquer coisa, até atordoado
        boolean loose = skill.definition().loose();
        long wait = state.canRepeat(skill, now) ? 0 : Math.max(0, state.cooldownUntil(skill) - now);
        boolean soon = wait <= CombatRules.rules().skillUse().queueTicks();
        if (!loose && (state.isCasting() || now < state.globalCooldownUntil || MeleeServer.blocksSkill(player))) {
            return soon;
        }
        if (wait > 0) {
            if (soon) {
                return true;
            }
            feedback(player, Component.translatable("message.oldstories.skill.cooldown", (int) Math.ceil(wait / 20.0)));
            return false;
        }
        PlayerCaster caster = new PlayerCaster(player);
        if (!caster.canPay(skill.definition().cost())) {
            feedback(player, cannotPay(stats, skill));
            return false;
        }
        if (!HealthCost.canPay(skill.definition().cost(), player.getHealth(), player.getMaxHealth())) {
            feedback(player, Component.translatable("message.oldstories.skill.no_health"));
            return false;
        }
        if (skill.definition().needsWeapon() && (player.isPassenger() || WeaponEffects.isStunned(player)
                || !MeleeServer.weaponReady(player))) {
            return false;
        }
        if (skill.definition().needsShield() && !ShieldBlock.canRaise(player)) {
            feedback(player, Component.translatable("message.oldstories.skill.needs_shield"));
            return false;
        }
        java.util.Optional<Component> blocker = skill.definition().blocker(player);
        if (blocker.isPresent()) {
            feedback(player, blocker.get());
            return false;
        }
        if (loose) {
            releaseLoose(player, caster, state, skill, now);
            return false;
        }

        if (skill.definition().needsWeapon()) {
            MeleeServer.yieldBody(player);              // corta o fim da skill anterior
        }
        int castTicks = skill.castTicks(stats);
        // A linha do tempo começa já na conjuração (alvo fixado, telegrafia, efeito de conjuração).
        state.cancelRun();
        state.run = SkillRuns.start(caster, skill, castTicks, false);
        HealthCost.pay(player, skill.definition().cost(), state.run);      // na hora: cortar o preparo não devolve
        if (castTicks <= 0) {
            release(player, stats, state, skill, now, false, 1F);
        } else {
            startCast(state, skill, now, castTicks, held ? slot : -1);
            CastStyle.casting(player, skill);
            setCastingSlowdown(player, !walksFree(skill));
        }
        sync(player);
        return false;
    }

    /** Começa a conjuração; na de segurar ({@code CastCharge}), ela vai até a tecla de {@code slot} soltar (-1 = solta cheia). */
    private static void startCast(SkillState state, Skill skill, long now, int castTicks, int slot) {
        com.oldstories.spell.CastCharge charge = chargeOf(skill);
        state.startCast(skill, now, now + castTicks + (charge == null ? 0 : charge.holdTicks()));
        state.lastCast = now;
        if (charge != null) {
            state.chargeFull = castTicks;
            state.chargeMin = Math.min(charge.minTicks(), castTicks);
            state.chargeAuto = slot < 0;
            state.castingSlot = slot;
        }
    }

    @Nullable
    private static com.oldstories.spell.CastCharge chargeOf(Skill skill) {
        return skill.definition().timeline().flatMap(spec -> spec.phases().cast().charge()).orElse(null);
    }

    /** O jogador soltou a tecla do slot: a skill que ele segurava sai (no mínimo, se ainda não chegou lá). */
    public static void releaseKey(ServerPlayer player, int slot) {
        SkillState state = state(player);
        SkillState.Queued q = state.queued;
        if (q != null && q.slot() == slot) {
            state.queued = new SkillState.Queued(slot, q.forward(), q.left(), q.held(), true, q.until());
        } else if (state.isCasting() && state.chargeFull > 0 && state.castingSlot == slot) {
            state.chargeReleased = true;
        }
    }

    /** Hora de a conjuração acabar? */
    private static boolean castDone(SkillState state, long now) {
        long held = now - state.castStart;
        return now >= state.castEnd || state.chargeFull > 0 && held >= state.chargeMin
                && (state.chargeReleased || state.chargeAuto && held >= state.chargeFull);
    }

    /** Alguém ficou preso por {@code id} (ou já não há ninguém): a barra mostra se usar de novo estoura. */
    public static void setRecast(ServerPlayer player, ResourceLocation id, boolean ready) {
        SkillState state = state(player);
        if (ready ? state.recastReady.add(id.toString()) : state.recastReady.remove(id.toString())) {
            sync(player);
        }
    }

    /** A skill que não usa o corpo: paga e sai, sem mexer na conjuração em curso nem na recarga global. */
    private static void releaseLoose(ServerPlayer player, PlayerCaster caster, SkillState state, Skill skill, long now) {
        if (!caster.spend(skill.definition().cost())) {
            return;
        }
        com.oldstories.lab.LabHooks.skillReleased(player, skill.id());
        SkillRun run = SkillRuns.start(caster, skill, 0, true);
        HealthCost.pay(player, skill.definition().cost(), run);
        PlayerStatsManager.markCombat(player);
        state.spendCharge(skill, now);
        if (skill.definition().cost().stamina() > 0) {
            ShieldBlock.Stamina.pause(player);
        }
        if (run != null) {
            run.release();
        }
        sync(player);
    }

    /** O jogador aprendeu {@code id}. */
    public static boolean knows(ServerPlayer player, ResourceLocation id) {
        return PlayerStatsManager.get(player).skills().rank(id) > 0;
    }

    /**
     * Conjura {@code id} de graça, no rank em que o jogador a aprendeu, sem gastar a recarga dela (o Golpe de Escudo do fim
     * do Avanço de Muralha). Falso se ele não a aprendeu ou não pode usá-la agora.
     */
    public static boolean castFree(ServerPlayer player, ResourceLocation id) {
        PlayerStats stats = PlayerStatsManager.get(player);
        int rank = stats.skills().rank(id);
        Skill skill = rank <= 0 ? null : Skills.get(id, rank);
        SkillState state = state(player);
        if (skill == null || !skill.isTimeline() || state.isCasting() || MeleeServer.locked(player)
                || !player.isAlive() || WeaponEffects.isStunned(player)) {
            return false;
        }
        skill = skill.forWeapon(player);
        if (skill.definition().needsShield() && !ShieldBlock.canRaise(player)
                || skill.definition().needsWeapon() && !MeleeServer.weaponReady(player)) {
            return false;
        }
        long now = player.serverLevel().getGameTime();
        int castTicks = skill.castTicks(stats);
        state.cancelRun();
        state.run = SkillRuns.start(new PlayerCaster(player), skill, castTicks, false);
        if (castTicks <= 0) {
            release(player, stats, state, skill, now, true, 1F);
        } else {
            startCast(state, skill, now, castTicks, -1);
            CastStyle.casting(player, skill);
            state.castFree = true;
            setCastingSlowdown(player, !walksFree(skill));
        }
        sync(player);
        return true;
    }

    /**
     * {@code id} pode sair de novo nos próximos {@code ticks}, só pelo custo (o segundo Salto Esmagador). A própria
     * repetição não abre outra.
     */
    public static void openRepeat(ServerPlayer player, ResourceLocation id, int ticks) {
        SkillState state = state(player);
        if (ticks > 0 && !id.toString().equals(state.repeated)) {
            state.repeatUntil.put(id.toString(), player.serverLevel().getGameTime() + ticks);
            sync(player);
        }
    }

    /** O que falta para pagar a skill: stamina ou mana. */
    private static Component cannotPay(PlayerStats stats, Skill skill) {
        return Component.translatable(stats.getStamina() < skill.definition().cost().stamina()
                ? "message.oldstories.skill.no_stamina" : "message.oldstories.skill.no_mana");
    }

    /**
     * A skill sai: paga o custo, inicia recargas e aplica o efeito (ou solta a linha do tempo V2). {@code charge}: a carga (1 =
     * cheia, e sempre 1 na que não se segura).
     */
    private static void release(ServerPlayer player, PlayerStats stats, SkillState state, Skill skill, long now,
                                boolean free, float charge) {
        if (!free && !new PlayerCaster(player).spend(skill.definition().cost())) {
            state.cancelRun();
            CastStyle.stopped(player, skill);
            feedback(player, cannotPay(stats, skill));
            return;
        }
        com.oldstories.lab.LabHooks.skillReleased(player, skill.id());
        CastStyle.released(player, state, skill);
        // na skill de arma quem segura a próxima é o corpo ({@link MeleeServer#blocksSkill}), não a recarga global
        state.globalCooldownUntil = now + (skill.definition().needsWeapon()
                ? CombatRules.rules().skillUse().weaponGlobalTicks() : StatFormulas.GLOBAL_COOLDOWN_TICKS);
        state.lastCast = now;
        PlayerStatsManager.markCombat(player);
        if (!free) {
            boolean repeat = state.canRepeat(skill, now) && now < state.cooldownUntil(skill);
            state.repeatUntil.remove(skill.id().toString());
            state.repeated = repeat ? skill.id().toString() : null;
            if (!repeat) {
                state.spendCharge(skill, now);
            }
        }
        if (state.run != null) {
            state.run.release(charge);
            state.run = null;
        }
    }

    public static void tick(ServerPlayer player) {
        SkillState state = state(player);
        long now = player.serverLevel().getGameTime();

        if (state.isCasting()) {
            if (player.isDeadOrDying()) {
                CastStyle.stopped(player, state.castingSkill);
                state.clearCast();
                state.cancelRun();
                return;
            }
            if (castDone(state, now)) {
                // Relê a skill no mesmo rank (pode ter mudado num /reload durante o cast).
                Skill skill = Skills.get(state.castingSkill.id(), state.castingSkill.rank());
                if (skill == null) {
                    CastStyle.stopped(player, state.castingSkill);
                    state.clearCast();
                    state.cancelRun();
                    setCastingSlowdown(player, false);
                    sync(player);
                    return;
                }
                boolean free = state.castFree;
                com.oldstories.spell.CastCharge spec = chargeOf(skill);
                float charge = spec == null || state.chargeFull <= 0 ? 1F
                        : spec.at((int) (now - state.castStart), state.chargeFull);
                state.clearCast();
                setCastingSlowdown(player, false);
                release(player, PlayerStatsManager.get(player), state, skill, now, free, charge);
                sync(player);
            } else if (player.tickCount % 3 == 0 && !hasCastVisual(state.castingSkill)) {
                player.serverLevel().sendParticles(ParticleTypes.ENCHANT, player.getX(), player.getY() + 1.0,
                        player.getZ(), 6, 0.4, 0.6, 0.4, 0.5);
            }
        }

        retry(player, state, now);

        if (!state.repeatUntil.isEmpty() && state.repeatUntil.values().removeIf(until -> now >= until)) {
            sync(player);                               // a janela da repetição passou: a barra volta a mostrar a recarga
        }

        HandEffects.tick(player, state);
        if (player.tickCount % 4 == 0) {
            chargeFxTick(player, state, now);
        }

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

    /**
     * Efeito de carga cheia ({@code charge_fx}, a runa do Projétil Arcano no rank 3): toca preso ao jogador enquanto a
     * skill da barra tem todas as cargas, em combate; some quando uma carga é gasta ou o combate acaba.
     */
    private static void chargeFxTick(ServerPlayer player, SkillState state, long now) {
        PlayerStats stats = PlayerStatsManager.get(player);
        boolean fighting = state.isCombatMode() && PlayerStatsManager.inCombat(player);
        java.util.Set<String> want = new java.util.HashSet<>();
        java.util.Map<String, ResourceLocation> fxOf = new java.util.HashMap<>();
        for (int slot = 0; slot < com.oldstories.player.ClassDefinition.SKILL_PLACES; slot++) {
            Skill skill = SkillTrees.skillInSlot(stats, slot);
            if (skill == null || skill.charges() <= 1 || skill.definition().chargeFx().isEmpty()) {
                continue;
            }
            String id = skill.id().toString();
            fxOf.put(id, skill.definition().chargeFx().get());
            if (fighting && !player.isInvisible() && state.charges(skill, now) >= skill.charges()) {
                want.add(id);
            }
        }
        for (String id : want) {
            if (state.chargeFxOn.add(id)) {
                Vec3 look = player.getLookAngle();
                com.oldstories.fx.FxNet.play(player.serverLevel(), fxOf.get(id), player.position(),
                        new Vec3(look.x, 0, look.z), 0F, player, player, java.util.List.of());
            }
        }
        java.util.Iterator<String> it = state.chargeFxOn.iterator();
        while (it.hasNext()) {
            String id = it.next();
            if (!want.contains(id)) {
                ResourceLocation fx = fxOf.get(id);
                if (fx != null) {
                    com.oldstories.fx.FxNet.release(player, fx, true);
                }
                it.remove();
            }
        }
    }

    /** Skill V2 com efeito de conjuração próprio: as partículas genéricas de conjuração não aparecem. */
    private static boolean hasCastVisual(Skill skill) {
        return skill.definition().timeline().map(spec -> spec.phases().cast().fx().isPresent()
                || spec.telegraph().isPresent() || spec.events().stream().anyMatch(e -> e.action().showsCast())).orElse(false);
    }

    // --- Interrupção ---

    /** Chamado depois que o jogador leva dano na vida (o escudo já absorveu o que podia). */
    public static void onDamageTaken(ServerPlayer player, float damage) {
        SkillState state = state(player);
        if (!state.isCasting()) {
            return;
        }
        SkillRun run = state.run;
        if (run != null && !run.interruptible() || WarriorStates.unshakable(player)) {
            return;
        }
        // Concentração (docs/CLASSES_MAGO.md 6.1): golpe abaixo de cast_interrupt_threshold% da vida máxima não
        // interrompe.
        float threshold = PlayerStatsManager.get(player).stats().get("cast_interrupt_threshold") / 100F
                * player.getMaxHealth();
        if (damage > 0 && damage >= Math.max(StatFormulas.CAST_INTERRUPT_MIN_DAMAGE, threshold)) {
            if (state.castForgiven < PlayerStatsManager.get(player).stats().get("cast_forgive")) {
                state.castForgiven++;                   // Concentração: o primeiro golpe de cada conjuração não corta
                return;
            }
            interrupt(player, state);
        }
    }

    /** Corta a conjuração {@code run} qualquer que seja o dano (o golpe carregado de quem foi atordoado ou empurrado). */
    public static void breakCast(ServerPlayer player, SkillRun run) {
        SkillState state = state(player);
        if (state.isCasting() && state.run == run) {
            interrupt(player, state);
        } else {
            run.cancel();                               // solta sem controlador (/oldstories skill test)
        }
    }

    private static void interrupt(ServerPlayer player, SkillState state) {
        CastStyle.stopped(player, state.castingSkill);
        state.clearCast();
        state.queued = null;
        state.cancelRun();
        setCastingSlowdown(player, false);
        state.globalCooldownUntil = player.serverLevel().getGameTime() + StatFormulas.GLOBAL_COOLDOWN_TICKS;
        feedback(player, Component.translatable("message.oldstories.skill.interrupted"));
        player.level().playSound(null, player.blockPosition(), SoundEvents.GLASS_BREAK, SoundSource.PLAYERS, 0.6F, 1.5F);
        sync(player);
    }

    /** Conjura andando na velocidade normal ("free_walk" na fase "cast"). */
    private static boolean walksFree(Skill skill) {
        return skill.definition().timeline().map(spec -> spec.phases().cast().freeWalk()).orElse(false);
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
        if (!stats.stats().canDodge() || now < state.dodgeCooldownUntil || stats.getStamina() < cost) {
            return;
        }
        state.dodgeChain = now - state.lastDodge <= dodge.fatigueWindowTicks() ? state.dodgeChain + 1 : 0;
        state.lastDodge = now;
        stats.setStamina(stats.getStamina() - cost);
        state.dodgeCooldownUntil = now + dodge.cooldownTicks();
        state.dodgeInvulnerableUntil = now + dodge.invulnerableTicks();    // janela fixa: atributo nenhum mexe
        state.queued = null;

        if (state.isCasting()) {
            CastStyle.stopped(player, state.castingSkill);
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
        return dodge.costFor(stats.stats().get("dodge_cost_reduction")) * (1F + Math.max(0F, extra));
    }

    /**
     * Laboratório de combate (docs/LAB_COMBATE.md): zera conjuração, recargas, escudo e a fadiga da esquiva, para
     * todo roteiro começar com o personagem descansado.
     */
    public static void resetForLab(ServerPlayer player) {
        SkillState state = state(player);
        state.cancelRun();
        state.clearCast();
        state.queued = null;
        state.cooldownUntil.clear();
        state.repeatUntil.clear();
        state.recastReady.clear();
        state.lastCast = Long.MIN_VALUE / 2;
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
            state.shieldFx.end(player, state.shieldWorn, true);
        }
        state.shield = amount;
        state.shieldMax = amount;
        state.shieldUntil = player.serverLevel().getGameTime() + durationTicks;
        state.shieldFx = fx;
        state.shieldWorn = fx == null ? null : fx.begin(player);
        sync(player);
    }

    /** O escudo absorve o dano antes de chegar na vida. {@code from}: de onde veio, ou null. Retorna o dano que sobra. */
    public static float absorbWithShield(ServerPlayer player, float damage, @Nullable Vec3 from) {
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
            if (fx != null) {
                fx.onBreak(player);                     // o efeito da quebra traz o som
            } else {
                player.level().playSound(null, player.blockPosition(), SoundEvents.AMETHYST_CLUSTER_BREAK,
                        SoundSource.PLAYERS, 0.8F, 1.0F);
            }
        } else {
            if (state.shieldFx != null) {
                state.shieldFx.onHit(player, state.shieldWorn, from, state.shield / Math.max(1.0E-3F, state.shieldMax));
            }
            sync(player);
        }
        return damage - absorbed;
    }

    /** @param broke o dano zerou o escudo (a casca some na hora); falso = expirou (a casca toca a saída) */
    private static void clearShield(ServerPlayer player, SkillState state, boolean broke) {
        if (state.shieldFx != null) {
            state.shieldFx.end(player, state.shieldWorn, broke);
            state.shieldFx = null;
            state.shieldWorn = null;
        }
        state.shield = 0;
        state.shieldMax = 0;
        state.shieldUntil = 0;
        sync(player);
    }

    // --- Sincronização ---

    public static void sync(ServerPlayer player) {
        PlayerStats stats = PlayerStatsManager.get(player);
        PacketDistributor.sendToPlayer(player, SyncSkillStatePayload.from(stats, state(player),
                player.serverLevel().getGameTime()));
    }

    private static void feedback(ServerPlayer player, Component message) {
        player.displayClientMessage(message.copy().withStyle(ChatFormatting.RED), true);
    }
}
