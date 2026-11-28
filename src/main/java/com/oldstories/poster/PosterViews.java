package com.oldstories.poster;

import java.util.ArrayList;
import java.util.List;
import java.util.Optional;

import org.jetbrains.annotations.Nullable;

import com.oldstories.contract.ContractBoards;
import com.oldstories.network.OpenPosterPayload;
import com.oldstories.network.SyncQuestLogPayload;
import com.oldstories.npc.NpcDefinition;
import com.oldstories.player.PlayerStatsManager;
import com.oldstories.quest.Quest;
import com.oldstories.quest.QuestManager;
import com.oldstories.quest.QuestObjective;

import net.minecraft.ChatFormatting;
import net.minecraft.core.BlockPos;
import net.minecraft.network.chat.Component;
import net.minecraft.network.chat.MutableComponent;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerPlayer;
import net.neoforged.neoforge.network.PacketDistributor;

/**
 * A tela do cartaz no servidor: monta o que o cliente mostra (o cartaz ampliado com o texto de verdade) e trata o
 * Aceitar e o Desistir. A mesma tela serve ao cartaz da parede e ao contrato do diário (HISTORIA_MODELO.md 13.5).
 */
public final class PosterViews {
    private PosterViews() {}

    /** Distância máxima (em blocos) do jogador ao cartaz para aceitar. */
    private static final double REACH = 6.0;

    /** Clique direito no cartaz da parede. */
    public static void open(ServerPlayer player, PosterBlockEntity poster) {
        ResourceLocation questId = poster.currentQuest();
        if (questId == null) {
            if (poster.board() != null) {
                player.displayClientMessage(Component.translatable(
                        ContractBoards.slot(player.server, poster.board(), poster.slot()).taken()
                                ? "message.oldstories.contract.slot_taken" : "message.oldstories.contract.slot_empty")
                        .withStyle(ChatFormatting.GRAY), true);
            }
            return;
        }
        Quest quest = QuestManager.QUESTS.get(questId);
        if (quest == null || quest.retired()) {
            return;
        }
        send(player, questId, quest, Optional.of(poster.getBlockPos()));
    }

    /** Clique num contrato do diário: o cartaz dele, com Desistir. */
    public static void openContract(ServerPlayer player, ResourceLocation questId) {
        Quest quest = QuestManager.QUESTS.get(questId);
        if (quest == null || !quest.isContract() || !QuestManager.log(player).isActive(questId)) {
            return;
        }
        send(player, questId, quest, Optional.empty());
    }

    /** Aceitar no cartaz da parede: arranca o contrato da vaga ou começa a quest fixa. Reabre a tela atualizada. */
    public static void accept(ServerPlayer player, BlockPos pos) {
        if (player.distanceToSqr(pos.getCenter()) > REACH * REACH
                || !(player.level().getBlockEntity(pos) instanceof PosterBlockEntity poster)) {
            return;
        }
        ResourceLocation questId = poster.currentQuest();
        if (questId == null) {
            open(player, poster);
            return;
        }
        if (poster.board() != null) {
            ContractBoards.TakeResult result = ContractBoards.take(player, poster.board(), poster.slot());
            if (result == ContractBoards.TakeResult.TAKEN) {
                player.displayClientMessage(Component.translatable("message.oldstories.contract.slot_taken")
                        .withStyle(ChatFormatting.RED), true);
            }
        } else {
            QuestManager.acceptFromPoster(player, questId);
        }
        Quest quest = QuestManager.QUESTS.get(questId);
        if (quest != null) {
            send(player, questId, quest, Optional.of(pos));
        }
    }

    public static void abandon(ServerPlayer player, ResourceLocation questId) {
        QuestManager.abandonContract(player, questId);
    }

    // --- montagem

    private static void send(ServerPlayer player, ResourceLocation questId, Quest quest, Optional<BlockPos> pos) {
        List<SyncQuestLogPayload.Objective> objectives = new ArrayList<>();
        boolean active = QuestManager.log(player).isActive(questId);
        for (int i = 0; i < quest.objectives().size(); i++) {
            QuestObjective objective = quest.objectives().get(i);
            int progress = active ? QuestManager.progress(player, questId, quest, i) : 0;
            objectives.add(new SyncQuestLogPayload.Objective(objective.label(), progress, objective.required()));
        }
        List<Component> notes = new ArrayList<>();
        OpenPosterPayload.Button button = OpenPosterPayload.Button.NONE;
        String stamp = "";
        QuestManager.State state = QuestManager.state(player, questId);
        if (quest.isContract()) {
            if (active) {
                stamp = state == QuestManager.State.READY ? "ready" : "accepted";
                button = pos.isEmpty() ? OpenPosterPayload.Button.ABANDON : OpenPosterPayload.Button.NONE;
                int times = QuestManager.log(player).timesDone(questId);
                if (times > 0) {
                    notes.add(Component.translatable("poster.oldstories.view.times_done", times)
                            .withStyle(ChatFormatting.DARK_GRAY));
                }
            } else {
                QuestManager.ContractRefusal refusal = QuestManager.contractRefusal(player, questId);
                if (refusal == null) {
                    button = OpenPosterPayload.Button.ACCEPT;
                } else {
                    notes.add(refusal(player, quest, refusal));
                }
            }
        } else {
            switch (state) {
                case NOT_STARTED -> {
                    if (QuestManager.isAvailable(player, questId)) {
                        button = OpenPosterPayload.Button.ACCEPT;
                    } else {
                        notes.add(requirement(player, quest));
                    }
                }
                case ACTIVE -> stamp = "accepted";
                case READY -> stamp = "ready";
                case COMPLETED -> stamp = "done";
            }
        }
        Component turnIn = quest.turnIn()
                .<Component>map(npc -> Component.translatable("poster.oldstories.view.turn_in",
                        NpcDefinition.displayName(npc)))
                .orElse(Component.empty());
        PacketDistributor.sendToPlayer(player, new OpenPosterPayload(PosterSummary.of(questId, quest), questId,
                quest.name(), quest.description(), objectives, reward(quest), turnIn, notes, button, stamp, pos));
    }

    private static Component reward(Quest quest) {
        Quest.Rewards rewards = quest.rewards();
        List<String> parts = new ArrayList<>();
        if (rewards.coins() > 0) {
            parts.add(Component.translatable("hud.oldstories.coins", rewards.coins()).getString());
        }
        if (rewards.xp() > 0) {
            parts.add(rewards.xp() + " XP");
        }
        for (Quest.ItemReward item : rewards.items()) {
            parts.add((item.item().getCount() * item.count()) + "x " + item.item().getHoverName().getString());
        }
        if (parts.isEmpty()) {
            return Component.empty();
        }
        return Component.translatable("poster.oldstories.view.reward", String.join(" · ", parts));
    }

    private static MutableComponent refusal(ServerPlayer player, Quest quest, QuestManager.ContractRefusal refusal) {
        return switch (refusal) {
            case LIMIT -> Component.translatable("poster.oldstories.view.limit", QuestManager.MAX_ACTIVE_CONTRACTS)
                    .withStyle(ChatFormatting.DARK_RED);
            case ALREADY_ACTIVE -> Component.translatable("poster.oldstories.view.already")
                    .withStyle(ChatFormatting.DARK_RED);
            case REQUIREMENTS -> requirement(player, quest);
            case NOT_CONTRACT -> Component.empty();
        };
    }

    private static MutableComponent requirement(ServerPlayer player, @Nullable Quest quest) {
        int level = quest == null ? 1 : quest.requires().level();
        if (PlayerStatsManager.get(player).getLevel() < level) {
            return Component.translatable("poster.oldstories.view.level", level).withStyle(ChatFormatting.DARK_RED);
        }
        return Component.translatable("poster.oldstories.view.locked").withStyle(ChatFormatting.DARK_RED);
    }
}
