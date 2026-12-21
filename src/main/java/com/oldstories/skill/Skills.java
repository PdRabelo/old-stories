package com.oldstories.skill;

import com.oldstories.data.DataDefinitions;

import net.minecraft.resources.ResourceLocation;

/** Todas as skills do jogo, lidas dos JSONs (recarregáveis com /reload). */
public final class Skills {
    private Skills() {}

    public static final DataDefinitions<SkillDefinition> SKILLS =
            new DataDefinitions<>("oldstories/skill", SkillDefinition.CODEC, "skill");

    /** A skill com esse id no rank 1, ou null (skills de teste, reações, laboratório com barra fixa). */
    public static Skill get(ResourceLocation id) {
        return get(id, 1);
    }

    /** A skill com esse id naquele rank (entre 1 e o máximo dela), ou null. */
    public static Skill get(ResourceLocation id, int rank) {
        SkillDefinition definition = SKILLS.get(id);
        if (definition == null) {
            return null;
        }
        int clamped = Math.max(1, Math.min(rank, definition.maxRank()));
        return new Skill(id, definition.atRank(clamped), clamped);
    }
}
