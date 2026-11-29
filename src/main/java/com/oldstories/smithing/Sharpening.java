package com.oldstories.smithing;

import java.util.HashMap;
import java.util.Map;
import java.util.UUID;

import com.oldstories.block.SpinShapeBlock;
import com.oldstories.network.BeginSharpenPayload;

import net.minecraft.ChatFormatting;
import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.block.state.BlockState;
import net.neoforged.neoforge.network.PacketDistributor;

/**
 * Amolar (docs/OFICIOS_FERRARIA.md 8.5): a lâmina temperada na tenaz contra o rebolo. O jogador segura o botão (a
 * roda gira sozinha, a pedal), mantém o marcador de ângulo dentro da faixa mexendo o mouse na vertical, e o tempo
 * dentro vira a nota do fio. O mesmo rebolo mói fragmentos de drusa em pó, só pedalando.
 */
public final class Sharpening {
    private Sharpening() {}

    /** Pedaladas acumuladas de quem mói, por jogador (o pó sai a cada N). */
    private static final Map<UUID, Integer> GRINDING = new HashMap<>();

    static final class Grind extends SmithingSessions.Session {
        final int ticks;

        Grind(ServerPlayer player, BlockPos pos, int ticks) {
            super(player, pos);
            this.ticks = ticks;
        }

        @Override
        protected boolean tick(ServerPlayer player) {
            long e = elapsed(player);
            WorkshopConfig.Sharpen config = WorkshopConfig.get().smithing().sharpen();
            ServerLevel level = (ServerLevel) player.level();
            BlockState state = level.getBlockState(pos);
            if (e % config.pedalEvery() == 0 && state.getBlock() instanceof SpinShapeBlock wheel) {
                wheel.pedal(level, pos, state);
            }
            if (e % 2 == 0) {
                level.sendParticles(ParticleTypes.CRIT, pos.getX() + 0.5, pos.getY() + 0.85, pos.getZ() + 0.5, 3,
                        0.1, 0.05, 0.1, 0.25);
            }
            if (e % 10 == 0) {
                Smithing.sound(level, pos, Smithing.sounds().grind(), 0.25F, 1.4F);
            }
            return e <= ticks + 40;                          // folga para o resultado do cliente
        }
    }

    /** Tenaz com a lâmina temperada, clique no rebolo: começa a amolar. */
    public static void begin(ServerPlayer player, BlockPos pos, ItemStack tongs) {
        Workpiece work = Workpiece.of(Workshop.held(tongs));
        if (work == null || work.step() != Workpiece.Step.QUENCHED) {
            WorkshopActions.say(player, "oldstories.smithing.not_quenched", ChatFormatting.GRAY);
            return;
        }
        WorkshopConfig.Sharpen config = WorkshopConfig.get().smithing().sharpen();
        float band = Math.min(0.9F, config.band() + config.dexBand() * Math.max(0, Smithing.dexterity(player) - 1));
        SmithingSessions.open(player, new Grind(player, pos, config.ticks()));
        PacketDistributor.sendToPlayer(player, new BeginSharpenPayload(pos, config.ticks(), band, config.drift(),
                config.sensitivity(), player.getRandom().nextLong()));
    }

    /** O cliente acabou de amolar: {@code inside} é a fração do tempo dentro da faixa. */
    public static void result(ServerPlayer player, float inside) {
        if (!(SmithingSessions.get(player) instanceof Grind)) {
            return;
        }
        SmithingSessions.close(player);
        ItemStack tongs = player.getMainHandItem();
        ItemStack piece = Workshop.held(tongs);
        Workpiece work = Workpiece.of(piece);
        if (!tongs.is(Workshop.TONGS) || work == null || work.step() != Workpiece.Step.QUENCHED) {
            return;
        }
        float score = Math.max(0F, Math.min(1F, inside));
        WorkshopConfig.Sharpen config = WorkshopConfig.get().smithing().sharpen();
        Workpiece next = work.withStep(Workpiece.Step.SHARPENED, work.execution().withSharpen(score));
        if (score < config.formLossBelow()) {
            next = next.withWork(next.form() - config.formLoss(), next.tension(), next.purity(), next.stage(),
                    next.cracks(), next.execution());
        }
        next.put(piece);
        Smithing.name(piece, next);
        Workshop.hold(tongs, piece);
        work.recipe().map(SmithRecipe::get).ifPresent(recipe -> Smithing.xp(player, recipe.xpFor("sharpen")));
        player.displayClientMessage(Component.translatable("oldstories.smithing.sharpened", Math.round(score * 100))
                .withStyle(score >= 0.75F ? ChatFormatting.GREEN : ChatFormatting.GOLD), true);
    }

    /**
     * Clique no rebolo com o que ele mói (fragmento de drusa): uma pedalada; a cada {@code pedals} pedaladas sai o pó.
     * Devolve false se o item não se mói aqui.
     */
    public static boolean grind(ServerPlayer player, BlockPos pos, ItemStack stack) {
        ResourceLocation id = net.minecraft.core.registries.BuiltInRegistries.ITEM.getKey(stack.getItem());
        for (WorkshopConfig.Grind grind : WorkshopConfig.get().smithing().grind()) {
            if (!grind.input().equals(id)) {
                continue;
            }
            int done = GRINDING.merge(player.getUUID(), 1, Integer::sum);
            ServerLevel level = (ServerLevel) player.level();
            level.sendParticles(ParticleTypes.GLOW, pos.getX() + 0.5, pos.getY() + 0.85, pos.getZ() + 0.5, 4, 0.12,
                    0.05, 0.12, 0.02);
            player.swing(InteractionHand.MAIN_HAND, true);
            if (done >= grind.pedals()) {
                GRINDING.remove(player.getUUID());
                stack.consume(1, player);
                player.getInventory().placeItemBackInInventory(new ItemStack(SmithMaterial.item(grind.output()),
                        grind.count()));
                Smithing.sound(level, pos, Smithing.sounds().grind(), 0.4F, 1.8F);
            }
            return true;
        }
        return false;
    }
}
