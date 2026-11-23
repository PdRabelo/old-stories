package com.oldstories.skill;

import com.oldstories.data.DataDefinitions;

import net.minecraft.resources.ResourceLocation;

/** Todas as skills do jogo, lidas dos JSONs (recarregáveis com /reload). */
public final class Skills {
    private Skills() {}

    public static final DataDefinitions<SkillDefinition> SKILLS =
            new DataDefinitions<>("oldstories/skill", SkillDefinition.CODEC, "skill");

    /** A skill com esse id, ou null. */
    public static Skill get(ResourceLocation id) {
        SkillDefinition definition = SKILLS.get(id);
        return definition == null ? null : new Skill(id, definition);
    }
}
