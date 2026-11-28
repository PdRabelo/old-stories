package com.oldstories.spell;

import com.mojang.serialization.Codec;
import com.oldstories.entity.NpcEntity;
import com.oldstories.entity.RpgMob;

import net.minecraft.util.StringRepresentable;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.monster.Enemy;
import net.minecraft.world.entity.player.Player;

/**
 * A que lado uma entidade pertence, para a {@link AffectRule}. Hoje sai do tipo da entidade; quando mobs e NPCs
 * forem unificados (projeto separado), facção entra aqui sem mudar nenhuma skill.
 */
public enum Allegiance implements StringRepresentable {
    PLAYER("player"),
    NPC("npc"),
    MONSTER("monster"),
    /** Bichos do vanilla e o resto. */
    NEUTRAL("neutral");

    public static final Codec<Allegiance> CODEC = StringRepresentable.fromEnum(Allegiance::values);

    private final String name;

    Allegiance(String name) {
        this.name = name;
    }

    @Override
    public String getSerializedName() {
        return name;
    }

    public static Allegiance of(LivingEntity entity) {
        if (entity instanceof Player) {
            return PLAYER;
        }
        if (entity instanceof NpcEntity) {
            return NPC;
        }
        if (entity instanceof RpgMob || entity instanceof Enemy) {
            return MONSTER;
        }
        return NEUTRAL;
    }
}
