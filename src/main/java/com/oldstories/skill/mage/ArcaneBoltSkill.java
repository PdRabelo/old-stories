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

/** Projétil Arcano: ataque básico do Mago. Instantâneo, barato, sem recarga própria (só a global). */
public class ArcaneBoltSkill extends Skill {
    private static final float BASE_DAMAGE = 5F;
    private static final float DAMAGE_PER_INT = 1.0F;
    private static final float SPEED = 2.0F;

    public ArcaneBoltSkill() {
        super("arcane_bolt", 4F, 0, 0, () -> Items.AMETHYST_SHARD);
    }

    @Override
    public void execute(ServerPlayer player, PlayerStats stats) {
        float damage = StatFormulas.magicDamage(BASE_DAMAGE, DAMAGE_PER_INT, stats.getAttribute(RpgAttribute.INTELLIGENCE));
        ArcaneProjectile.shoot(player, damage, 0F, SPEED, ArcaneProjectile.Style.BOLT);
        player.level().playSound(null, player.blockPosition(), SoundEvents.AMETHYST_BLOCK_CHIME,
                SoundSource.PLAYERS, 1.0F, 1.4F);
    }
}
