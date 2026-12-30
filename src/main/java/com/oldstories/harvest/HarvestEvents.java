package com.oldstories.harvest;

import com.oldstories.block.HarvestNodeBlock;
import com.oldstories.block.HarvestPartBlock;
import com.oldstories.player.Places;
import com.oldstories.registry.ModAttachments;

import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.BlockParticleOption;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.level.block.SoundType;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.neoforge.event.entity.living.LivingDamageEvent;
import net.neoforged.neoforge.event.tick.PlayerTickEvent;
import net.neoforged.neoforge.event.tick.ServerTickEvent;

/**
 * Canalização da coleta (FORJA_ITENS_V3 6.6). Coletar leva {@code channel_ticks}: o clique abre a sessão e o
 * tick do jogador a leva até o fim. Cancela se o jogador andar mais de 1 bloco, olhar para fora do ponto
 * (conferido a cada 5 ticks), trocar o item da mão (um golpe ou uma skill traz a arma de volta) ou levar dano. A cada 4 ticks, partícula
 * e som de batida; a cada 8, o braço balança (todos veem).
 *
 * <p>Barra de progresso na mira: depois do piloto (partícula e som bastam por enquanto).
 */
public final class HarvestEvents {
    private HarvestEvents() {}

    private static final double MAX_MOVE = 1.0;

    public static HarvestSession session(ServerPlayer player) {
        return player.getData(ModAttachments.HARVEST_SESSION);
    }

    /** Abre (ou reabre) a sessão. Um novo clique no mesmo ponto durante a coleta não reinicia. */
    public static void start(ServerPlayer player, BlockPos pos, HarvestNode node) {
        HarvestSession s = session(player);
        if (s.active() && pos.equals(s.pos)) {
            return;
        }
        s.pos = pos.immutable();
        s.block = node.block();
        s.start = player.position();
        s.slot = player.getInventory().selected;
        s.item = player.getMainHandItem().getItem();
        s.ticks = 0;
        s.total = node.channelTicks();
        player.swing(InteractionHand.MAIN_HAND, true);
    }

    private static void cancel(ServerPlayer player, HarvestSession s, String message) {
        s.clear();
        Places.putAway(player, s.slot);
        if (message != null) {
            player.displayClientMessage(Component.translatable(message), true);
        }
    }

    @SubscribeEvent
    public static void onPlayerTick(PlayerTickEvent.Post event) {
        if (!(event.getEntity() instanceof ServerPlayer player)) {
            return;
        }
        HarvestSession s = session(player);
        if (!s.active()) {
            return;
        }
        ServerLevel level = player.serverLevel();
        BlockState state = level.getBlockState(s.pos);
        if (!(state.getBlock() instanceof HarvestNodeBlock block)
                || !BuiltInRegistries.BLOCK.getKey(state.getBlock()).equals(s.block)) {
            cancel(player, s, "oldstories.harvest.depleted");      // alguém colheu antes (estado compartilhado)
            return;
        }
        HarvestNode node = HarvestNode.forBlock(block);
        if (node == null) {
            cancel(player, s, null);
            return;
        }
        if (state.getValue(HarvestNodeBlock.STAGE) < block.mature()) {
            cancel(player, s, null);
            return;
        }
        if (player.position().distanceTo(s.start) > MAX_MOVE
                || player.getInventory().selected != s.slot
                || player.getMainHandItem().getItem() != s.item) {
            cancel(player, s, "oldstories.harvest.interrupted");
            return;
        }
        s.ticks++;
        if (s.ticks % 5 == 0) {
            HitResult hit = player.pick(player.blockInteractionRange(), 1.0F, false);
            if (!(hit instanceof BlockHitResult bh) || hit.getType() != HitResult.Type.BLOCK
                    || !HarvestPartBlock.coreOf(level, bh.getBlockPos()).equals(s.pos)) {
                cancel(player, s, "oldstories.harvest.interrupted");
                return;
            }
        }
        if (s.ticks % 4 == 0) {
            Vec3 c = Vec3.atCenterOf(s.pos).add(0, -0.2, 0);
            if (block.multiblock()) {       // no centro de uma drusa grande as lascas ficariam escondidas
                HitResult look = player.pick(player.blockInteractionRange(), 1.0F, false);
                if (look.getType() == HitResult.Type.BLOCK) {
                    c = look.getLocation();
                }
            }
            level.sendParticles(new BlockParticleOption(ParticleTypes.BLOCK, state), c.x, c.y, c.z,
                    4, 0.2, 0.15, 0.2, 0.05);
            SoundType sound = state.getSoundType(level, s.pos, player);
            level.playSound(null, s.pos, sound.getHitSound(), SoundSource.BLOCKS,
                    sound.getVolume() * 0.5F, sound.getPitch() * 0.8F);
        }
        if (s.ticks % 8 == 0) {
            player.swing(InteractionHand.MAIN_HAND, true);
        }
        if (s.ticks >= s.total) {
            BlockPos pos = s.pos;
            s.clear();
            if (!block.harvest(level, pos, player, node)) {
                player.displayClientMessage(Component.translatable("oldstories.harvest.depleted"), true);
            }
            Places.putAway(player, s.slot);
        }
    }

    /** Renascimentos: uma vez por segundo, em cada dimensão. */
    @SubscribeEvent
    public static void onServerTick(ServerTickEvent.Post event) {
        for (ServerLevel level : event.getServer().getAllLevels()) {
            if (level.getGameTime() % 20 == 0) {
                HarvestWorld.get(level).tick(level);
            }
        }
    }

    @SubscribeEvent
    public static void onDamage(LivingDamageEvent.Post event) {
        if (event.getEntity() instanceof ServerPlayer player && event.getNewDamage() > 0) {
            HarvestSession s = session(player);
            if (s.active()) {
                cancel(player, s, "oldstories.harvest.interrupted");
            }
        }
    }
}
