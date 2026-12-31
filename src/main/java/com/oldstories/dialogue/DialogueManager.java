package com.oldstories.dialogue;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.UUID;

import javax.annotation.Nullable;

import com.oldstories.OldStories;
import com.oldstories.data.DataDefinitions;
import com.oldstories.entity.NpcEntity;
import com.oldstories.network.CloseDialoguePayload;
import com.oldstories.network.OpenDialoguePayload;
import com.oldstories.npc.NpcDefinition;
import com.oldstories.quest.QuestManager;

import net.minecraft.ChatFormatting;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.player.Player;
import net.neoforged.neoforge.network.PacketDistributor;

/**
 * Conversas no servidor. Cada jogador tem no máximo uma conversa aberta (uma "sessão").
 *
 * Segurança: o cliente só manda "escolhi a opção N da lista que você me mostrou".
 * O servidor guarda qual lista mostrou, confere de novo as condições e a distância,
 * e só então aplica as ações. O cliente nunca diz para qual nó ir nem que ação rodar.
 */
public final class DialogueManager {
    private DialogueManager() {}

    public static final DataDefinitions<Dialogue> DIALOGUES =
            new DataDefinitions<>("oldstories/dialogue", Dialogue.CODEC, "diálogo");

    /** Distância máxima até o NPC para continuar conversando. */
    private static final double MAX_DISTANCE = 8.0;

    /** O que o jogador está vendo agora: qual NPC, qual nó e quais opções (índices no nó). */
    private record Session(int npcEntityId, ResourceLocation dialogueId, String nodeId, List<Integer> visibleOptions) {}

    private static final Map<UUID, Session> SESSIONS = new HashMap<>();

    // --- Abrir ---

    public static void open(ServerPlayer player, NpcEntity npc) {
        NpcDefinition definition = npc.getDefinition();
        if (definition == null || definition.dialogue().isEmpty()) {
            return;
        }
        ResourceLocation dialogueId = definition.dialogue().get();
        Dialogue dialogue = DIALOGUES.get(dialogueId);
        if (dialogue == null) {
            OldStories.LOGGER.warn("NPC {} aponta para o diálogo {}, que não existe", npc.getNpcId(), dialogueId);
            return;
        }
        // Conta objetivos de "falar com" antes de escolher o nó, para o diálogo já refletir o progresso.
        QuestManager.onTalk(player, npc.getNpcId());
        show(player, npc, dialogueId, dialogue, dialogue.entryNode(player));
    }

    private static void show(ServerPlayer player, NpcEntity npc, ResourceLocation dialogueId, Dialogue dialogue,
                             String nodeId) {
        Dialogue.Node node = dialogue.nodes().get(nodeId);
        if (node == null) {
            OldStories.LOGGER.warn("Diálogo {} não tem o nó {}", dialogueId, nodeId);
            close(player);
            return;
        }
        List<Integer> visible = new ArrayList<>();
        List<String> optionTexts = new ArrayList<>();
        for (int i = 0; i < node.options().size(); i++) {
            Dialogue.Option option = node.options().get(i);
            if (DialogueCondition.all(option.conditions(), player)) {
                visible.add(i);
                optionTexts.add(format(option.text(), player, npc));
            }
        }
        SESSIONS.put(player.getUUID(), new Session(npc.getId(), dialogueId, nodeId, List.copyOf(visible)));
        NpcDefinition definition = npc.getDefinition();
        PacketDistributor.sendToPlayer(player, new OpenDialoguePayload(npc.getId(), npc.getPlainName(),
                definition == null ? "" : definition.title().orElse(""), format(node.text(), player, npc), optionTexts,
                node.gesture(), node.shot(),
                definition == null ? NpcDefinition.CameraHint.NONE : definition.camera().orElse(NpcDefinition.CameraHint.NONE)));
    }

    /** Quem está falando com este NPC (o mais perto, se forem vários), ou null: ele olha para essa pessoa. */
    @Nullable
    public static Player talker(NpcEntity npc) {
        Player best = null;
        for (Map.Entry<UUID, Session> entry : SESSIONS.entrySet()) {
            if (entry.getValue().npcEntityId() != npc.getId()) {
                continue;
            }
            Player player = npc.level().getPlayerByUUID(entry.getKey());
            if (player != null && player.distanceToSqr(npc) <= MAX_DISTANCE * MAX_DISTANCE
                    && (best == null || player.distanceToSqr(npc) < best.distanceToSqr(npc))) {
                best = player;
            }
        }
        return best;
    }

    // --- Escolher ---

    /** {@code choice} é a posição na lista mostrada ao jogador; -1 = saiu da conversa. */
    public static void choose(ServerPlayer player, int npcEntityId, int choice) {
        Session session = SESSIONS.get(player.getUUID());
        if (session == null || session.npcEntityId() != npcEntityId) {
            return;
        }
        if (choice < 0) {
            SESSIONS.remove(player.getUUID());
            return;
        }
        if (!(player.level().getEntity(npcEntityId) instanceof NpcEntity npc) || !npc.isAlive()
                || player.distanceToSqr(npc) > MAX_DISTANCE * MAX_DISTANCE) {
            close(player);
            return;
        }
        Dialogue dialogue = DIALOGUES.get(session.dialogueId());
        Dialogue.Node node = dialogue == null ? null : dialogue.nodes().get(session.nodeId());
        if (node == null || choice >= session.visibleOptions().size()) {
            close(player);
            return;
        }
        int optionIndex = session.visibleOptions().get(choice);
        if (optionIndex >= node.options().size()) {
            close(player);
            return;
        }
        Dialogue.Option option = node.options().get(optionIndex);
        // As condições podem ter mudado desde que a lista foi mostrada: confere de novo.
        // E todas as ações precisam poder acontecer (ex.: a quest ainda está pronta para entregar);
        // senão nada é aplicado e o mesmo nó é mostrado de novo, já sem as opções que deixaram de valer.
        if (!DialogueCondition.all(option.conditions(), player)
                || !option.actions().stream().allMatch(action -> action.canApply(player))) {
            player.displayClientMessage(Component.translatable("message.oldstories.dialogue.unavailable")
                    .withStyle(ChatFormatting.RED), true);
            show(player, npc, session.dialogueId(), dialogue, session.nodeId());
            return;
        }
        for (DialogueAction action : option.actions()) {
            action.apply(player, npc);
        }
        if (option.next().isPresent()) {
            show(player, npc, session.dialogueId(), dialogue, option.next().get());
        } else {
            close(player);
        }
    }

    public static void close(ServerPlayer player) {
        if (SESSIONS.remove(player.getUUID()) != null) {
            PacketDistributor.sendToPlayer(player, CloseDialoguePayload.INSTANCE);
        }
    }

    public static void forget(ServerPlayer player) {
        SESSIONS.remove(player.getUUID());
    }

    public static void clear() {
        SESSIONS.clear();
    }

    private static String format(String text, ServerPlayer player, NpcEntity npc) {
        String out = text.replace("%player%", player.getGameProfile().getName())
                .replace("%npc%", npc.getPlainName());
        return com.oldstories.smithing.Rentals.placeholders(out, player, npc);   // %rent_price% etc. (O7)
    }
}
