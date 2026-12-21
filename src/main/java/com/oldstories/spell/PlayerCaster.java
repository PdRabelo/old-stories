package com.oldstories.spell;

import java.util.Locale;

import com.oldstories.player.PlayerStats;
import com.oldstories.player.PlayerStatsManager;
import com.oldstories.player.RpgAttribute;

import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.LivingEntity;

/** O jogador como conjurador: atributos, mana e stamina do {@link PlayerStats}. */
public record PlayerCaster(ServerPlayer player) implements Caster {

    @Override
    public LivingEntity entity() {
        return player;
    }

    private PlayerStats stats() {
        return PlayerStatsManager.get(player);
    }

    @Override
    public float stat(String name) {
        PlayerStats stats = stats();
        RpgAttribute attribute = switch (name.toLowerCase(Locale.ROOT)) {
            case "int", "intelligence" -> RpgAttribute.INTELLIGENCE;
            case "str", "strength" -> RpgAttribute.STRENGTH;
            case "agi", "agility" -> RpgAttribute.AGILITY;
            case "vit", "vitality" -> RpgAttribute.VITALITY;
            case "dex", "dexterity" -> RpgAttribute.DEXTERITY;
            case "luk", "luck" -> RpgAttribute.LUCK;
            default -> null;
        };
        if (attribute != null) {
            return stats.getAttribute(attribute);
        }
        if ("level".equalsIgnoreCase(name)) {
            return stats.getLevel();
        }
        // Qualquer número do personagem pelo nome (magic_power, max_mana...); desconhecido vale 0.
        return stats.stats().get(name.toLowerCase(Locale.ROOT));
    }

    @Override
    public boolean canPay(SkillCost cost) {
        PlayerStats stats = stats();
        return stats.getMana() >= cost.mana() && stats.getStamina() >= cost.stamina();
    }

    @Override
    public boolean spend(SkillCost cost) {
        if (!canPay(cost)) {
            return false;
        }
        PlayerStats stats = stats();
        if (cost.mana() > 0) {
            stats.setMana(stats.getMana() - cost.mana());
        }
        if (cost.stamina() > 0) {
            stats.setStamina(stats.getStamina() - cost.stamina());
        }
        return true;
    }

    @Override
    public Allegiance allegiance() {
        return Allegiance.PLAYER;
    }

    @Override
    public boolean terrainAffinity() {
        var playerClass = stats().getClassDefinition();
        return playerClass != null && playerClass.terrainAffinity();
    }
}
