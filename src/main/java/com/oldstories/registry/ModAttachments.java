package com.oldstories.registry;

import java.util.List;
import java.util.function.Supplier;

import com.oldstories.OldStories;
import com.oldstories.effect.StatusVisuals;
import com.oldstories.harvest.HarvestSession;
import com.oldstories.player.PlayerFlags;
import com.oldstories.player.PlayerStats;
import com.oldstories.profession.PlayerProfessions;
import com.oldstories.quest.QuestLog;
import com.oldstories.skill.SkillState;
import com.oldstories.smithing.SmithKnowledge;
import com.oldstories.story.PlayerFactions;

import net.minecraft.world.item.ItemStack;
import net.neoforged.neoforge.attachment.AttachmentType;
import net.neoforged.neoforge.registries.DeferredRegister;
import net.neoforged.neoforge.registries.NeoForgeRegistries;

/** Dados extras que o mod guarda em entidades. */
public final class ModAttachments {
    private ModAttachments() {}

    public static final DeferredRegister<AttachmentType<?>> ATTACHMENT_TYPES =
            DeferredRegister.create(NeoForgeRegistries.Keys.ATTACHMENT_TYPES, OldStories.MODID);

    /** Nível, XP, atributos, mana e stamina. Mantido após a morte. */
    public static final Supplier<AttachmentType<PlayerStats>> PLAYER_STATS = ATTACHMENT_TYPES.register(
            "player_stats",
            () -> AttachmentType.builder(PlayerStats::new)
                    .serialize(PlayerStats.CODEC)
                    .copyOnDeath()
                    .build());

    /** Marcadores de progresso (diálogos, quests). Mantidos após a morte. */
    public static final Supplier<AttachmentType<PlayerFlags>> PLAYER_FLAGS = ATTACHMENT_TYPES.register(
            "player_flags",
            () -> AttachmentType.builder(PlayerFlags::new)
                    .serialize(PlayerFlags.CODEC)
                    .copyOnDeath()
                    .build());

    /** Reputação com cada facção (HISTORIA_MODELO.md seção 8). Mantida após a morte. */
    public static final Supplier<AttachmentType<PlayerFactions>> PLAYER_FACTIONS = ATTACHMENT_TYPES.register(
            "player_factions",
            () -> AttachmentType.builder(PlayerFactions::new)
                    .serialize(PlayerFactions.CODEC)
                    .copyOnDeath()
                    .build());

    /** Profissões (slot de coleta, slot de ofício, nível e XP de cada uma). Mantidas após a morte. */
    public static final Supplier<AttachmentType<PlayerProfessions>> PLAYER_PROFESSIONS = ATTACHMENT_TYPES.register(
            "player_professions",
            () -> AttachmentType.builder(PlayerProfessions::new)
                    .serialize(PlayerProfessions.CODEC)
                    .copyOnDeath()
                    .build());

    /** Receitas e ligas da ferraria aprendidas nos esboços (O8-4). Mantidas após a morte. */
    public static final Supplier<AttachmentType<SmithKnowledge>> SMITH_KNOWLEDGE = ATTACHMENT_TYPES.register(
            "smith_knowledge",
            () -> AttachmentType.builder(SmithKnowledge::new)
                    .serialize(SmithKnowledge.CODEC)
                    .copyOnDeath()
                    .build());

    /** Quests ativas (com progresso) e concluídas. Mantido após a morte. */
    public static final Supplier<AttachmentType<QuestLog>> QUEST_LOG = ATTACHMENT_TYPES.register(
            "quest_log",
            () -> AttachmentType.builder(QuestLog::new)
                    .serialize(QuestLog.CODEC)
                    .copyOnDeath()
                    .build());

    /** Recargas, conjuração e escudo. Não é salvo: zera ao morrer ou relogar. */
    public static final Supplier<AttachmentType<SkillState>> SKILL_STATE = ATTACHMENT_TYPES.register(
            "skill_state",
            () -> AttachmentType.builder(SkillState::new).build());

    /** O que não coube na mochila ao arrumar os lugares ({@code player.Places}): volta quando abrir espaço. Mantido após a morte. */
    public static final Supplier<AttachmentType<List<ItemStack>>> SPILL = ATTACHMENT_TYPES.register(
            "spill",
            () -> AttachmentType.<List<ItemStack>>builder(() -> List.of())
                    .serialize(ItemStack.CODEC.listOf(), list -> !list.isEmpty())
                    .copyOnDeath()
                    .build());

    /** Coleta em andamento num ponto de coleta (canalização). Não é salvo: sessão volátil. */
    public static final Supplier<AttachmentType<HarvestSession>> HARVEST_SESSION = ATTACHMENT_TYPES.register(
            "harvest_session",
            () -> AttachmentType.builder(HarvestSession::new).build());

    /**
     * Status com visual (molhado, enlameado) de qualquer entidade viva, sincronizado para todos os clientes que a
     * veem (o NeoForge manda junto com a entidade e a cada mudança). Não é salvo: é refeito dos efeitos ativos ao
     * entrar no mundo ({@code StatusVisualEvents}).
     */
    public static final Supplier<AttachmentType<StatusVisuals>> STATUS_VISUALS = ATTACHMENT_TYPES.register(
            "status_visuals",
            () -> AttachmentType.builder(() -> StatusVisuals.EMPTY)
                    .sync(StatusVisuals.STREAM_CODEC)
                    .build());
}
