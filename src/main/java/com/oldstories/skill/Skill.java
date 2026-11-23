package com.oldstories.skill;

import com.oldstories.player.PlayerStats;
import com.oldstories.player.RpgAttribute;
import com.oldstories.player.StatFormulas;

import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerPlayer;

/** Uma skill carregada: o id (nome do arquivo) e a definição do JSON. */
public record Skill(ResourceLocation id, SkillDefinition definition) {

    public float manaCost() {
        return definition.mana();
    }

    public int cooldownTicks() {
        return definition.cooldownTicks();
    }

    /** Tempo de conjuração já com o bônus de AGI. Zero = instantânea. */
    public int castTicks(PlayerStats stats) {
        return StatFormulas.castTicks(definition.castTicks(), stats.getAttribute(RpgAttribute.AGILITY));
    }

    public void execute(ServerPlayer player, PlayerStats stats) {
        definition.effect().execute(player, stats);
    }

    public void onCastStart(ServerPlayer player) {
        definition.effect().onCastStart(player);
    }
}
