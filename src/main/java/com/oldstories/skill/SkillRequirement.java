package com.oldstories.skill;

import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;

import net.minecraft.resources.ResourceLocation;

/** Pré-requisito: ter a skill pelo menos naquele rank. {@code {"skill": "oldstories:arcane_bolt", "rank": 2}} */
public record SkillRequirement(ResourceLocation skill, int rank) {
    public static final Codec<SkillRequirement> CODEC = RecordCodecBuilder.create(instance -> instance.group(
            ResourceLocation.CODEC.fieldOf("skill").forGetter(SkillRequirement::skill),
            Codec.intRange(1, SkillRanks.MAX_RANK).optionalFieldOf("rank", 1).forGetter(SkillRequirement::rank)
    ).apply(instance, SkillRequirement::new));
}
