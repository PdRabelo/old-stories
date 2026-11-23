package com.oldstories.skill.mage;

import com.oldstories.player.PlayerStats;
import com.oldstories.player.RpgAttribute;
import com.oldstories.skill.Skill;
import com.oldstories.skill.SkillManager;

import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.item.Items;

/**
 * Barreira Arcana: escudo que absorve dano por alguns segundos.
 * Como absorve o dano antes de ele chegar na vida, também protege a conjuração de ser interrompida.
 */
public class ArcaneBarrierSkill extends Skill {
    private static final float BASE_SHIELD = 20F;
    private static final float SHIELD_PER_INT = 4F;
    private static final int DURATION_TICKS = 160;

    public ArcaneBarrierSkill() {
        super("arcane_barrier", 25F, 300, 0, () -> Items.SHIELD);
    }

    @Override
    public void execute(ServerPlayer player, PlayerStats stats) {
        float shield = BASE_SHIELD + SHIELD_PER_INT * stats.getAttribute(RpgAttribute.INTELLIGENCE);
        SkillManager.applyShield(player, shield, DURATION_TICKS);
        player.level().playSound(null, player.blockPosition(), SoundEvents.ILLUSIONER_CAST_SPELL,
                SoundSource.PLAYERS, 0.8F, 1.3F);
    }
}
