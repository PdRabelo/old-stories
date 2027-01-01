package com.oldstories.smithing;

import com.oldstories.player.Cues;
import com.oldstories.block.QuenchBarrelBlock;
import com.oldstories.block.QuenchBarrelBlockEntity;
import com.oldstories.network.BeginQuenchPayload;

import net.minecraft.world.item.Items;
import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.item.ItemStack;
import net.neoforged.neoforge.network.PacketDistributor;

/**
 * Temperar (docs/OFICIOS_FERRARIA.md 8.4): a peça forjada, na cor da têmpera, entra no barril na tenaz. O jogador
 * segura o botão; o vapor e o chiado começam fortes e acalmam até o ponto certo, e calam depois dele. Soltar perto do
 * ponto é nota cheia. O meio é progressão (revisão O5b): a peça pede um degrau (água, depois óleo, depois salmoura)
 * e aceita esse ou um acima. O óleo pega fogo com a peça quente demais. Sem tensão, nenhum meio racha a peça (revisão O8).
 */
public final class Quenching {
    private Quenching() {}

    static final class Dip extends SmithingSessions.Session {
        final QuenchMedium medium;
        final boolean fire;
        final int dexterity;

        Dip(ServerPlayer player, BlockPos pos, QuenchMedium medium, boolean fire) {
            super(player, pos);
            this.medium = medium;
            this.fire = fire;
            this.dexterity = Smithing.dexterity(player);
        }

        @Override
        protected boolean tick(ServerPlayer player) {
            long e = elapsed(player);
            float progress = e / (float) medium.targetTicks();
            ServerLevel level = (ServerLevel) player.level();
            double x = pos.getX() + 0.5, y = pos.getY() + 1.0, z = pos.getZ() + 0.5;
            if (e % 3 == 0 && progress < 1.05F) {
                int steam = Math.max(1, Math.round(7 * (1F - progress)));
                level.sendParticles(ParticleTypes.CLOUD, x, y, z, steam, 0.12, 0.05, 0.12, 0.03);
                level.sendParticles(ParticleTypes.BUBBLE_POP, x, y - 0.05, z, steam, 0.15, 0.0, 0.15, 0.0);
            }
            if (e % 6 == 0 && progress < 1.05F) {
                Smithing.sound(level, pos, Smithing.sounds().sizzle(), 0.15F + 0.5F * Math.max(0F, 1F - progress),
                        1.3F - 0.5F * Math.min(1F, progress));
            }
            if (e > medium.targetTicks() + medium.maxDevTicks() + 20) {
                release(player);                             // segurou demais: sai sozinho
                return false;
            }
            return true;
        }
    }

    /**
     * O que levar ao barril para ele servir a uma têmpera deste degrau: o balde d'água, o óleo, o sal, ou o balde vazio
     * que tira o meio errado. Vazio: o barril já serve.
     */
    static ItemStack missing(QuenchBarrelBlock.Medium state, int tier) {
        QuenchMedium now = QuenchMedium.of(state), need = QuenchMedium.lowestFor(tier);
        boolean empty = state == QuenchBarrelBlock.Medium.EMPTY || now == null;
        if (need == null || (!empty && now.tier() >= tier)) {
            return ItemStack.EMPTY;
        }
        boolean brine = need.medium().equals(QuenchBarrelBlock.Medium.BRINE.getSerializedName());
        if (empty) {
            return need.medium().equals(QuenchBarrelBlock.Medium.OIL.getSerializedName())
                    ? new ItemStack(Smithing.item("quench_oil")) : new ItemStack(Items.WATER_BUCKET);
        }
        return brine && state == QuenchBarrelBlock.Medium.WATER ? new ItemStack(Smithing.item("salt"))
                : new ItemStack(Items.BUCKET);
    }

    /** Tenaz com a peça forjada, clique no barril cheio: começa o mergulho. */
    public static void begin(ServerPlayer player, QuenchBarrelBlockEntity barrel, ItemStack tongs) {
        BlockPos at = barrel.getBlockPos();
        ItemStack piece = Workshop.held(tongs);
        Workpiece work = Workpiece.of(piece);
        SmithMaterial material = work == null ? null : SmithMaterial.get(work.material());
        QuenchBarrelBlock.Medium state = barrel.medium();
        QuenchMedium medium = QuenchMedium.of(state);
        if (state == QuenchBarrelBlock.Medium.EMPTY || medium == null) {
            Cues.refuse(player, at, missing(state, work == null ? 1 : Smithing.quenchTier(work)));
            return;
        }
        if (work == null || material == null || work.step() != Workpiece.Step.FORGED) {
            Cues.refuse(player, at, piece);
            return;
        }
        int tier = Smithing.quenchTier(work);
        if (medium.tier() < tier) {
            Cues.refuse(player, at, missing(state, tier));
            return;
        }
        float temp = Temperature.of(piece, player.level());
        if (temp < material.work().quenchMin()) {
            Cues.refuse(player, at, piece);
            return;
        }
        if (temp > material.work().quenchMax() && temp <= medium.fireAbove()) {
            Cues.refuse(player, at, piece);
            return;
        }
        boolean fire = temp > medium.fireAbove();
        if (fire) {
            barrel.ignite(medium.fireSeconds(), medium.fireDamage());
        }
        player.swing(InteractionHand.MAIN_HAND, true);
        SmithingSessions.open(player, new Dip(player, barrel.getBlockPos(), medium, fire));
        PacketDistributor.sendToPlayer(player, new BeginQuenchPayload(barrel.getBlockPos()));
    }

    /** Soltou o botão (ou segurou demais): aplica a têmpera. */
    public static void release(ServerPlayer player) {
        if (!(SmithingSessions.get(player) instanceof Dip dip)) {
            return;
        }
        int held = (int) dip.elapsed(player);
        SmithingSessions.close(player);
        ItemStack tongs = player.getMainHandItem();
        ItemStack piece = Workshop.held(tongs);
        Workpiece work = Workpiece.of(piece);
        if (!tongs.is(Workshop.TONGS) || work == null || work.step() != Workpiece.Step.FORGED
                || !(player.level().getBlockEntity(dip.pos) instanceof QuenchBarrelBlockEntity barrel)) {
            return;
        }
        QuenchMedium medium = dip.medium;
        float score = medium.score(held, dip.dexterity) * (dip.fire ? medium.firePenalty() : 1F);
        barrel.use();
        Smithing.sound(player.level(), dip.pos, Smithing.sounds().sizzle(), 0.3F, 0.7F);
        Workpiece next = work.withStep(Workpiece.Step.QUENCHED, work.execution().withQuench(medium.medium(), score));
        next.put(piece);
        Smithing.name(piece, next);
        SmithMaterial material = SmithMaterial.get(work.material());
        Temperature.set(piece, player.level(), Math.min(Temperature.of(piece, player.level()), 8F),
                material == null ? 0.05F : material.coolPerSecond());
        Workshop.hold(tongs, piece);
        SmithRecipe recipe = work.recipe().map(SmithRecipe::get).orElse(null);
        if (recipe != null) {
            Smithing.xp(player, recipe.xpFor("quench"));
        }
        Cues.done(player, piece, score, Component.empty());
    }
}
