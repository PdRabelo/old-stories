package com.oldstories.client;

import com.oldstories.OldStories;
import com.oldstories.player.Places;
import com.oldstories.block.HarvestNodeBlock;

import net.minecraft.client.Minecraft;
import net.minecraft.client.multiplayer.ClientLevel;
import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.ParticleOptions;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.tags.TagKey;
import net.minecraft.util.RandomSource;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.Item;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.state.BlockState;
import net.neoforged.neoforge.client.event.ClientTickEvent;

/**
 * "Dá para interagir" (FORJA_ITENS_V3 6.8): com uma ferramenta de coleta na mão ou no cinto ({@code oldstories:harvest_tools}),
 * a cada 10 ticks o cliente procura pontos de coleta maduros ({@code oldstories:harvest_nodes}) num
 * raio de 8 blocos e solta a partícula de cintilância de alguns. Só no cliente; ninguém mais vê.
 *
 * <p>Varredura simples do cubo de 17³ blocos (sem cache por chunk): ~5 mil leituras a cada meio segundo.
 * Se pesar, o cache por chunk da especificação entra aqui.
 */
public final class HarvestSparkle {
    private HarvestSparkle() {}

    private static final TagKey<Item> TOOLS =
            TagKey.create(Registries.ITEM, ResourceLocation.fromNamespaceAndPath(OldStories.MODID, "harvest_tools"));
    private static final TagKey<Block> NODES =
            TagKey.create(Registries.BLOCK, ResourceLocation.fromNamespaceAndPath(OldStories.MODID, "harvest_nodes"));
    private static final int RADIUS = 8;
    private static final int PERIOD = 10;
    private static final float CHANCE = 0.35F;

    /** A ferramenta na mão; com o cinto, basta ela estar nele: vai à mão sozinha. */
    private static boolean hasTool(Player player) {
        if (player.getMainHandItem().is(TOOLS)) {
            return true;
        }
        for (int i = Places.TOOL; Places.managed(player) && i < Places.BAG; i++) {
            if (player.getInventory().getItem(i).is(TOOLS)) {
                return true;
            }
        }
        return false;
    }

    public static void onClientTick(ClientTickEvent.Post event) {
        Minecraft mc = Minecraft.getInstance();
        ClientLevel level = mc.level;
        Player player = mc.player;
        if (level == null || player == null || mc.isPaused() || level.getGameTime() % PERIOD != 0) {
            return;
        }
        if (!hasTool(player)) {
            return;
        }
        RandomSource random = level.random;
        BlockPos center = player.blockPosition();
        BlockPos.MutableBlockPos pos = new BlockPos.MutableBlockPos();
        for (int dx = -RADIUS; dx <= RADIUS; dx++) {
            for (int dy = -RADIUS; dy <= RADIUS; dy++) {
                for (int dz = -RADIUS; dz <= RADIUS; dz++) {
                    pos.set(center.getX() + dx, center.getY() + dy, center.getZ() + dz);
                    BlockState state = level.getBlockState(pos);
                    if (!state.is(NODES) || !(state.getBlock() instanceof HarvestNodeBlock node)
                            || state.getValue(HarvestNodeBlock.STAGE) < node.mature() || random.nextFloat() > CHANCE) {
                        continue;
                    }
                    ParticleOptions particle = node.sparkle();
                    if (particle == null) {
                        continue;
                    }
                    var box = node.fullBounds(pos, state);      // o desenho inteiro, inclusive o das partes
                    double x = box.minX + random.nextDouble() * (box.maxX - box.minX);
                    double y = box.minY + random.nextDouble() * (box.maxY - box.minY);
                    double z = box.minZ + random.nextDouble() * (box.maxZ - box.minZ);
                    level.addParticle(particle, x, y, z, 0.0, 0.01, 0.0);
                }
            }
        }
    }
}
