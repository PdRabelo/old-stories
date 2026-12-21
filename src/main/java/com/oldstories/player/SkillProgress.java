package com.oldstories.player;

import java.util.ArrayList;
import java.util.Collections;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

import javax.annotation.Nullable;

import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;

import net.minecraft.resources.ResourceLocation;

/**
 * O que o jogador aprendeu na árvore de skills (docs/CLASSES_MAGO.md seções 2 e 9): o nível em que os pontos de skill
 * começaram (a troca de Aprendiz para a classe base), pontos dados por fora (quest, comando), o rank de cada skill e a
 * barra de combate montada por ele. Salvo dentro do {@link PlayerStats}.
 *
 * <p>Pontos livres = ganhos pelo nível + extras − soma dos ranks. Não há contador de gastos guardado: não tem como
 * desencontrar.
 */
public final class SkillProgress {
    public static final Codec<SkillProgress> CODEC = RecordCodecBuilder.create(instance -> instance.group(
            Codec.INT.optionalFieldOf("from_level", 0).forGetter(p -> p.fromLevel),
            Codec.INT.optionalFieldOf("bonus_points", 0).forGetter(p -> p.bonusPoints),
            Codec.unboundedMap(ResourceLocation.CODEC, Codec.INT).optionalFieldOf("ranks", Map.of())
                    .forGetter(p -> p.ranks),
            Codec.STRING.listOf().optionalFieldOf("bar", List.of()).forGetter(SkillProgress::barIds)
    ).apply(instance, SkillProgress::new));

    /** Nível em que começaram os pontos de skill; 0 = ainda não tem classe com árvore (Aprendiz). */
    private int fromLevel;
    private int bonusPoints;
    private final Map<ResourceLocation, Integer> ranks = new LinkedHashMap<>();
    /** Os 9 slots da barra de combate; null = vazio. */
    private final List<ResourceLocation> bar =
            new ArrayList<>(Collections.<ResourceLocation>nCopies(ClassDefinition.SKILL_BAR_SIZE, null));

    public SkillProgress() {
        this(0, 0, Map.of(), List.of());
    }

    private SkillProgress(int fromLevel, int bonusPoints, Map<ResourceLocation, Integer> ranks, List<String> bar) {
        this.fromLevel = Math.max(0, fromLevel);
        this.bonusPoints = Math.max(0, bonusPoints);
        ranks.forEach((id, rank) -> {
            if (rank > 0) {
                this.ranks.put(id, rank);
            }
        });
        for (int i = 0; i < Math.min(bar.size(), ClassDefinition.SKILL_BAR_SIZE); i++) {
            String id = bar.get(i);
            this.bar.set(i, id == null || id.isEmpty() ? null : ResourceLocation.tryParse(id));
        }
    }

    private List<String> barIds() {
        List<String> out = new ArrayList<>(bar.size());
        for (ResourceLocation id : bar) {
            out.add(id == null ? "" : id.toString());
        }
        return out;
    }

    // --- Pontos ---

    public int fromLevel() {
        return fromLevel;
    }

    public void setFromLevel(int level) {
        this.fromLevel = Math.max(0, level);
    }

    public int bonusPoints() {
        return bonusPoints;
    }

    public void setBonusPoints(int points) {
        this.bonusPoints = Math.max(0, points);
    }

    /** Pontos ganhos até esse nível: {@code perLevel} na troca de classe e a cada nível depois dela, mais os extras. */
    public int earned(int level, int perLevel) {
        int byLevel = fromLevel > 0 && level >= fromLevel ? perLevel * (level - fromLevel + 1) : 0;
        return byLevel + bonusPoints;
    }

    public int spent() {
        int sum = 0;
        for (int rank : ranks.values()) {
            sum += rank;
        }
        return sum;
    }

    public int free(int level, int perLevel) {
        return earned(level, perLevel) - spent();
    }

    // --- Ranks ---

    public int rank(@Nullable ResourceLocation skill) {
        return skill == null ? 0 : ranks.getOrDefault(skill, 0);
    }

    public void setRank(ResourceLocation skill, int rank) {
        if (rank <= 0) {
            ranks.remove(skill);
            for (int i = 0; i < bar.size(); i++) {
                if (skill.equals(bar.get(i))) {
                    bar.set(i, null);
                }
            }
        } else {
            ranks.put(skill, rank);
        }
    }

    /** As skills aprendidas e o rank de cada uma (só leitura). */
    public Map<ResourceLocation, Integer> ranks() {
        return Collections.unmodifiableMap(ranks);
    }

    /** Esquece tudo (reset de pontos); a barra esvazia junto. */
    public void clearRanks() {
        ranks.clear();
        Collections.fill(bar, null);
    }

    // --- Barra ---

    @Nullable
    public ResourceLocation barSlot(int slot) {
        return slot >= 0 && slot < bar.size() ? bar.get(slot) : null;
    }

    /** Põe a skill no slot (null esvazia). Se ela já estava em outro slot, sai de lá. */
    public void setBarSlot(int slot, @Nullable ResourceLocation skill) {
        if (slot < 0 || slot >= bar.size()) {
            return;
        }
        if (skill != null) {
            for (int i = 0; i < bar.size(); i++) {
                if (skill.equals(bar.get(i))) {
                    bar.set(i, null);
                }
            }
        }
        bar.set(slot, skill);
    }

    /** Põe no primeiro slot vazio, se ainda não está na barra. Retorna o slot, ou -1 (barra cheia ou já estava). */
    public int addToBar(ResourceLocation skill) {
        if (bar.contains(skill)) {
            return -1;
        }
        int empty = bar.indexOf(null);
        if (empty >= 0) {
            bar.set(empty, skill);
        }
        return empty;
    }
}
