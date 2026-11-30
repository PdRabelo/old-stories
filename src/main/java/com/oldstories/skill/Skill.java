package com.oldstories.skill;

import com.oldstories.player.PlayerStats;
import com.oldstories.player.StatFormulas;

import net.minecraft.resources.ResourceLocation;

/** Uma skill carregada: o id (nome do arquivo) e a definição do JSON. */
public record Skill(ResourceLocation id, SkillDefinition definition) {

    public float manaCost() {
        return definition.mana();
    }

    public int cooldownTicks() {
        return definition.cooldownTicks();
    }

    /** Skill no formato V2 (linha do tempo, {@code spell.SkillRun})? */
    public boolean isTimeline() {
        return definition.timeline().isPresent();
    }

    /** Tempo de conjuração já com a velocidade de conjuração (DES, docs/EQUIPAMENTO.md 3.4). Zero = instantânea. */
    public int castTicks(PlayerStats stats) {
        return StatFormulas.castTicks(definition.castTicks(), stats.stats().get("cast_speed"));
    }
}
