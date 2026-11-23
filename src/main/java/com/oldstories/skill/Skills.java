package com.oldstories.skill;

import java.util.LinkedHashMap;
import java.util.Map;

import com.oldstories.skill.mage.ArcaneBarrierSkill;
import com.oldstories.skill.mage.ArcaneBlastSkill;
import com.oldstories.skill.mage.ArcaneBoltSkill;

/** Todas as skills do jogo, por id. */
public final class Skills {
    private Skills() {}

    private static final Map<String, Skill> BY_ID = new LinkedHashMap<>();

    public static final Skill ARCANE_BOLT = register(new ArcaneBoltSkill());
    public static final Skill ARCANE_BLAST = register(new ArcaneBlastSkill());
    public static final Skill ARCANE_BARRIER = register(new ArcaneBarrierSkill());

    private static Skill register(Skill skill) {
        BY_ID.put(skill.id(), skill);
        return skill;
    }

    /** A skill com esse id, ou null. */
    public static Skill get(String id) {
        return id == null ? null : BY_ID.get(id);
    }
}
