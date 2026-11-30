package com.oldstories.smithing;

import java.util.ArrayList;
import java.util.List;
import java.util.Map;

import com.oldstories.block.AnvilBlock;
import com.oldstories.block.AnvilBlockEntity;
import com.oldstories.network.StartPassPayload;

import net.minecraft.ChatFormatting;
import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.util.RandomSource;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.Vec3;
import net.neoforged.neoforge.network.PacketDistributor;

/**
 * Aquecer e martelar (docs/OFICIOS_FERRARIA.md 8.2). O martelo na peça quente começa uma <b>passada</b>: a receita
 * diz quantos golpes e quantos são de borda; o cliente desenha os pontos e os anéis, julga cada batida e manda a nota
 * de cada uma ({@link #strike}). Cada golpe mexe na forma, na tensão, na pureza e na temperatura da peça; a passada
 * acaba quando os golpes acabam ou a peça sai da janela de trabalho.
 *
 * <p>Na primeira vez que um lingote quente apanha, ele vira peça em obra da receita do metal.
 */
public final class Forging {
    private Forging() {}

    /** A nota de uma batida, como o cliente mandou. */
    public enum Judgment {
        PERFECT(1F), GOOD(0.75F), BAD(0.35F), MISS(0F), WRONG(0F);

        public final float score;

        Judgment(float score) {
            this.score = score;
        }

        public static Judgment of(int ordinal) {
            Judgment[] all = values();
            return ordinal >= 0 && ordinal < all.length ? all[ordinal] : MISS;
        }
    }

    /** A passada aberta: os golpes, quais já vieram e as janelas em ticks para fechar o que o cliente não mandou. */
    static final class Pass extends SmithingSessions.Session {
        final ResourceLocation recipe;
        final int strikes;
        final boolean[] done;
        final int lead, ring, gap, badTicks;

        Pass(ServerPlayer player, BlockPos pos, ResourceLocation recipe, int strikes, SmithRecipe.Rhythm rhythm,
                int badMs) {
            super(player, pos);
            this.recipe = recipe;
            this.strikes = strikes;
            this.done = new boolean[strikes];
            this.lead = rhythm.leadTicks();
            this.ring = rhythm.ringTicks();
            this.gap = rhythm.gapTicks();
            this.badTicks = (int) Math.ceil(badMs / 50.0);
        }

        @Override
        protected boolean tick(ServerPlayer player) {
            long now = elapsed(player);
            for (int i = 0; i < strikes; i++) {
                if (!done[i] && now > lead + (long) i * gap + ring + badTicks + 10) {   // folga para a rede
                    if (!apply(player, this, i, Judgment.MISS)) {
                        return false;
                    }
                }
            }
            for (boolean d : done) {
                if (!d) {
                    return true;
                }
            }
            return false;
        }
    }

    /** O martelo na bigorna com peça: começa uma passada, ou só a pancada de sempre se a peça não é de forja. */
    public static void hammer(ServerPlayer player, AnvilBlock block, AnvilBlockEntity anvil, BlockPos pos,
            BlockState state) {
        if (SmithingSessions.busy(player)) {
            return;
        }
        ItemStack piece = anvil.piece();
        SmithMaterial ingotMetal = SmithMaterial.ofIngot(piece);
        if (Workpiece.of(piece) == null && ingotMetal != null) {
            if (!Workshop.isHot(piece, player.level())) {
                WorkshopActions.say(player, "oldstories.smithing.too_cold", ChatFormatting.GOLD);
                block.strike((ServerLevel) player.level(), pos, state);
                return;
            }
            Map.Entry<ResourceLocation, SmithRecipe> recipe = Smithing.recipeFor(player, ingotMetal.id());
            if (recipe == null) {
                WorkshopActions.say(player, "oldstories.smithing.no_recipe", ChatFormatting.GRAY);
                return;
            }
            piece = Smithing.toWorkpiece(piece, ingotMetal.id(), recipe.getKey(), player);
            anvil.setPiece(piece);
            player.displayClientMessage(Component.translatable("oldstories.smithing.recipe_chosen",
                    SmithRecipe.nameOf(recipe.getKey())).withStyle(ChatFormatting.GOLD), false);
        }
        Workpiece work = Workpiece.of(piece);
        if (work == null || work.recipe().isEmpty()) {
            block.strike((ServerLevel) player.level(), pos, state);      // a pancada de teste: não é peça de forja
            return;
        }
        if (work.step() != Workpiece.Step.CAST) {
            WorkshopActions.say(player, "oldstories.smithing.form_done", ChatFormatting.GRAY);
            return;
        }
        SmithRecipe recipe = SmithRecipe.get(work.recipe().get());
        SmithMaterial material = SmithMaterial.get(work.material());
        if (recipe == null || material == null) {
            return;
        }
        if (Temperature.of(piece, player.level()) < material.work().workMin()) {
            WorkshopActions.say(player, "oldstories.smithing.too_cold", ChatFormatting.GOLD);
            block.strike((ServerLevel) player.level(), pos, state);
            return;
        }
        SmithRecipe.Pass plan = recipe.pass(work.passes());
        RandomSource random = player.getRandom();
        List<Byte> types = new ArrayList<>();
        List<Float> positions = new ArrayList<>();
        for (int i = 0; i < plan.strikes(); i++) {
            types.add((byte) (random.nextFloat() < plan.edge() ? 1 : 0));
            positions.add(random.nextFloat() * 1.6F - 0.8F);
        }
        ItemStack next = piece.copy();
        work.withPasses(work.passes() + 1).put(next);
        anvil.setPiece(next);
        float widen = 1F + recipe.dexWindow() * Math.max(0, Smithing.dexterity(player) - 1);
        SmithRecipe.Windows w = recipe.windows();
        int perfect = Math.round(w.perfect() * widen), good = Math.round(w.good() * widen),
                bad = Math.round(w.bad() * widen);
        SmithingSessions.open(player, new Pass(player, pos, work.recipe().get(), plan.strikes(), recipe.rhythm(), bad));
        PacketDistributor.sendToPlayer(player, new StartPassPayload(pos, types, positions,
                recipe.rhythm().leadTicks(), recipe.rhythm().ringTicks(), recipe.rhythm().gapTicks(), perfect, good,
                bad));
    }

    /** A nota de uma batida chegou do cliente. */
    public static void strike(ServerPlayer player, int index, Judgment judgment) {
        if (!(SmithingSessions.get(player) instanceof Pass pass) || index < 0 || index >= pass.strikes
                || pass.done[index]) {
            return;
        }
        if (!apply(player, pass, index, judgment)) {
            SmithingSessions.close(player);
            return;
        }
        for (boolean d : pass.done) {
            if (!d) {
                return;
            }
        }
        SmithingSessions.close(player);
    }

    /** Aplica um golpe na peça da bigorna; false se a passada acabou (peça fria, pronta ou rachada). */
    private static boolean apply(ServerPlayer player, Pass pass, int index, Judgment judgment) {
        pass.done[index] = true;
        ServerLevel level = (ServerLevel) player.level();
        if (!(level.getBlockEntity(pass.pos) instanceof AnvilBlockEntity anvil)
                || !(level.getBlockState(pass.pos).getBlock() instanceof AnvilBlock block)) {
            return false;
        }
        ItemStack piece = anvil.piece();
        Workpiece work = Workpiece.of(piece);
        SmithRecipe recipe = work == null || work.recipe().isEmpty() ? null : SmithRecipe.get(work.recipe().get());
        SmithMaterial material = work == null ? null : SmithMaterial.get(work.material());
        if (recipe == null || material == null || work.step() != Workpiece.Step.CAST) {
            return false;
        }
        float temp = Temperature.of(piece, level);
        SmithMaterial.Work rules = material.work();
        boolean cold = temp < rules.workMin();
        if (cold && (judgment == Judgment.PERFECT || judgment == Judgment.GOOD)) {
            judgment = Judgment.BAD;                         // peça fria: no máximo "ruim"
        }
        float form = work.form();
        float tension = work.tension() + (cold ? recipe.tension().cold() : 0F);
        int purity = work.purity();
        switch (judgment) {
            case PERFECT -> form += recipe.form().perfect();
            case GOOD -> form += recipe.form().good();
            case BAD -> {
                form += recipe.form().bad();
                tension += recipe.tension().bad();
            }
            case MISS -> tension += recipe.tension().miss();
            case WRONG -> tension += recipe.tension().wrong();
        }
        if (judgment != Judgment.MISS && temp > rules.workMax()) {
            purity -= Math.round(rules.burnPurity());        // acima da janela a peça queima
        }
        int cracks = Smithing.cracks(material, tension);
        Workpiece next = work.withWork(form, tension, purity, recipe.stageFor(form), cracks,
                judgment == Judgment.MISS ? work.execution().withStrike(0F) : work.execution().withStrike(judgment.score));
        ItemStack stack = piece.copy();
        Vec3 at = block.slotPosition(pass.pos, level.getBlockState(pass.pos));
        if (judgment != Judgment.MISS) {
            player.swing(InteractionHand.MAIN_HAND, true);
            float coolness = 1F - Math.min(1F, temp / 100F);
            Smithing.sound(level, pass.pos, Smithing.sounds().tink(), 0.4F, 1.2F + 0.8F * coolness);  // mais agudo frio
            int sparks = judgment == Judgment.PERFECT ? 14 : judgment == Judgment.GOOD ? 8 : 4;
            level.sendParticles(ParticleTypes.CRIT, at.x, at.y + 0.1, at.z, sparks, 0.08, 0.04, 0.08, 0.3);
            if (temp > rules.workMin()) {
                level.sendParticles(ParticleTypes.LAVA, at.x, at.y + 0.1, at.z, 1, 0.05, 0.02, 0.05, 0.0);
            }
        }
        if (next.tension() >= 100F) {                        // rachou
            ItemStack scrap = Smithing.toScrap(stack, next);
            anvil.setPiece(scrap);
            Smithing.sound(level, pass.pos, Smithing.sounds().crack(), 0.9F, 0.6F);
            level.sendParticles(ParticleTypes.SMOKE, at.x, at.y + 0.1, at.z, 10, 0.1, 0.05, 0.1, 0.02);
            WorkshopActions.say(player, "oldstories.smithing.cracked", ChatFormatting.RED);
            return false;
        }
        if (cracks > work.cracks()) {
            Smithing.sound(level, pass.pos, Smithing.sounds().creak(), 0.7F, 0.5F);
            WorkshopActions.say(player, "oldstories.smithing.cracks", ChatFormatting.GOLD);
        }
        Temperature.set(stack, level, Math.max(0F, temp - (judgment == Judgment.MISS ? 0F : rules.strikeCool())),
                material.coolPerSecond());
        if (next.form() >= 100F) {
            next = next.withStep(Workpiece.Step.FORGED, next.execution());
            next.put(stack);
            Smithing.name(stack, next);
            anvil.setPiece(stack);
            Smithing.xp(player, recipe.xpFor("forge"));
            WorkshopActions.say(player, "oldstories.smithing.forged", ChatFormatting.GREEN);
            return false;
        }
        next.put(stack);
        anvil.setPiece(stack);
        if (Temperature.of(stack, level) < rules.workMin()) {
            WorkshopActions.say(player, "oldstories.smithing.cooled", ChatFormatting.GOLD);
            return false;
        }
        return true;
    }
}
