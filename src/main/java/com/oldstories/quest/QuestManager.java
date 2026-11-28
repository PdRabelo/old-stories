package com.oldstories.quest;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.Set;
import java.util.UUID;
import java.util.function.Predicate;

import com.oldstories.dialogue.DialogueAction;
import com.oldstories.dialogue.DialogueCondition;
import com.oldstories.story.Factions;
import com.oldstories.data.DataDefinitions;
import com.oldstories.network.SyncQuestLogPayload;
import com.oldstories.npc.NpcDefinition;
import com.oldstories.poster.PosterSummary;
import com.oldstories.player.MainInventory;
import com.oldstories.player.PlayerStatsManager;
import com.oldstories.registry.ModAttachments;

import net.minecraft.ChatFormatting;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.neoforged.neoforge.network.PacketDistributor;

/**
 * Quests no servidor: começar, contar progresso, entregar e mandar o registro para o cliente.
 *
 * Estados de uma quest para um jogador:
 *   não começada → ativa → pronta (todos os objetivos cumpridos) → concluída
 * "Pronta" não é guardada: é calculada (os objetivos de coletar dependem do inventário).
 */
public final class QuestManager {
    private QuestManager() {}

    public static final DataDefinitions<Quest> QUESTS = new DataDefinitions<>("oldstories/quest", Quest.CODEC, "quest");

    /** A cada quantos ticks os objetivos de coletar são reconferidos (o inventário muda sem evento). */
    private static final int INVENTORY_CHECK_TICKS = 20;
    /** Quantas quests concluídas vão para o diário (as mais recentes). */
    private static final int MAX_COMPLETED_SHOWN = 64;
    /** Contratos da Guilda ativos ao mesmo tempo, por jogador (HISTORIA_MODELO.md seção 13.3). */
    public static final int MAX_ACTIVE_CONTRACTS = 3;

    /** Por que um contrato não pôde ser aceito. */
    public enum ContractRefusal { NOT_CONTRACT, ALREADY_ACTIVE, LIMIT, REQUIREMENTS }

    public enum State { NOT_STARTED, ACTIVE, READY, COMPLETED }

    /** Por jogador: última "foto" dos objetivos de coletar e quais quests já avisaram que estão prontas. */
    private static final Map<UUID, List<Integer>> LAST_INVENTORY_PROGRESS = new HashMap<>();
    private static final Map<UUID, Set<ResourceLocation>> ANNOUNCED_READY = new HashMap<>();

    public static QuestLog log(ServerPlayer player) {
        return player.getData(ModAttachments.QUEST_LOG);
    }

    // --- Consultas ---

    public static State state(ServerPlayer player, ResourceLocation questId) {
        QuestLog log = log(player);
        if (log.isCompleted(questId)) {
            return State.COMPLETED;
        }
        if (!log.isActive(questId)) {
            return State.NOT_STARTED;
        }
        Quest quest = QUESTS.get(questId);
        return quest != null && isReady(player, questId, quest) ? State.READY : State.ACTIVE;
    }

    /** Pode começar agora: não começou e cumpre nível e quests anteriores. */
    public static boolean isAvailable(ServerPlayer player, ResourceLocation questId) {
        Quest quest = QUESTS.get(questId);
        if (quest == null || quest.retired() || state(player, questId) != State.NOT_STARTED) {
            return false;
        }
        if (PlayerStatsManager.get(player).getLevel() < quest.requires().level()) {
            return false;
        }
        if (quest.requires().playerClass().isPresent()
                && !quest.requires().playerClass().get().equals(PlayerStatsManager.get(player).getClassId())) {
            return false;
        }
        QuestLog log = log(player);
        for (ResourceLocation required : quest.requires().quests()) {
            if (!log.isCompleted(required)) {
                return false;
            }
        }
        return DialogueCondition.all(quest.requires().conditions(), player);
    }

    public static int progress(ServerPlayer player, ResourceLocation questId, Quest quest, int objective) {
        QuestObjective goal = quest.objectives().get(objective);
        int fromInventory = goal.inventoryProgress(player);
        int value = fromInventory >= 0 ? fromInventory : log(player).progress(questId, objective);
        return Math.min(value, goal.required());
    }

    private static boolean isReady(ServerPlayer player, ResourceLocation questId, Quest quest) {
        for (int i = 0; i < quest.objectives().size(); i++) {
            if (progress(player, questId, quest, i) < quest.objectives().get(i).required()) {
                return false;
            }
        }
        return true;
    }

    // --- Começar e entregar ---

    /** Começa a quest, se estiver disponível (ou sempre, com {@code force}, para GMs). */
    public static boolean start(ServerPlayer player, ResourceLocation questId, boolean force) {
        Quest quest = QUESTS.get(questId);
        if (quest == null) {
            return false;
        }
        if (!force && (quest.isContract() || !isAvailable(player, questId))) {
            return false;                    // contrato só se pega no quadro (acceptContract)
        }
        // GM forçando: recomeça do zero, mesmo se já estava ativa ou concluída.
        log(player).forget(questId);
        log(player).start(questId, quest.objectives().size());
        player.sendSystemMessage(Component.translatable("message.oldstories.quest.started", quest.name())
                .withStyle(ChatFormatting.GOLD));
        player.level().playSound(null, player.blockPosition(), SoundEvents.BOOK_PAGE_TURN, SoundSource.PLAYERS, 1F, 1F);
        afterProgress(player, questId, quest);
        return true;
    }

    /** Entrega a quest pronta: tira os itens de coleta, dá as recompensas e marca como concluída. */
    public static boolean complete(ServerPlayer player, ResourceLocation questId, boolean force) {
        Quest quest = QUESTS.get(questId);
        if (quest == null || !log(player).isActive(questId)) {
            return false;
        }
        if (!force && !isReady(player, questId, quest)) {
            player.displayClientMessage(Component.translatable("message.oldstories.quest.not_ready", quest.name())
                    .withStyle(ChatFormatting.RED), true);
            return false;
        }
        if (!force) {
            quest.objectives().forEach(objective -> objective.onTurnIn(player));
        }
        if (quest.isContract()) {
            log(player).completeContract(questId);
        } else {
            log(player).complete(questId);
        }
        announcedReady(player).remove(questId);
        giveRewards(player, quest);
        player.sendSystemMessage(Component.translatable("message.oldstories.quest.completed", quest.name())
                .withStyle(ChatFormatting.GOLD));
        player.level().playSound(null, player.blockPosition(), SoundEvents.UI_TOAST_CHALLENGE_COMPLETE,
                SoundSource.PLAYERS, 0.6F, 1F);
        sync(player);
        return true;
    }

    private static void giveRewards(ServerPlayer player, Quest quest) {
        Quest.Rewards rewards = quest.rewards();
        List<String> parts = new ArrayList<>();
        if (rewards.xp() > 0) {
            PlayerStatsManager.addXp(player, rewards.xp());
            parts.add(rewards.xp() + " XP");
        }
        if (rewards.coins() > 0) {
            PlayerStatsManager.addCoins(player, rewards.coins());
            parts.add(Component.translatable("hud.oldstories.coins", rewards.coins()).getString());
        }
        for (Quest.ItemReward reward : rewards.items()) {
            MainInventory.give(player, reward.item(), reward.count());
            parts.add((reward.item().getCount() * reward.count()) + "x " + reward.item().getHoverName().getString());
        }
        for (String flag : rewards.flags()) {
            player.getData(ModAttachments.PLAYER_FLAGS).set(flag);
        }
        rewards.playerClass().ifPresent(classId -> PlayerStatsManager.setClass(player, classId));
        rewards.factions().forEach((faction, amount) -> Factions.add(player, faction, amount));
        for (DialogueAction action : rewards.actions()) {
            if (action.canApply(player)) {
                action.apply(player, null);
            }
        }
        if (!parts.isEmpty()) {
            player.sendSystemMessage(Component.translatable("message.oldstories.quest.rewards", String.join(", ", parts))
                    .withStyle(ChatFormatting.YELLOW));
        }
    }

    /** Aceita a quest pelo cartaz da parede (fora do diálogo): começa e roda as ações de "on_accept". */
    public static boolean acceptFromPoster(ServerPlayer player, ResourceLocation questId) {
        Quest quest = QUESTS.get(questId);
        if (quest == null || quest.isContract() || !start(player, questId, false)) {
            return false;
        }
        for (DialogueAction action : quest.onAccept()) {
            if (action.canApply(player)) {
                action.apply(player, null);
            }
        }
        return true;
    }

    // --- Contratos da Guilda ---

    public static int activeContracts(ServerPlayer player) {
        int count = 0;
        for (ResourceLocation questId : log(player).activeQuests()) {
            Quest quest = QUESTS.get(questId);
            if (quest != null && quest.isContract()) {
                count++;
            }
        }
        return count;
    }

    /** O que impede o jogador de pegar o contrato agora, ou null se pode. Não olha o quadro (isso é do quadro). */
    public static ContractRefusal contractRefusal(ServerPlayer player, ResourceLocation questId) {
        Quest quest = QUESTS.get(questId);
        if (quest == null || !quest.isContract() || quest.retired()) {
            return ContractRefusal.NOT_CONTRACT;
        }
        if (log(player).isActive(questId)) {
            return ContractRefusal.ALREADY_ACTIVE;
        }
        if (activeContracts(player) >= MAX_ACTIVE_CONTRACTS) {
            return ContractRefusal.LIMIT;
        }
        return isAvailable(player, questId) ? null : ContractRefusal.REQUIREMENTS;
    }

    /** Começa o contrato (quem chama já tirou o cartaz do quadro). */
    public static boolean startContract(ServerPlayer player, ResourceLocation questId) {
        Quest quest = QUESTS.get(questId);
        if (quest == null || contractRefusal(player, questId) != null) {
            return false;
        }
        log(player).start(questId, quest.objectives().size());
        player.sendSystemMessage(Component.translatable("message.oldstories.contract.taken", quest.name())
                .withStyle(ChatFormatting.GOLD));
        player.level().playSound(null, player.blockPosition(), SoundEvents.BOOK_PAGE_TURN, SoundSource.PLAYERS, 1F, 0.8F);
        afterProgress(player, questId, quest);
        return true;
    }

    /** Desiste do contrato: o progresso se perde e o cartaz não volta ao quadro naquela janela. */
    public static boolean abandonContract(ServerPlayer player, ResourceLocation questId) {
        Quest quest = QUESTS.get(questId);
        if (quest == null || !quest.isContract() || !log(player).isActive(questId)) {
            return false;
        }
        log(player).abandon(questId);
        announcedReady(player).remove(questId);
        player.sendSystemMessage(Component.translatable("message.oldstories.contract.abandoned", quest.name())
                .withStyle(ChatFormatting.GRAY));
        sync(player);
        return true;
    }

    /** Contratos prontos são entregues a quem recebe só de abrir a conversa (não há opção no diálogo). */
    private static void turnInContracts(ServerPlayer player, ResourceLocation npcId) {
        for (ResourceLocation questId : List.copyOf(log(player).activeQuests())) {
            Quest quest = QUESTS.get(questId);
            if (quest != null && quest.isContract() && quest.turnIn().filter(npcId::equals).isPresent()
                    && isReady(player, questId, quest)) {
                complete(player, questId, false);
            }
        }
    }

    /** Esquece a quest (ativa ou concluída). Para GMs. */
    public static void reset(ServerPlayer player, ResourceLocation questId) {
        log(player).forget(questId);
        announcedReady(player).remove(questId);
        sync(player);
    }

    // --- Progresso ---

    /** Um mob morreu e o crédito é deste jogador. */
    public static void onKill(ServerPlayer player, ResourceLocation mobId) {
        if (mobId == null) {
            return;
        }
        advance(player, objective -> objective.countsKill(mobId));
    }

    /** O jogador abriu uma conversa com este NPC. */
    public static void onTalk(ServerPlayer player, ResourceLocation npcId) {
        if (npcId == null) {
            return;
        }
        advance(player, objective -> objective.countsTalk(npcId));
        deliver(player, npcId);
        turnInContracts(player, npcId);
    }

    /** Objetivos de entregar a este NPC: se o jogador tem os itens, eles saem do inventário e o objetivo conta. */
    private static void deliver(ServerPlayer player, ResourceLocation npcId) {
        QuestLog log = log(player);
        for (ResourceLocation questId : List.copyOf(log.activeQuests())) {
            Quest quest = QUESTS.get(questId);
            if (quest == null) {
                continue;
            }
            boolean changed = false;
            for (int i = 0; i < quest.objectives().size(); i++) {
                QuestObjective objective = quest.objectives().get(i);
                if (objective.deliversTo(npcId) && log.progress(questId, i) < objective.required()
                        && objective.tryDeliver(player)) {
                    log.setProgress(questId, i, objective.required());
                    changed = true;
                    player.displayClientMessage(Component.translatable("message.oldstories.quest.progress",
                            objective.label(), objective.required(), objective.required())
                            .withStyle(ChatFormatting.YELLOW), true);
                }
            }
            if (changed) {
                afterProgress(player, questId, quest);
            }
        }
    }

    private static void advance(ServerPlayer player, Predicate<QuestObjective> matches) {
        QuestLog log = log(player);
        for (ResourceLocation questId : List.copyOf(log.activeQuests())) {
            Quest quest = QUESTS.get(questId);
            if (quest == null) {
                continue;
            }
            boolean changed = false;
            for (int i = 0; i < quest.objectives().size(); i++) {
                QuestObjective objective = quest.objectives().get(i);
                int current = log.progress(questId, i);
                if (current < objective.required() && matches.test(objective)) {
                    log.setProgress(questId, i, current + 1);
                    changed = true;
                    player.displayClientMessage(Component.translatable("message.oldstories.quest.progress",
                            objective.label(), current + 1, objective.required()).withStyle(ChatFormatting.YELLOW), true);
                }
            }
            if (changed) {
                afterProgress(player, questId, quest);
            }
        }
    }

    /** Depois de qualquer mudança: avisa se ficou pronta, completa sozinha se não precisa entregar e sincroniza. */
    private static void afterProgress(ServerPlayer player, ResourceLocation questId, Quest quest) {
        if (log(player).isActive(questId) && isReady(player, questId, quest)) {
            if (quest.turnIn().isEmpty()) {
                complete(player, questId, false);
                return;
            }
            if (announcedReady(player).add(questId)) {
                player.sendSystemMessage(Component.translatable("message.oldstories.quest.ready", quest.name(),
                        NpcDefinition.displayName(quest.turnIn().get())).withStyle(ChatFormatting.GREEN));
                player.level().playSound(null, player.blockPosition(), SoundEvents.PLAYER_LEVELUP,
                        SoundSource.PLAYERS, 0.4F, 1.6F);
            }
        } else {
            announcedReady(player).remove(questId);
        }
        sync(player);
    }

    private static Set<ResourceLocation> announcedReady(ServerPlayer player) {
        return ANNOUNCED_READY.computeIfAbsent(player.getUUID(), uuid -> new HashSet<>());
    }

    /** Reconfere os objetivos de coletar de vez em quando; se algo mudou, atualiza. */
    public static void tick(ServerPlayer player) {
        if (player.tickCount % INVENTORY_CHECK_TICKS != 0) {
            return;
        }
        QuestLog log = log(player);
        if (log.activeQuests().isEmpty()) {
            return;
        }
        advance(player, objective -> objective.countsPosition(player));
        List<Integer> snapshot = new ArrayList<>();
        for (ResourceLocation questId : log.activeQuests()) {
            Quest quest = QUESTS.get(questId);
            if (quest == null) {
                continue;
            }
            for (QuestObjective objective : quest.objectives()) {
                int value = objective.inventoryProgress(player);
                if (value >= 0) {
                    snapshot.add(value);
                }
            }
        }
        List<Integer> previous = LAST_INVENTORY_PROGRESS.put(player.getUUID(), snapshot);
        if (previous != null && !previous.equals(snapshot)) {
            for (ResourceLocation questId : List.copyOf(log.activeQuests())) {
                Quest quest = QUESTS.get(questId);
                if (quest != null) {
                    afterProgress(player, questId, quest);
                }
            }
        }
    }

    // --- Sincronização ---

    public static void sync(ServerPlayer player) {
        QuestLog log = log(player);
        List<SyncQuestLogPayload.Entry> active = new ArrayList<>();
        for (ResourceLocation questId : log.activeQuests()) {
            Quest quest = QUESTS.get(questId);
            if (quest == null) {
                continue;
            }
            List<SyncQuestLogPayload.Objective> objectives = new ArrayList<>();
            for (int i = 0; i < quest.objectives().size(); i++) {
                QuestObjective objective = quest.objectives().get(i);
                objectives.add(new SyncQuestLogPayload.Objective(objective.label(),
                        progress(player, questId, quest, i), objective.required()));
            }
            String turnIn = quest.turnIn().map(NpcDefinition::displayName).orElse("");
            Optional<PosterSummary> poster = quest.isContract()
                    ? Optional.of(PosterSummary.of(questId, quest)) : Optional.empty();
            active.add(new SyncQuestLogPayload.Entry(questId, quest.name(), quest.description(),
                    isReady(player, questId, quest), turnIn, objectives, poster));
        }
        List<String> completed = new ArrayList<>();
        for (ResourceLocation questId : log.completedQuests()) {
            Quest quest = QUESTS.get(questId);
            completed.add(quest != null ? quest.name() : questId.toString());
        }
        if (completed.size() > MAX_COMPLETED_SHOWN) {
            completed = completed.subList(completed.size() - MAX_COMPLETED_SHOWN, completed.size());
        }
        PacketDistributor.sendToPlayer(player, new SyncQuestLogPayload(active, List.copyOf(completed),
                Factions.journalLines(player)));
    }

    // --- Limpeza ---

    public static void forget(ServerPlayer player) {
        LAST_INVENTORY_PROGRESS.remove(player.getUUID());
        ANNOUNCED_READY.remove(player.getUUID());
    }

    public static void clear() {
        LAST_INVENTORY_PROGRESS.clear();
        ANNOUNCED_READY.clear();
    }
}
