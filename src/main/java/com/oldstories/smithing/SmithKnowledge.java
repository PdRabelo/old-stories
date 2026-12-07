package com.oldstories.smithing;

import java.util.LinkedHashSet;
import java.util.List;
import java.util.Set;

import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;

import net.minecraft.resources.ResourceLocation;

/**
 * O que o jogador aprendeu na ferraria (docs/OFICIOS_FERRARIA.md seção 12): as receitas de arma e as ligas lidas nos
 * esboços. As que vêm com {@code "known": true} no JSON todo mundo sabe e não entram aqui. Salvo com o jogador e
 * mantido após a morte (anexo {@code oldstories:smith_knowledge}).
 */
public class SmithKnowledge {

    public static final Codec<SmithKnowledge> CODEC = RecordCodecBuilder.create(i -> i.group(
            ResourceLocation.CODEC.listOf().optionalFieldOf("recipes", List.of()).forGetter(k -> List.copyOf(k.recipes)),
            ResourceLocation.CODEC.listOf().optionalFieldOf("alloys", List.of()).forGetter(k -> List.copyOf(k.alloys))
    ).apply(i, SmithKnowledge::new));

    private final Set<ResourceLocation> recipes = new LinkedHashSet<>();
    private final Set<ResourceLocation> alloys = new LinkedHashSet<>();

    public SmithKnowledge() {
    }

    private SmithKnowledge(List<ResourceLocation> recipes, List<ResourceLocation> alloys) {
        this.recipes.addAll(recipes);
        this.alloys.addAll(alloys);
    }

    private Set<ResourceLocation> set(SmithSketch.Kind kind) {
        return kind == SmithSketch.Kind.ALLOY ? alloys : recipes;
    }

    public boolean has(SmithSketch.Kind kind, ResourceLocation id) {
        return set(kind).contains(id);
    }

    /** Aprende; false se já sabia. */
    public boolean learn(SmithSketch.Kind kind, ResourceLocation id) {
        return set(kind).add(id);
    }

    /** Esquece; false se não sabia. */
    public boolean forget(SmithSketch.Kind kind, ResourceLocation id) {
        return set(kind).remove(id);
    }

    public Set<ResourceLocation> recipes() {
        return Set.copyOf(recipes);
    }

    public Set<ResourceLocation> alloys() {
        return Set.copyOf(alloys);
    }
}
