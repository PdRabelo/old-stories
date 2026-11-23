package com.oldstories.skill;

import java.util.function.Supplier;

import com.oldstories.player.PlayerStats;
import com.oldstories.player.RpgAttribute;
import com.oldstories.player.StatFormulas;

import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.item.Item;

/**
 * Uma skill ativa. Os números (custo, recarga, cast) ficam aqui; o efeito fica em {@link #execute}.
 * A mesma definição existe no cliente e no servidor: o cliente usa para mostrar ícone, nome e custo.
 */
public abstract class Skill {
    private final String id;
    private final float manaCost;
    private final int cooldownTicks;
    private final int baseCastTicks;
    private final Supplier<Item> icon;

    protected Skill(String id, float manaCost, int cooldownTicks, int baseCastTicks, Supplier<Item> icon) {
        this.id = id;
        this.manaCost = manaCost;
        this.cooldownTicks = cooldownTicks;
        this.baseCastTicks = baseCastTicks;
        this.icon = icon;
    }

    public String id() {
        return id;
    }

    public String translationKey() {
        return "skill.oldstories." + id;
    }

    public float manaCost() {
        return manaCost;
    }

    public int cooldownTicks() {
        return cooldownTicks;
    }

    /** Ícone provisório: um item vanilla, até termos arte própria. */
    public Item icon() {
        return icon.get();
    }

    /** Tempo de conjuração já com o bônus de AGI. Zero = instantânea. */
    public int castTicks(PlayerStats stats) {
        return StatFormulas.castTicks(baseCastTicks, stats.getAttribute(RpgAttribute.AGILITY));
    }

    /** Chamado no servidor quando a skill sai (depois do cast, se houver). Mana e recarga já foram tratadas. */
    public abstract void execute(ServerPlayer player, PlayerStats stats);

    /** Chamado no servidor quando a conjuração começa (para som e efeitos). */
    public void onCastStart(ServerPlayer player) {}
}
