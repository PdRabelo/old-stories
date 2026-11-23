package com.oldstories.skill;

import com.oldstories.player.PlayerStats;

import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;

/**
 * O que uma skill faz quando sai. Os tipos ficam em {@link SkillEffects};
 * custo, recarga e cast ficam na {@link SkillDefinition}.
 */
public interface SkillEffect {
    /** Id do tipo no JSON (ex.: "projectile"). */
    String type();

    /** Roda no servidor quando a skill sai. Mana e recargas já foram tratadas. */
    void execute(ServerPlayer player, PlayerStats stats);

    /** Roda no servidor quando a conjuração começa (som de preparo). */
    default void onCastStart(ServerPlayer player) {
        player.level().playSound(null, player.blockPosition(), SoundEvents.EVOKER_PREPARE_ATTACK,
                SoundSource.PLAYERS, 0.8F, 1.2F);
    }
}
