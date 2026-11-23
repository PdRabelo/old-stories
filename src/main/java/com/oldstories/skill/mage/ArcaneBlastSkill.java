package com.oldstories.skill.mage;

import com.oldstories.entity.ArcaneProjectile;
import com.oldstories.player.PlayerStats;
import com.oldstories.player.RpgAttribute;
import com.oldstories.player.StatFormulas;
import com.oldstories.skill.Skill;

import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.item.Items;

/** Explosão Arcana: projétil lento que explode em área. Tem tempo de cast e pode ser interrompida. */
public class ArcaneBlastSkill extends Skill {
    private static final float BASE_DAMAGE = 14F;
    private static final float DAMAGE_PER_INT = 2.5F;
    private static final float RADIUS = 3.0F;
    private static final float SPEED = 1.3F;

    public ArcaneBlastSkill() {
        super("arcane_blast", 20F, 120, 30, () -> Items.FIRE_CHARGE);
    }

    @Override
    public void onCastStart(ServerPlayer player) {
        player.level().playSound(null, player.blockPosition(), SoundEvents.EVOKER_PREPARE_ATTACK,
                SoundSource.PLAYERS, 0.8F, 1.2F);
    }

    @Override
    public void execute(ServerPlayer player, PlayerStats stats) {
        float damage = StatFormulas.magicDamage(BASE_DAMAGE, DAMAGE_PER_INT, stats.getAttribute(RpgAttribute.INTELLIGENCE));
        ArcaneProjectile.shoot(player, damage, RADIUS, SPEED, ArcaneProjectile.Style.BLAST);
        player.level().playSound(null, player.blockPosition(), SoundEvents.BLAZE_SHOOT,
                SoundSource.PLAYERS, 0.8F, 0.8F);
    }
}
