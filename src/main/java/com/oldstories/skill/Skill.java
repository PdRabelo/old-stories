package com.oldstories.skill;

import com.oldstories.player.PlayerStats;
import com.oldstories.player.StatFormulas;

import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.entity.player.Player;

/**
 * Uma skill carregada: o id (nome do arquivo), a definição do JSON já no rank em que o jogador a tem, e esse rank
 * (docs/CLASSES_MAGO.md seção 5; skill sem "ranks" tem rank 1).
 */
public record Skill(ResourceLocation id, SkillDefinition definition, int rank) {

    public float manaCost() {
        return definition.mana();
    }

    public int cooldownTicks() {
        return definition.cooldownTicks();
    }

    /** Usos guardados (1 = sem cargas: a recarga de sempre). */
    public int charges() {
        return Math.max(1, definition.charges());
    }

    /** Skill no formato V2 (linha do tempo, {@code spell.SkillRun})? */
    public boolean isTimeline() {
        return definition.timeline().isPresent();
    }

    /** A mesma skill na forma da arma que o jogador tem na mão ({@code "forms"}). */
    public Skill forWeapon(Player player) {
        SkillDefinition form = definition.forWeapon(player);
        return form == definition ? this : new Skill(id, form, rank);
    }

    /** Passiva: só soma números no personagem, não vai para a barra. */
    public boolean isPassive() {
        return definition.isPassive();
    }

    /** Tempo de conjuração já com a velocidade de conjuração (DES, docs/EQUIPAMENTO.md 3.4). Zero = instantânea. */
    public int castTicks(PlayerStats stats) {
        if (definition.timeline().map(t -> t.phases().cast().fixedTime()).orElse(false)) {
            return definition.castTicks();                  // o tempo é do gesto do jogador, não da conjuração
        }
        return StatFormulas.castTicks(definition.castTicks(), stats.stats().get("cast_speed"));
    }
}
