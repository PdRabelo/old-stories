package com.oldstories.quest;

import java.util.ArrayList;
import java.util.Collections;
import java.util.LinkedHashMap;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;

import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;

import net.minecraft.resources.ResourceLocation;

/**
 * Registro de quests do jogador: as ativas (com o progresso de cada objetivo) e as concluídas.
 * Salvo com o jogador e mantido após a morte. Quem mexe aqui é o {@link QuestManager}.
 */
public class QuestLog {
    public static final Codec<QuestLog> CODEC = RecordCodecBuilder.create(instance -> instance.group(
            Codec.unboundedMap(ResourceLocation.CODEC, Codec.INT.listOf())
                    .optionalFieldOf("active", Map.of()).forGetter(log -> log.active),
            ResourceLocation.CODEC.listOf().optionalFieldOf("completed", List.of())
                    .forGetter(log -> List.copyOf(log.completed)),
            Codec.unboundedMap(ResourceLocation.CODEC, Codec.INT)
                    .optionalFieldOf("contracts", Map.of()).forGetter(log -> log.contracts)
    ).apply(instance, QuestLog::new));

    /** Quest ativa → progresso de cada objetivo (na ordem do JSON). Mantém a ordem em que foram aceitas. */
    private final Map<ResourceLocation, List<Integer>> active = new LinkedHashMap<>();
    private final Set<ResourceLocation> completed = new LinkedHashSet<>();
    /** Contrato da Guilda → quantas vezes foi entregue. Contrato nunca entra em {@link #completed}. */
    private final Map<ResourceLocation, Integer> contracts = new LinkedHashMap<>();

    public QuestLog() {
    }

    private QuestLog(Map<ResourceLocation, List<Integer>> active, List<ResourceLocation> completed,
                     Map<ResourceLocation, Integer> contracts) {
        active.forEach((id, progress) -> this.active.put(id, new ArrayList<>(progress)));
        this.completed.addAll(completed);
        this.contracts.putAll(contracts);
    }

    /** Quantas vezes o contrato foi entregue. */
    public int timesDone(ResourceLocation contract) {
        return contracts.getOrDefault(contract, 0);
    }

    public boolean isActive(ResourceLocation quest) {
        return active.containsKey(quest);
    }

    public boolean isCompleted(ResourceLocation quest) {
        return completed.contains(quest);
    }

    public Set<ResourceLocation> activeQuests() {
        return Collections.unmodifiableSet(active.keySet());
    }

    public Set<ResourceLocation> completedQuests() {
        return Collections.unmodifiableSet(completed);
    }

    /** Progresso guardado do objetivo (0 se não houver). */
    public int progress(ResourceLocation quest, int objective) {
        List<Integer> progress = active.get(quest);
        return progress != null && objective < progress.size() ? progress.get(objective) : 0;
    }

    void start(ResourceLocation quest, int objectives) {
        List<Integer> progress = new ArrayList<>(objectives);
        for (int i = 0; i < objectives; i++) {
            progress.add(0);
        }
        active.put(quest, progress);
    }

    void setProgress(ResourceLocation quest, int objective, int value) {
        List<Integer> progress = active.get(quest);
        if (progress == null) {
            return;
        }
        while (progress.size() <= objective) {
            progress.add(0);
        }
        progress.set(objective, value);
    }

    void complete(ResourceLocation quest) {
        active.remove(quest);
        completed.add(quest);
    }

    /** Contrato entregue: sai das ativas e conta mais uma vez; o quadro pode trazê-lo de novo. */
    void completeContract(ResourceLocation contract) {
        active.remove(contract);
        contracts.merge(contract, 1, Integer::sum);
    }

    /** Desiste de uma quest ativa (contrato): o progresso se perde. */
    void abandon(ResourceLocation quest) {
        active.remove(quest);
    }

    /** Esquece a quest (ativa ou concluída). Para comandos de GM. */
    void forget(ResourceLocation quest) {
        active.remove(quest);
        completed.remove(quest);
    }
}
