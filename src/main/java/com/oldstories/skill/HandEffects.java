package com.oldstories.skill;

import java.util.List;

import com.oldstories.player.ClassDefinition;
import com.oldstories.player.PlayerStatsManager;

import net.minecraft.core.particles.BlockParticleOption;
import net.minecraft.core.particles.ParticleOptions;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.phys.Vec3;

/**
 * Em combate, as mãos de classes elementais mostram o elemento (partículas visíveis para todos).
 * Primeiro elemento da lista "hand_elements" na mão direita, segundo na esquerda.
 */
public final class HandEffects {
    private HandEffects() {}

    private static final int INTERVAL_TICKS = 3;
    private static final ParticleOptions EARTH =
            new BlockParticleOption(ParticleTypes.FALLING_DUST, Blocks.COARSE_DIRT.defaultBlockState());

    public static void tick(ServerPlayer player, SkillState state) {
        if (!state.isCombatMode() || !PlayerStatsManager.inCombat(player) || player.tickCount % INTERVAL_TICKS != 0 || player.isInvisible()) {
            return;
        }
        ClassDefinition playerClass = PlayerStatsManager.get(player).getClassDefinition();
        if (playerClass == null || playerClass.handElements().isEmpty()) {
            return;
        }
        List<Element> elements = playerClass.handElements();
        spawn(player, elements.get(0), 1);
        if (elements.size() > 1) {
            spawn(player, elements.get(1), -1);
        }
    }

    /** {@code side}: 1 = mão direita, -1 = esquerda. */
    private static void spawn(ServerPlayer player, Element element, int side) {
        double yaw = Math.toRadians(player.yBodyRot);
        Vec3 forward = new Vec3(-Math.sin(yaw), 0, Math.cos(yaw));
        Vec3 right = new Vec3(-Math.cos(yaw), 0, -Math.sin(yaw));
        Vec3 hand = player.position().add(0, 0.85, 0).add(forward.scale(0.25)).add(right.scale(0.38 * side));
        ParticleOptions particle = switch (element) {
            case WATER -> ParticleTypes.DRIPPING_WATER;
            case EARTH -> EARTH;
            default -> ParticleTypes.WITCH;
        };
        player.serverLevel().sendParticles(particle, hand.x, hand.y, hand.z, 1, 0.05, 0.05, 0.05, 0);
    }
}
