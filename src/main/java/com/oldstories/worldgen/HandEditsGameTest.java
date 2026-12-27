package com.oldstories.worldgen;

import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.List;
import java.util.UUID;

import com.oldstories.OldStories;
import com.oldstories.lab.corpo.BotPlayer;

import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.gametest.framework.GameTest;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.server.players.ServerOpListEntry;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.storage.LevelResource;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.Vec3;
import net.neoforged.neoforge.gametest.GameTestHolder;
import net.neoforged.neoforge.gametest.PrefixGameTestTemplate;

/** {@code ./gradlew runGameTestServer}: quem põe, tira e clica no criativo aparece no diário de edições. */
@GameTestHolder(OldStories.MODID)
@PrefixGameTestTemplate(false)
public final class HandEditsGameTest {
    private HandEditsGameTest() {}

    @GameTest(template = "vazio", timeoutTicks = 100)
    public static void diario(GameTestHelper helper) {
        ServerPlayer player = BotPlayer.join(helper.getLevel().getServer(), helper.getLevel(), "construtor",
                UUID.nameUUIDFromBytes("construtor".getBytes(StandardCharsets.UTF_8)));
        player.setGameMode(GameType.CREATIVE);
        // o op() deste servidor dá nível 0
        player.server.getPlayerList().getOps().add(new ServerOpListEntry(player.getGameProfile(), 4, false));
        BlockPos posto = helper.absolutePos(new BlockPos(1, 2, 1)), tirado = helper.absolutePos(new BlockPos(3, 1, 3));
        BlockPos chao = helper.absolutePos(new BlockPos(1, 1, 1));
        player.moveTo(Vec3.atCenterOf(posto.above()));
        helper.setBlock(new BlockPos(1, 1, 1), Blocks.STONE);
        helper.setBlock(new BlockPos(3, 1, 3), Blocks.STONE);

        player.gameMode.destroyBlock(tirado);
        ItemStack planks = new ItemStack(Items.OAK_PLANKS);
        player.setItemInHand(InteractionHand.MAIN_HAND, planks);
        player.gameMode.useItemOn(player, player.serverLevel(), planks, InteractionHand.MAIN_HAND,
                new BlockHitResult(Vec3.atCenterOf(chao), Direction.UP, chao, false));
        helper.assertBlockPresent(Blocks.OAK_PLANKS, new BlockPos(1, 2, 1));
        helper.assertBlockNotPresent(Blocks.STONE, new BlockPos(3, 1, 3));

        Path file = player.server.getWorldPath(LevelResource.ROOT).resolve("oldstories/manual/diario.txt");
        helper.runAfterDelay(30, () -> {
            try {
                List<String> lines = Files.exists(file) ? Files.readAllLines(file) : List.of();
                for (BlockPos p : List.of(posto, tirado)) {
                    helper.assertTrue(lines.contains("b " + p.getX() + " " + p.getY() + " " + p.getZ()),
                            "o diário não tem " + p.toShortString() + ": " + lines);
                }
                player.server.getPlayerList().remove(player);
                helper.succeed();
            } catch (IOException e) {
                helper.fail(e.toString());
            }
        });
    }
}
