package com.oldstories.player;

import java.util.HashMap;
import java.util.Map;

import com.oldstories.OldStories;
import com.oldstories.network.SyncStatsPayload;
import com.oldstories.registry.ModAttachments;
import com.oldstories.skill.SkillManager;
import com.oldstories.skill.SkillTrees;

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
 * Regras do personagem do lado do servidor: XP, nível, atributos, regeneração e sincronização.
 */
public final class PlayerStatsManager {
    private PlayerStatsManager() {}

    private static final ResourceLocation MAX_HEALTH_MODIFIER =
            ResourceLocation.fromNamespaceAndPath(OldStories.MODID, "max_health");
    /** Os números do personagem que o próprio jogo aplica (docs/EQUIPAMENTO.md 3.4). */
    private static final ResourceLocation ATTACK_SPEED_MODIFIER =
            ResourceLocation.fromNamespaceAndPath(OldStories.MODID, "attack_speed");
    private static final ResourceLocation KNOCKBACK_MODIFIER =
            ResourceLocation.fromNamespaceAndPath(OldStories.MODID, "knockback_resistance");
    private static final ResourceLocation REACH_MODIFIER =
            ResourceLocation.fromNamespaceAndPath(OldStories.MODID, "reach");
    /** A cada quantos ticks os valores que mudam sozinhos (mana, stamina) são enviados ao cliente. */
    private static final int SYNC_INTERVAL_TICKS = 4;

    public static PlayerStats get(Player player) {
        return player.getData(ModAttachments.PLAYER_STATS);
    }

    // --- Ciclo de vida ---

    public static void onLogin(ServerPlayer player) {
        PlayerStats stats = get(player);
        SkillTrees.onLogin(stats);
        refresh(player);
        // Conserto de save: um /kill antigo deixou vida e absorção NaN gravadas (tela torta, flicker e travada).
        if (Float.isNaN(player.getHealth())) {
            player.setHealth(player.getMaxHealth());
        }
        if (Float.isNaN(player.getAbsorptionAmount())) {
            player.setAbsorptionAmount(0F);
        }
        if (!stats.isInitialized()) {
            player.setHealth(player.getMaxHealth());
            stats.setMana(stats.getMaxMana());
            stats.setStamina(stats.getMaxStamina());
            stats.setInitialized(true);
        }
        sync(player);
    }

    public static void onRespawn(ServerPlayer player) {
        PlayerStats stats = get(player);
        refresh(player);
        player.setHealth(player.getMaxHealth());
        stats.setMana(stats.getMaxMana());
        stats.setStamina(stats.getMaxStamina());
        sync(player);
    }

    public static void tick(ServerPlayer player) {
        if (player.isDeadOrDying()) {
            return;
        }
        PlayerStats stats = get(player);
        long gameTime = player.serverLevel().getGameTime();

        // Em combate a vida não volta: vale a mesma conta da mana (levar dano, causar dano ou conjurar), e não só "5 s sem
        // apanhar", que curava quem batia de longe no meio da luta (docs/BALANCO_COMBATE.md 7)
        CombatRules.OutOfCombat calm = CombatRules.rules().outOfCombat();
        boolean outOfCombat = !inCombat(player);
        // Robustez: em combate a vida volta também, numa parte do ritmo (combat_health_regen)
        float healthRegen = outOfCombat ? 1F : stats.stats().get("combat_health_regen") / 100F;
        if (healthRegen > 0F && player.getHealth() < player.getMaxHealth()) {
            player.heal(player.getMaxHealth() * calm.healthRegenPercent() / 100F * healthRegen / 20F);
        }
        // Mana: "mana_regen" por segundo em combate; fora de combate, vezes o multiplicador (docs/CLASSES_MAGO.md 4).
        float manaRegen = stats.stats().get("mana_regen");
        if (outOfCombat) {
            manaRegen *= calm.manaRegenMultiplier();
        }
        // Fluxo de Mana: depois de mana_calm_ticks sem conjurar, mana_calm_bonus% a mais (em combate também)
        float calmBonus = stats.stats().get("mana_calm_bonus");
        if (calmBonus > 0F && com.oldstories.skill.SkillManager.state(player).sinceCast(gameTime)
                >= stats.stats().get("mana_calm_ticks")) {
            manaRegen *= 1F + calmBonus / 100F;
        }
        stats.setMana(stats.getMana() + manaRegen / 20F);
        // a stamina pausa depois de esquivar, bloquear ou usar skill, e com o escudo levantado (COMBATE_CORPO_A_CORPO 7.3)
        if (!com.oldstories.combat.melee.ShieldBlock.Stamina.paused(player)) {
            CharacterStats c = stats.stats();
            float regen = c.get("stamina_regen") * (1F + c.get("stamina_regen_percent") / 100F);
            stats.setStamina(stats.getStamina() + regen / 20F);
        }

        if (stats.isDirty() && player.tickCount % SYNC_INTERVAL_TICKS == 0) {
            sync(player);
        }
    }

    /** Levou dano, causou dano ou conjurou há pouco. */
    public static boolean inCombat(ServerPlayer player) {
        return player.serverLevel().getGameTime() - get(player).getLastCombatGameTime()
                < CombatRules.rules().outOfCombat().delayTicks();
    }

    public static void onHurt(ServerPlayer player) {
        get(player).setLastHurtGameTime(player.serverLevel().getGameTime());
    }

    /** Causou dano ou conjurou: está em combate (a mana regenera no ritmo de combate). */
    public static void markCombat(ServerPlayer player) {
        get(player).setLastCombatGameTime(player.serverLevel().getGameTime());
    }

    // --- Progressão ---

    public static void addXp(ServerPlayer player, int amount) {
        if (amount <= 0) {
            return;
        }
        PlayerStats stats = get(player);
        if (stats.getLevel() >= StatFormulas.MAX_LEVEL) {
            return;
        }
        int xp = stats.getXp() + amount;
        int levelsGained = 0;
        while (stats.getLevel() < StatFormulas.MAX_LEVEL && xp >= stats.getXpToNextLevel()) {
            xp -= stats.getXpToNextLevel();
            stats.setLevel(stats.getLevel() + 1);
            stats.setUnspentPoints(stats.getUnspentPoints() + StatFormulas.POINTS_PER_LEVEL);
            levelsGained++;
        }
        stats.setXp(stats.getLevel() >= StatFormulas.MAX_LEVEL ? 0 : xp);

        if (levelsGained > 0) {
            onLevelUp(player, stats);
        }
        sync(player);
    }

    // --- Moedas ---

    /** Soma (ou subtrai, se negativo) moedas. Nunca fica abaixo de zero. */
    public static void addCoins(ServerPlayer player, int amount) {
        if (amount == 0) {
            return;
        }
        PlayerStats stats = get(player);
        long total = (long) stats.getCoins() + amount;
        stats.setCoins((int) Math.max(0, Math.min(Integer.MAX_VALUE, total)));
        sync(player);
    }

    /** Tenta gastar; retorna false (sem gastar nada) se não houver moedas suficientes. */
    public static boolean spendCoins(ServerPlayer player, long amount) {
        PlayerStats stats = get(player);
        if (amount < 0 || stats.getCoins() < amount) {
            return false;
        }
        stats.setCoins((int) (stats.getCoins() - amount));
        sync(player);
        return true;
    }

    /**
     * Troca a classe (classe base ou evolução). Na primeira classe com árvore, os pontos de skill começam a contar.
     * Não confere os pré-requisitos da evolução: quem chama (quest, comando) confere com
     * {@link SkillTrees#evolutionBlocker}. Retorna false se a classe não existir.
     */
    public static boolean setClass(ServerPlayer player, ResourceLocation classId) {
        ClassDefinition definition = ClassDefinition.get(classId);
        if (definition == null) {
            OldStories.LOGGER.warn("Classe {} não existe", classId);
            return false;
        }
        PlayerStats stats = get(player);
        stats.setClassId(classId);
        SkillTrees.onClassChanged(stats, definition);
        refresh(player);
        SkillManager.sync(player);
        player.sendSystemMessage(Component.translatable("message.oldstories.class_changed", definition.name())
                .withStyle(ChatFormatting.LIGHT_PURPLE));
        player.serverLevel().sendParticles(ParticleTypes.TOTEM_OF_UNDYING, player.getX(), player.getY() + 1,
                player.getZ(), 60, 0.5, 0.8, 0.5, 0.4);
        player.level().playSound(null, player.blockPosition(), SoundEvents.TOTEM_USE, SoundSource.PLAYERS, 0.6F, 1.2F);
        return true;
    }

    public static void setLevel(ServerPlayer player, int level) {
        PlayerStats stats = get(player);
        int previous = stats.getLevel();
        stats.setLevel(level);
        stats.setXp(0);
        int gained = stats.getLevel() - previous;
        if (gained > 0) {
            stats.setUnspentPoints(stats.getUnspentPoints() + gained * StatFormulas.POINTS_PER_LEVEL);
        }
        refresh(player);
    }

    public static void reset(ServerPlayer player) {
        PlayerStats stats = get(player);
        stats.reset();
        refresh(player);
        player.setHealth(player.getMaxHealth());
        sync(player);
    }

    /** Chamado quando o cliente clica no "+" da tela de personagem. O servidor valida tudo. */
    public static void spendPoint(ServerPlayer player, RpgAttribute attribute) {
        if (attribute == null || !attribute.isActiveInPrototype()) {
            return;
        }
        PlayerStats stats = get(player);
        if (stats.getUnspentPoints() <= 0) {
            return;
        }
        stats.setUnspentPoints(stats.getUnspentPoints() - 1);
        stats.setAttribute(attribute, stats.getAttribute(attribute) + 1);
        refresh(player);
    }

    private static void onLevelUp(ServerPlayer player, PlayerStats stats) {
        refresh(player);
        player.setHealth(player.getMaxHealth());
        stats.setMana(stats.getMaxMana());
        stats.setStamina(stats.getMaxStamina());
        player.sendSystemMessage(Component.translatable("message.oldstories.level_up", stats.getLevel())
                .withStyle(ChatFormatting.GOLD));
        int freeSkillPoints = SkillTrees.freePoints(stats);
        if (stats.skills().fromLevel() > 0 && freeSkillPoints > 0) {
            player.sendSystemMessage(Component.translatable("message.oldstories.skill_points", freeSkillPoints)
                    .withStyle(ChatFormatting.AQUA));
        }
        player.level().playSound(null, player.blockPosition(), SoundEvents.PLAYER_LEVELUP,
                SoundSource.PLAYERS, 0.8F, 1.0F);
    }

    // --- Recalcular ---

    /**
     * Recalcula o personagem: o que o equipamento ativo soma, a vida máxima e os números que o jogo aplica sozinho
     * (velocidade de ataque, resistência a empurrão, alcance). Chamado ao logar, renascer, mudar atributo ou nível,
     * trocar de equipamento, danificar uma peça e a cada /reload.
     */
    public static void refresh(ServerPlayer player) {
        PlayerStats stats = get(player);
        Map<String, Float> passives = new HashMap<>(SkillTrees.passiveStats(stats));
        ClassDefinition definition = stats.getClassDefinition();
        if (definition != null) {
            definition.stats().forEach((k, v) -> passives.merge(k, v, Float::sum));
        }
        stats.setPassives(passives);
        stats.setEquipment(com.oldstories.equipment.Equipment.collect(player));
        applyMaxHealth(player, stats);
        CharacterStats c = stats.stats();
        setModifier(player, Attributes.ATTACK_SPEED, ATTACK_SPEED_MODIFIER, c.get("attack_speed") / 100.0,
                AttributeModifier.Operation.ADD_MULTIPLIED_BASE);
        setModifier(player, Attributes.KNOCKBACK_RESISTANCE, KNOCKBACK_MODIFIER,
                Math.min(1.0, c.get("knockback_resistance") / 100.0), AttributeModifier.Operation.ADD_VALUE);
        setModifier(player, Attributes.ENTITY_INTERACTION_RANGE, REACH_MODIFIER, c.get("reach"),
                AttributeModifier.Operation.ADD_VALUE);
        sync(player);
        SkillTrees.syncTree(player);     // nível, classe e ranks mudam os pontos livres e o que dá para subir
    }

    private static void setModifier(ServerPlayer player, net.minecraft.core.Holder<net.minecraft.world.entity.ai.attributes.Attribute> attribute,
            ResourceLocation id, double value, AttributeModifier.Operation operation) {
        AttributeInstance instance = player.getAttribute(attribute);
        if (instance == null) {
            return;
        }
        instance.removeModifier(id);
        if (value != 0) {
            instance.addPermanentModifier(new AttributeModifier(id, value, operation));
        }
    }

    // --- Vida ---

    /** A vida máxima do Minecraft é ajustada por um modificador que segue a fórmula de VIT e nível. */
    public static void applyMaxHealth(ServerPlayer player, PlayerStats stats) {
        AttributeInstance maxHealth = player.getAttribute(Attributes.MAX_HEALTH);
        if (maxHealth == null) {
            return;
        }
        double bonus = stats.getMaxHealth() - maxHealth.getBaseValue();
        maxHealth.removeModifier(MAX_HEALTH_MODIFIER);
        maxHealth.addPermanentModifier(new AttributeModifier(MAX_HEALTH_MODIFIER, bonus,
                AttributeModifier.Operation.ADD_VALUE));
        if (player.getHealth() > player.getMaxHealth()) {
            player.setHealth(player.getMaxHealth());
        }
        // Mana e stamina se ajustam ao novo máximo.
        stats.setMana(stats.getMana());
        stats.setStamina(stats.getStamina());
    }

    // --- Sincronização ---

    public static void sync(ServerPlayer player) {
        PlayerStats stats = get(player);
        PacketDistributor.sendToPlayer(player, SyncStatsPayload.from(stats));
        stats.clearDirty();
    }
}
